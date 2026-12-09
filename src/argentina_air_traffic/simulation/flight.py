"""Flights and their life cycle in the simulated network.

Flights are independent entities: aircraft are not tracked across flights.
Domestic flights take off and land in the network. International flights have
a single movement in the network, since their foreign end is not simulated.

All times are in simulation minutes (see ``demand`` for the clock convention).
"""

from collections.abc import Generator
from dataclasses import dataclass
from typing import Any

import simpy

from .airport import Airport


@dataclass(eq=False, slots=True)
class Flight:
    """A flight and the record of its movements.

    The first five fields define the flight when it is created; the rest are
    filled in by ``life_cycle`` as the movements happen, and stay ``None`` for
    movements the flight does not make.

    Attributes:
        flight_id: Unique identifier.
        origin: Departure airport, or ``None`` for an inbound international
            flight.
        destination: Arrival airport, or ``None`` for an outbound international
            flight.
        scheduled_at: Instant of the flight's first movement request in the
            network: the takeoff request for domestic and outbound flights, the
            landing request for inbound flights. Pre-departure operations happen
            before it and are not simulated.
        flight_time: Minutes between leaving the origin runway and requesting
            the landing. Required for domestic flights, ``None`` for
            international ones.
        takeoff_requested_at: Instant the takeoff was requested.
        takeoff_at: Instant the origin runway was granted.
        landing_requested_at: Instant the landing was requested.
        landing_at: Instant the destination runway was granted.
        completed_at: Instant the life cycle ended.

    Raises:
        ValueError: If the flight has no airport, the same origin and
            destination, or a flight time inconsistent with its scope.
    """

    flight_id: int
    origin: Airport | None
    destination: Airport | None
    scheduled_at: float
    flight_time: float | None

    takeoff_requested_at: float | None = None
    takeoff_at: float | None = None
    landing_requested_at: float | None = None
    landing_at: float | None = None
    completed_at: float | None = None

    def __post_init__(self) -> None:
        if self.origin is None and self.destination is None:
            raise ValueError("At least origin or destination must be defined")
        if self.origin == self.destination:
            raise ValueError("Origin and destination can't be equal")
        if not self.is_domestic and self.flight_time is not None:
            raise ValueError("International flights can't define a flight time")
        if self.is_domestic:
            if self.flight_time is None:
                raise ValueError("Flight time must be defined for domestic flights")
            elif self.flight_time <= 0:
                raise ValueError("Flight time can't be less than or equal to 0")

    @property
    def is_domestic(self) -> bool:
        """Whether both ends of the flight are network airports."""
        return (self.origin is not None) and (self.destination is not None)

    @property
    def route(self) -> str:
        """Route label, e.g. ``"AEP-COR"``; ``"INTL"`` stands for the foreign end."""
        iata_origin = self.origin.iata if self.origin is not None else "INTL"
        iata_dest = self.destination.iata if self.destination is not None else "INTL"
        return f"{iata_origin}-{iata_dest}"

    @property
    def takeoff_delay(self) -> float | None:
        """Minutes waited for the origin runway, or ``None`` if not taken off."""
        return (
            self.takeoff_at - self.takeoff_requested_at
            if self.takeoff_at is not None and self.takeoff_requested_at is not None
            else None
        )

    @property
    def landing_delay(self) -> float | None:
        """Minutes waited for the destination runway, or ``None`` if not landed."""
        return (
            self.landing_at - self.landing_requested_at
            if self.landing_at is not None and self.landing_requested_at is not None
            else None
        )

    def to_record(self) -> dict[str, object]:
        """Return a flat record with IATA codes, for building a DataFrame."""
        return {
            "id": self.flight_id,
            "flight_scope": "domestic" if self.is_domestic else "international",
            "origin": self.origin.iata if self.origin is not None else "INTL",
            "destination": self.destination.iata
            if self.destination is not None
            else "INTL",
            "flight_time": self.flight_time,
            "scheduled_at": self.scheduled_at,
            "takeoff_requested_at": self.takeoff_requested_at,
            "takeoff_at": self.takeoff_at,
            "landing_requested_at": self.landing_requested_at,
            "landing_at": self.landing_at,
            "completed_at": self.completed_at,
        }


@dataclass(slots=True, frozen=True)
class OperationalTimes:
    """Airport operational times, in minutes.

    Attributes:
        pre_departure: Operations before the takeoff request. Not simulated
            yet, since they use no resource; kept for when they do.
        post_arrival: Operations after leaving the destination runway.
    """

    pre_departure: float
    post_arrival: float


def life_cycle(
    env: simpy.Environment, flight: Flight, times: OperationalTimes
) -> Generator[simpy.Event, Any]:
    """SimPy process of a flight, from its first movement request to its end.

    Stages, skipping the movements the flight does not make in the network:

    1. Wait until ``scheduled_at``.
    2. Takeoff: request and hold a runway at the origin.
    3. Flight: ``flight_time`` minutes.
    4. Landing: request and hold a runway at the destination.
    5. Post-arrival: ``times.post_arrival`` minutes.

    The process records the instant of each stage in ``flight``.
    """
    yield env.timeout(flight.scheduled_at - env.now)
    if flight.origin is not None:
        flight.takeoff_requested_at = env.now
        flight.takeoff_at = yield from flight.origin.use_runway()
    if flight.flight_time is not None:
        yield env.timeout(flight.flight_time)
    if flight.destination is not None:
        flight.landing_requested_at = env.now
        flight.landing_at = yield from flight.destination.use_runway()
        yield env.timeout(times.post_arrival)
    flight.completed_at = env.now
