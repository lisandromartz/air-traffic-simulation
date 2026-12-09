from collections.abc import Generator
from typing import Any

import pytest
import simpy

from argentina_air_traffic.simulation.airport import Airport

OCCUPANCY = 2.0


def _movement(
    env: simpy.Environment, airport: Airport, granted: list[float]
) -> Generator[simpy.Event, Any]:
    granted.append((yield from airport.use_runway()))


def _run_movements(runways: int, count: int) -> tuple[Airport, list[float]]:
    env = simpy.Environment()
    airport = Airport(env, "AEP", runways=runways, runway_occupancy=OCCUPANCY)
    granted: list[float] = []
    for _ in range(count):
        env.process(_movement(env, airport, granted))
    env.run()
    return airport, granted


@pytest.mark.parametrize(
    ("runways", "occupancy"), [(0, OCCUPANCY), (1, 0.0), (1, -1.0)]
)
def test_airport_rejects_invalid_parameters(runways, occupancy):
    with pytest.raises(ValueError):
        Airport(simpy.Environment(), "AEP", runways, occupancy)


def test_single_movement_is_granted_immediately():
    airport, granted = _run_movements(runways=1, count=1)

    assert granted == [0.0]
    assert airport.in_use == 0


def test_runway_is_held_during_occupancy():
    env = simpy.Environment()
    airport = Airport(env, "AEP", runways=1, runway_occupancy=OCCUPANCY)
    for _ in range(2):
        env.process(_movement(env, airport, []))

    env.run(until=OCCUPANCY / 2)

    assert airport.in_use == 1
    assert airport.queue_length == 1


def test_simultaneous_movements_queue_on_one_runway():
    _, granted = _run_movements(runways=1, count=3)

    assert granted == [0.0, OCCUPANCY, 2 * OCCUPANCY]


def test_simultaneous_movements_use_all_runways():
    _, granted = _run_movements(runways=2, count=3)

    assert granted == [0.0, 0.0, OCCUPANCY]


def test_runway_count():
    airport = Airport(simpy.Environment(), "EZE", runways=2, runway_occupancy=1.0)

    assert airport.runway_count == 2
    assert airport.iata in repr(airport)
