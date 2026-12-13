import numpy as np
import pytest
import simpy

from argentina_air_traffic.simulation.airport import Airport
from argentina_air_traffic.simulation.demand import (
    MINUTES_PER_HOUR,
    MINUTES_PER_WEEK,
    cell_at,
    demand_generator,
    sample_count,
    sample_minutes,
)
from argentina_air_traffic.simulation.flight import Flight, OperationalTimes
from argentina_air_traffic.simulation.inputs import CellDistribution

TIMES = OperationalTimes(pre_departure=30.0, post_arrival=20.0)
FLIGHT_TIMES = {("AEP", "COR"): 60.0}


def _always(count: int) -> CellDistribution:
    return CellDistribution(np.array([count]), np.array([1.0]))


def _profiles(keys, active=None):
    """Complete profiles with no flights, except ``count`` flights per active cell.

    ``active`` maps ``(key, (weekday, hour))`` to the number of flights.
    """
    active = active or {}
    return {
        (weekday, hour): {
            key: _always(active.get((key, (weekday, hour)), 0)) for key in keys
        }
        for weekday in range(7)
        for hour in range(24)
    }


def _run_demand(domestic, international, until: float, seed: int = 0) -> list[Flight]:
    env = simpy.Environment()
    airports = {
        iata: Airport(env, iata, runways=1, runway_occupancy=2.0)
        for iata in ("AEP", "COR", "EZE")
    }
    flights: list[Flight] = []
    env.process(
        demand_generator(
            env,
            airports,
            domestic,
            international,
            FLIGHT_TIMES,
            TIMES,
            np.random.default_rng(seed),
            flights,
        )
    )
    env.run(until=until)
    return flights


# --- Pure functions ---


@pytest.mark.parametrize(
    ("now", "cell"),
    [
        (0, (0, 0)),
        (59.9, (0, 0)),
        (60, (0, 1)),
        (23 * 60 + 59, (0, 23)),
        (24 * 60, (1, 0)),
        (MINUTES_PER_WEEK - 1, (6, 23)),
        (MINUTES_PER_WEEK, (0, 0)),
        (MINUTES_PER_WEEK + 24 * 60 + 2 * 60, (1, 2)),
    ],
)
def test_cell_at(now, cell):
    assert cell_at(now) == cell


def test_sample_count_from_degenerate_distribution():
    rng = np.random.default_rng(0)

    samples = [sample_count(_always(2), rng) for _ in range(20)]

    assert samples == [2] * 20
    assert all(type(sample) is int for sample in samples)


def test_sample_count_stays_in_support():
    distribution = CellDistribution(np.array([0, 3]), np.array([0.5, 0.5]))
    rng = np.random.default_rng(0)

    samples = {sample_count(distribution, rng) for _ in range(200)}

    assert samples == {0, 3}


@pytest.mark.parametrize("count", [0, 1, 500])
def test_sample_minutes_are_within_the_hour(count):
    minutes = sample_minutes(count, np.random.default_rng(0))

    assert len(minutes) == count
    assert ((minutes >= 0) & (minutes < MINUTES_PER_HOUR)).all()


# --- Generator ---

ROUTE = ("AEP", "COR")
EZE_TAKEOFF = ("EZE", "takeoff")
EZE_LANDING = ("EZE", "landing")


def test_generator_creates_the_sampled_flights_in_their_hour():
    domestic = _profiles([ROUTE], {(ROUTE, (0, 1)): 1})
    international = _profiles(
        [EZE_TAKEOFF, EZE_LANDING],
        {(EZE_TAKEOFF, (0, 2)): 2, (EZE_LANDING, (0, 2)): 1},
    )

    flights = _run_demand(domestic, international, until=3 * MINUTES_PER_HOUR)

    assert [flight.flight_id for flight in flights] == [0, 1, 2, 3]
    domestic_flight, *international_flights = flights
    assert domestic_flight.route == "AEP-COR"
    assert domestic_flight.flight_time == 60.0
    assert 60 <= domestic_flight.scheduled_at < 120
    assert sorted(flight.route for flight in international_flights) == [
        "EZE-INTL",
        "EZE-INTL",
        "INTL-EZE",
    ]
    assert all(
        flight.flight_time is None and 120 <= flight.scheduled_at < 180
        for flight in international_flights
    )


def test_generator_repeats_the_week():
    domestic = _profiles([ROUTE], {(ROUTE, (0, 1)): 1})
    international = _profiles([EZE_TAKEOFF])

    flights = _run_demand(domestic, international, until=2 * MINUTES_PER_WEEK)

    assert len(flights) == 2
    second_week = flights[1].scheduled_at - MINUTES_PER_WEEK
    assert 60 <= second_week < 120


def test_generated_flights_run_their_life_cycle():
    domestic = _profiles([ROUTE], {(ROUTE, (0, 0)): 1})
    international = _profiles([EZE_LANDING], {(EZE_LANDING, (0, 0)): 1})

    flights = _run_demand(domestic, international, until=4 * MINUTES_PER_HOUR)

    assert all(flight.completed_at is not None for flight in flights)
    domestic_flight = flights[0]
    assert domestic_flight.takeoff_at == domestic_flight.scheduled_at


def test_generator_is_reproducible_with_the_same_seed():
    random_route = CellDistribution(np.array([0, 1, 2]), np.array([0.2, 0.5, 0.3]))
    domestic = {cell: {ROUTE: random_route} for cell in _profiles([ROUTE]).keys()}
    international = _profiles([EZE_TAKEOFF])

    def schedule(seed: int) -> list[float]:
        flights = _run_demand(domestic, international, until=24 * 60, seed=seed)
        return [flight.scheduled_at for flight in flights]

    assert schedule(1) == schedule(1)
    assert schedule(1) != schedule(2)


def test_generator_rejects_unknown_movement_type():
    domestic = _profiles([ROUTE])
    international = _profiles([("EZE", "departure")], {})

    with pytest.raises(ValueError, match="departure"):
        _run_demand(domestic, international, until=MINUTES_PER_HOUR)
