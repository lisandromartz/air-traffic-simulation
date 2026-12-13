"""Generate flight demand from the empirical traffic profiles.

Clock convention: simulation time is measured in minutes, and ``t = 0`` is a
Monday at 00:00 local time, the same reference as the weekday-hour cells of the
profiles (Monday is 0).

At the start of every hour the generator samples, for each profile key of the
current cell, the number of flights of that hour and their scheduled instants,
and launches one flight process per sampled flight. The scheduled instant is
the flight's first movement request in the network: the takeoff request for
domestic and outbound international flights, the landing request for inbound
international flights.
"""

import itertools
from collections.abc import Generator
from typing import Any

import numpy as np
import simpy

from .airport import Airport
from .flight import Flight, OperationalTimes, life_cycle
from .inputs import (
    CellDistribution,
    DomesticProfiles,
    FlightTimes,
    InternationalProfiles,
)

MINUTES_PER_HOUR = 60
MINUTES_PER_DAY = 24 * 60
MINUTES_PER_WEEK = 7 * 24 * 60


def cell_at(now: float) -> tuple[int, int]:
    """Return the ``(weekday, hour)`` cell that contains the instant ``now``.

    The week repeats, so instants beyond the first week map to the same cells.
    """
    weekday = int((now % MINUTES_PER_WEEK) // MINUTES_PER_DAY)
    hour = int((now % MINUTES_PER_DAY) // MINUTES_PER_HOUR)
    return weekday, hour


def sample_count(cell: CellDistribution, rng: np.random.Generator) -> int:
    """Sample the number of flights in one hour from a cell's distribution."""
    return int(rng.choice(cell.flights, p=cell.probabilities))


def sample_minutes(count: int, rng: np.random.Generator) -> np.ndarray:
    """Sample the minute within the hour of ``count`` flights.

    Minutes are uniform in ``[0, 60)``. This is a working assumption: the
    profiles give the number of flights per hour but not their timing within
    the hour, and observed schedules tend to cluster at certain minutes.
    """
    return rng.uniform(high=MINUTES_PER_HOUR, size=count)


def demand_generator(
    env: simpy.Environment,
    airports: dict[str, Airport],
    domestic: DomesticProfiles,
    international: InternationalProfiles,
    flight_times: FlightTimes,
    times: OperationalTimes,
    rng: np.random.Generator,
    flights: list[Flight],
) -> Generator[simpy.Event, Any]:
    """SimPy process that creates and launches the flights of every hour.

    It must start at the beginning of an hour, and runs until the simulation
    ends. Flight identifiers are consecutive from 0, in creation order.

    Args:
        env: Simulation environment.
        airports: Network airports by IATA code. It must contain every airport
            of the profiles.
        domestic: Domestic profiles; each route gets its flight time from
            ``flight_times``.
        international: International profiles. Foreign counterparts are not
            simulated, so these flights have a single movement in the network.
        flight_times: Flight time in minutes per directed route.
        times: Operational times passed to every flight's life cycle.
        rng: Random generator; the only source of randomness of the demand.
        flights: List to which every created flight is appended.
    """
    id_counter = itertools.count()
    while True:
        now = env.now
        cell = cell_at(now)
        for (origin, destination), distribution in domestic[cell].items():
            for scheduled_at in _sample_schedule(distribution, now, rng):
                _launch(
                    env,
                    Flight(
                        next(id_counter),
                        origin=airports[origin],
                        destination=airports[destination],
                        scheduled_at=float(scheduled_at),
                        flight_time=flight_times[origin, destination],
                    ),
                    times,
                    flights,
                )
        for (airport, movement_type), distribution in international[cell].items():
            origin, destination = _international_endpoints(
                airports[airport], movement_type
            )
            for scheduled_at in _sample_schedule(distribution, now, rng):
                _launch(
                    env,
                    Flight(
                        next(id_counter),
                        origin=origin,
                        destination=destination,
                        scheduled_at=float(scheduled_at),
                        flight_time=None,
                    ),
                    times,
                    flights,
                )
        yield env.timeout(MINUTES_PER_HOUR)


def _sample_schedule(
    distribution: CellDistribution, hour_start: float, rng: np.random.Generator
) -> np.ndarray:
    """Sample the scheduled instants of the flights of one hour."""
    count = sample_count(distribution, rng)
    return hour_start + sample_minutes(count, rng)


def _launch(
    env: simpy.Environment,
    flight: Flight,
    times: OperationalTimes,
    flights: list[Flight],
) -> None:
    flights.append(flight)
    env.process(life_cycle(env, flight, times))


def _international_endpoints(
    airport: Airport, movement_type: str
) -> tuple[Airport | None, Airport | None]:
    """Return ``(origin, destination)``; ``None`` stands for the foreign end.

    Raises:
        ValueError: If ``movement_type`` is neither ``takeoff`` nor ``landing``.
    """
    if movement_type == "takeoff":
        return (airport, None)
    elif movement_type == "landing":
        return (None, airport)
    else:
        raise ValueError(f"{movement_type} is not a movement type")
