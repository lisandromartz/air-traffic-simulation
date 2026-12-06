"""Directed routes of the network, geodesic distances and flight times.

Routes are directed pairs: ``A -> B`` and ``B -> A`` are different routes even
though they share a distance. Distances are static route attributes, computed
once before simulation runs.
"""

from collections.abc import Iterable
from typing import overload

import pandas as pd
from geopy.distance import geodesic

ROUTE_COLUMNS: list[str] = ["origin", "destination"]


def extract_observed_routes(movements: pd.DataFrame) -> pd.DataFrame:
    """Extract the directed domestic routes present in the movements.

    Takeoffs are used because each contains both endpoints: ``airport`` is the
    origin and ``counterpart`` the destination.

    Returns:
        Columns ``origin``, ``destination``, ``takeoffs`` (number of observed
        takeoffs) and ``observed`` (always ``True``), sorted by route.
    """
    takeoffs = movements[
        (movements["flight_scope"] == "domestic")
        & (movements["movement_type"] == "takeoff")
    ]
    routes = (
        takeoffs.rename(columns={"airport": "origin", "counterpart": "destination"})
        .groupby(ROUTE_COLUMNS, observed=True)
        .size()
        .rename("takeoffs")
        .reset_index()
        .sort_values(ROUTE_COLUMNS, ignore_index=True)
    )
    routes["observed"] = True
    return routes


def add_candidate_routes(
    routes: pd.DataFrame, airport: str, partners: Iterable[str]
) -> pd.DataFrame:
    """Add both directions between ``airport`` and each partner if missing.

    Added routes have ``takeoffs = 0`` and ``observed = False``. Routes that
    already exist are left unchanged.
    """
    candidates = pd.DataFrame(
        [
            pair
            for partner in partners
            if partner != airport
            for pair in ((airport, partner), (partner, airport))
        ],
        columns=ROUTE_COLUMNS,
    )
    existing = pd.MultiIndex.from_frame(routes[ROUTE_COLUMNS])
    new = candidates[~pd.MultiIndex.from_frame(candidates).isin(existing)].copy()
    new["takeoffs"] = 0
    new["observed"] = False
    return pd.concat([routes, new], ignore_index=True).sort_values(
        ROUTE_COLUMNS, ignore_index=True
    )


def add_geodesic_distance(routes: pd.DataFrame, airports: pd.DataFrame) -> pd.DataFrame:
    """Add endpoint coordinates and the WGS-84 geodesic distance in km.

    Routes whose endpoints lack coordinates are kept with ``distance_km`` set
    to ``NaN`` so they can be reported instead of silently discarded.

    Args:
        routes: Directed routes with ``origin`` and ``destination`` IATA codes.
        airports: Airports with unique ``iata``, ``latitude`` and ``longitude``.
    """
    coords = airports[["iata", "latitude", "longitude"]]
    result = routes
    for end in ("origin", "destination"):
        result = result.merge(
            coords.rename(
                columns={
                    "iata": end,
                    "latitude": f"{end}_latitude",
                    "longitude": f"{end}_longitude",
                }
            ),
            on=end,
            how="left",
            validate="many_to_one",
        )

    coord_columns = [
        "origin_latitude",
        "origin_longitude",
        "destination_latitude",
        "destination_longitude",
    ]
    complete = result[coord_columns].notna().all(axis=1)
    result["distance_km"] = float("nan")
    result.loc[complete, "distance_km"] = [
        geodesic((o_lat, o_lon), (d_lat, d_lon)).km
        for o_lat, o_lon, d_lat, d_lon in result.loc[
            complete, coord_columns
        ].itertuples(index=False)
    ]
    return result


@overload
def flight_time_minutes(distance_km: float, cruise_speed_kmh: float) -> float: ...
@overload
def flight_time_minutes(
    distance_km: pd.Series, cruise_speed_kmh: float
) -> pd.Series: ...
def flight_time_minutes(
    distance_km: float | pd.Series, cruise_speed_kmh: float
) -> float | pd.Series:
    """Approximate flight time as distance over a constant cruise speed.

    ``t = 60 * d / v``. This ignores airways, departure and arrival procedures
    and climb/descent, so it underestimates real block times, especially on
    short routes.

    Raises:
        ValueError: If the speed is not positive or a distance is negative.
    """
    if cruise_speed_kmh <= 0:
        raise ValueError(f"Cruise speed must be positive, got {cruise_speed_kmh}.")
    if (pd.Series(distance_km) < 0).any():
        raise ValueError("Distances must be non-negative.")
    return 60 * distance_km / cruise_speed_kmh
