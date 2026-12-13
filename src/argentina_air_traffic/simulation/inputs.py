"""Load the simulation inputs from the processed datasets.

Traffic profiles are converted once, at load time, into dictionaries of NumPy
arrays indexed first by weekday-hour cell, so that the demand generator can
look up every distribution of the current hour directly.

The input files are produced by the notebooks and documented in
``data/README.md``.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

DAYS_PER_WEEK = 7
HOURS_PER_DAY = 24
MOVEMENT_TYPES = frozenset({"takeoff", "landing"})


@dataclass(frozen=True, slots=True)
class CellDistribution:
    """Empirical distribution of the number of flights in one hour of a cell.

    Attributes:
        flights: Observed values of the number of flights ``k``.
        probabilities: ``P(X = k)`` for each value of ``flights``; they sum to one.
    """

    flights: np.ndarray
    probabilities: np.ndarray


Cell = tuple[int, int]
"""Weekday-hour cell: ``(weekday, hour)``, with Monday as 0, in local time."""

DomesticProfiles = dict[Cell, dict[tuple[str, str], CellDistribution]]
"""Distributions per cell and directed route ``(origin, destination)``."""

InternationalProfiles = dict[Cell, dict[tuple[str, str], CellDistribution]]
"""Distributions per cell and ``(airport, movement_type)``."""

FlightTimes = dict[tuple[str, str], float]
"""Flight time in minutes per directed route ``(origin, destination)``."""


def load_domestic_profiles(path: Path) -> DomesticProfiles:
    """Load the domestic profiles (``domestic_flight_distribution.csv``).

    Raises:
        ValueError: If a distribution is invalid or the profiles are incomplete
            (see ``_load_profiles``).
    """
    return _load_profiles(path, ["origin", "destination"])


def load_international_profiles(path: Path) -> InternationalProfiles:
    """Load the international profiles (``international_flight_distribution.csv``).

    Raises:
        ValueError: If a movement type is neither ``takeoff`` nor ``landing``, a
            distribution is invalid or the profiles are incomplete.
    """
    profiles = _load_profiles(path, ["airport", "movement_type"])
    unknown = {
        movement_type
        for distributions in profiles.values()
        for _, movement_type in distributions
    } - MOVEMENT_TYPES
    if unknown:
        raise ValueError(f"Unknown movement types: {sorted(unknown)}.")
    return profiles


def load_flight_times(path: Path) -> FlightTimes:
    """Load the flight time of every directed route (``routes.csv``).

    Raises:
        ValueError: If a route is repeated or has a non-positive flight time.
    """
    routes = pd.read_csv(path)
    repeated = routes.duplicated(["origin", "destination"])
    if repeated.any():
        raise ValueError(f"{int(repeated.sum())} routes are repeated.")
    if (routes["flight_time_min"] <= 0).any():
        raise ValueError("Flight times must be positive.")
    return dict(
        zip(
            zip(routes["origin"], routes["destination"], strict=True),
            routes["flight_time_min"],
            strict=True,
        )
    )


def check_flight_times(domestic: DomesticProfiles, flight_times: FlightTimes) -> None:
    """Check that every route with a domestic profile has a flight time.

    Raises:
        ValueError: If some routes have no flight time.
    """
    routes = {route for distributions in domestic.values() for route in distributions}
    missing = routes - flight_times.keys()
    if missing:
        raise ValueError(f"Routes without flight time: {sorted(missing)}.")


def _load_profiles(
    path: Path, key_columns: list[str]
) -> dict[Cell, dict[tuple[str, str], CellDistribution]]:
    """Load a profile table into distributions indexed by cell and key.

    Args:
        path: CSV with ``key_columns``, ``weekday``, ``hour``, ``flights`` and
            ``probability``, one row per observed value of ``flights``.
        key_columns: The two columns that identify a profile.

    Raises:
        ValueError: If a distribution is invalid (see ``_check_distribution``),
            a cell is missing or the cells do not all have the same keys.
    """
    table = pd.read_csv(path)
    profiles: dict[Cell, dict[tuple[str, str], CellDistribution]] = {}
    for _, group in table.groupby([*key_columns, "weekday", "hour"], sort=False):
        first = group.iloc[0]
        cell = (int(first["weekday"]), int(first["hour"]))
        key = (str(first[key_columns[0]]), str(first[key_columns[1]]))
        distribution = CellDistribution(
            group["flights"].to_numpy(), group["probability"].to_numpy()
        )
        _check_distribution(distribution, f"{key} at cell {cell}")
        profiles.setdefault(cell, {})[key] = distribution
    _check_complete(profiles)
    return profiles


def _check_distribution(distribution: CellDistribution, label: str) -> None:
    """Check that a distribution is a valid probability mass function.

    Raises:
        ValueError: If a value of ``flights`` is negative or repeated, a
            probability is negative, or the probabilities do not sum to one.
    """
    flights, probabilities = distribution.flights, distribution.probabilities
    if (flights < 0).any() or len(np.unique(flights)) != len(flights):
        raise ValueError(f"Invalid flight counts for {label}: {flights}.")
    if (probabilities < 0).any():
        raise ValueError(f"Negative probabilities for {label}.")
    if not np.isclose(probabilities.sum(), 1.0):
        raise ValueError(
            f"Probabilities for {label} sum to {probabilities.sum()}, not one."
        )


def _check_complete(
    profiles: dict[Cell, dict[tuple[str, str], CellDistribution]],
) -> None:
    """Check that the profiles have exactly the cells of a week, with the same keys.

    A missing cell or key would otherwise surface as a ``KeyError`` in the
    middle of a simulation run, far from its cause.

    Raises:
        ValueError: If a cell is missing or out of range, or the cells have
            different keys.
    """
    expected = {
        (weekday, hour)
        for weekday in range(DAYS_PER_WEEK)
        for hour in range(HOURS_PER_DAY)
    }
    missing = expected - profiles.keys()
    if missing:
        raise ValueError(f"{len(missing)} cells are missing, e.g. {min(missing)}.")
    unexpected = profiles.keys() - expected
    if unexpected:
        raise ValueError(f"Cells out of range: {sorted(unexpected)}.")
    keys = {key for distributions in profiles.values() for key in distributions}
    for cell, distributions in profiles.items():
        if distributions.keys() != keys:
            absent = sorted(keys - distributions.keys())
            raise ValueError(f"Cell {cell} has no distribution for {absent}.")
