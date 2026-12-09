import pytest
import simpy

from argentina_air_traffic.simulation.airport import Airport
from argentina_air_traffic.simulation.flight import (
    Flight,
    OperationalTimes,
    life_cycle,
)

OCCUPANCY = 2.0
FLIGHT_TIME = 60.0
TIMES = OperationalTimes(pre_departure=30.0, post_arrival=20.0)


def _network(runways: int = 1):
    env = simpy.Environment()
    airports = {
        iata: Airport(env, iata, runways=runways, runway_occupancy=OCCUPANCY)
        for iata in ("AEP", "COR", "MDZ")
    }
    return env, airports


def _run(env: simpy.Environment, *flights: Flight, times: OperationalTimes = TIMES):
    for flight in flights:
        env.process(life_cycle(env, flight, times))
    env.run()


# --- Validation and derived attributes ---


def test_flight_requires_an_airport():
    with pytest.raises(ValueError):
        Flight(1, None, None, 0.0, None)


def test_flight_rejects_same_origin_and_destination():
    _, airports = _network()

    with pytest.raises(ValueError):
        Flight(1, airports["AEP"], airports["AEP"], 0.0, FLIGHT_TIME)


@pytest.mark.parametrize("flight_time", [None, 0.0, -5.0])
def test_domestic_flight_requires_positive_flight_time(flight_time):
    _, airports = _network()

    with pytest.raises(ValueError):
        Flight(1, airports["AEP"], airports["COR"], 0.0, flight_time)


def test_international_flight_needs_no_flight_time():
    _, airports = _network()

    flight = Flight(1, None, airports["AEP"], 0.0, None)

    assert not flight.is_domestic


def test_route():
    _, airports = _network()
    aep, cor = airports["AEP"], airports["COR"]

    assert Flight(1, aep, cor, 0.0, FLIGHT_TIME).route == "AEP-COR"
    assert Flight(2, aep, None, 0.0, None).route == "AEP-INTL"
    assert Flight(3, None, aep, 0.0, None).route == "INTL-AEP"


def test_delays_are_none_before_the_flight_runs():
    _, airports = _network()

    flight = Flight(1, airports["AEP"], airports["COR"], 0.0, FLIGHT_TIME)

    assert flight.takeoff_delay is None
    assert flight.landing_delay is None


def test_record_is_flat_and_uses_iata_codes():
    _, airports = _network()
    flight = Flight(7, airports["AEP"], airports["COR"], 15.0, FLIGHT_TIME)

    record = flight.to_record()

    assert record["flight_scope"] == "domestic"
    assert (record["origin"], record["destination"]) == ("AEP", "COR")
    assert record["scheduled_at"] == 15.0
    assert not any(isinstance(value, Airport) for value in record.values())


# --- Life cycle ---


def test_domestic_life_cycle_timeline():
    env, airports = _network()
    flight = Flight(1, airports["AEP"], airports["COR"], 10.0, FLIGHT_TIME)

    _run(env, flight)

    # The scheduled instant is the takeoff request (pre-departure happens before).
    assert flight.takeoff_requested_at == 10.0
    assert flight.takeoff_at == 10.0
    # The aircraft leaves the runway OCCUPANCY minutes after takeoff starts.
    landing = 10.0 + OCCUPANCY + FLIGHT_TIME
    assert flight.landing_requested_at == landing
    assert flight.landing_at == landing
    assert flight.completed_at == landing + OCCUPANCY + TIMES.post_arrival
    assert (flight.takeoff_delay, flight.landing_delay) == (0.0, 0.0)


def test_pre_departure_does_not_shift_movements():
    timelines = []
    for pre_departure in (0.0, 45.0):
        env, airports = _network()
        flight = Flight(1, airports["AEP"], airports["COR"], 10.0, FLIGHT_TIME)
        times = OperationalTimes(pre_departure, TIMES.post_arrival)

        _run(env, flight, times=times)

        timelines.append((flight.takeoff_at, flight.landing_at, flight.completed_at))

    assert timelines[0] == timelines[1]


def test_simultaneous_takeoffs_queue_at_origin():
    env, airports = _network()
    first = Flight(1, airports["AEP"], airports["COR"], 0.0, FLIGHT_TIME)
    second = Flight(2, airports["AEP"], airports["MDZ"], 0.0, FLIGHT_TIME)

    _run(env, first, second)

    assert first.takeoff_delay == 0.0
    assert second.takeoff_at == OCCUPANCY
    assert second.takeoff_delay == OCCUPANCY


def test_simultaneous_landings_queue_at_destination():
    env, airports = _network()
    first = Flight(1, airports["AEP"], airports["COR"], 0.0, FLIGHT_TIME)
    second = Flight(2, airports["MDZ"], airports["COR"], 0.0, FLIGHT_TIME)

    _run(env, first, second)

    assert first.landing_delay == 0.0
    assert second.landing_delay == OCCUPANCY


def test_two_runways_avoid_the_queue():
    env, airports = _network(runways=2)
    first = Flight(1, airports["AEP"], airports["COR"], 0.0, FLIGHT_TIME)
    second = Flight(2, airports["AEP"], airports["MDZ"], 0.0, FLIGHT_TIME)

    _run(env, first, second)

    assert first.takeoff_at == second.takeoff_at == 0.0


def test_outbound_international_ends_after_takeoff():
    env, airports = _network()
    flight = Flight(1, airports["AEP"], None, 5.0, None)

    _run(env, flight)

    assert flight.takeoff_at == 5.0
    assert flight.landing_requested_at is None
    assert flight.landing_at is None
    assert flight.completed_at == 5.0 + OCCUPANCY


def test_inbound_international_starts_with_landing_request():
    env, airports = _network()
    flight = Flight(1, None, airports["AEP"], 5.0, None)

    _run(env, flight)

    assert flight.takeoff_requested_at is None
    assert flight.takeoff_at is None
    assert flight.landing_requested_at == 5.0
    assert flight.landing_at == 5.0
    assert flight.completed_at == 5.0 + OCCUPANCY + TIMES.post_arrival
