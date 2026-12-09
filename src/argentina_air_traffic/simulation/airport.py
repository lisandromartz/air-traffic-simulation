"""Airports of the simulated network and their capacity.

Capacity is represented, as a working assumption, by the runways: a SimPy
resource with one slot per runway, which every takeoff and landing holds for a
fixed occupancy time. Hourly capacity therefore emerges from the occupancy time
instead of being declared. Flights only use ``use_runway``, so the
representation can be replaced without changing them.
"""

from collections.abc import Generator
from typing import Any

import simpy


class Airport:
    """A network airport identified by its IATA code.

    Args:
        env: Simulation environment.
        iata: IATA code of the airport.
        runways: Number of movements that can use the runways at the same time.
        runway_occupancy: Minutes a takeoff or landing holds a runway.

    Raises:
        ValueError: If ``runways`` is less than one or ``runway_occupancy`` is
            not positive.
    """

    def __init__(
        self,
        env: simpy.Environment,
        iata: str,
        runways: int,
        runway_occupancy: float,
    ) -> None:
        if runways < 1:
            raise ValueError("Number of runways must be greater than or equal to 1")
        if runway_occupancy <= 0:
            raise ValueError("Runway occupancy must be greater than 0")
        self.env = env
        self.iata = iata
        self._runways = simpy.Resource(env, runways)
        self.runway_occupancy = runway_occupancy

    def use_runway(self) -> Generator[simpy.Event, Any, float]:
        """Wait for a runway, hold it during the occupancy time and release it.

        Use it with ``yield from`` inside a flight process.

        Returns:
            The instant the runway was granted, which is taken as the instant
            of the movement (takeoff or landing).
        """
        with self._runways.request() as req:
            yield req
            granted_at = self.env.now
            yield self.env.timeout(self.runway_occupancy)
        return granted_at

    @property
    def runway_count(self) -> int:
        """Number of runways."""
        return int(self._runways.capacity)

    @property
    def in_use(self) -> int:
        """Number of runways currently held by a movement."""
        return self._runways.count

    @property
    def queue_length(self) -> int:
        """Number of movements waiting for a runway."""
        return len(self._runways.queue)

    def __repr__(self) -> str:
        return f"Airport('{self.iata}', runways={self.runway_count})"
