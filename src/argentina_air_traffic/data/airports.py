"""Airport identifiers and coordinates of the simulated network."""

import re
from collections.abc import Iterable

import pandas as pd
from geopy.distance import geodesic

_DMS_PATTERN = re.compile(
    r"""(?P<lat_deg>\d+)°\s*(?P<lat_min>\d+)'\s*(?P<lat_sec>\d+(?:\.\d+)?)"\s*(?P<lat_hem>[NS])
        \s+
        (?P<lon_deg>\d+)°\s*(?P<lon_min>\d+)'\s*(?P<lon_sec>\d+(?:\.\d+)?)"\s*(?P<lon_hem>[EW])""",
    re.VERBOSE,
)


def select_airports(catalog: pd.DataFrame, iata_codes: Iterable[str]) -> pd.DataFrame:
    """Select network airports from the catalog by IATA code.

    Returns:
        One row per requested airport, in the given order, with ``iata``,
        ``faa``, ``icao``, ``name``, ``latitude``, ``longitude`` and
        ``coordinates_dms``.

    Raises:
        ValueError: If a code is missing, matches several catalog rows, or a
            selected airport lacks an FAA code or coordinates.
    """
    codes = list(iata_codes)
    matches = catalog[catalog["iata"].isin(codes)]

    missing = sorted(set(codes) - set(matches["iata"]))
    if missing:
        raise ValueError(f"IATA codes not found in the catalog: {missing}")
    duplicated = sorted(matches.loc[matches["iata"].duplicated(), "iata"])
    if duplicated:
        raise ValueError(f"IATA codes with several catalog entries: {duplicated}")

    airports = (
        matches.set_index("iata")
        .loc[codes, ["faa", "icao", "name", "latitude", "longitude", "coordinates_dms"]]
        .reset_index()
    )
    incomplete = airports.loc[
        airports[["faa", "latitude", "longitude"]].isna().any(axis=1), "iata"
    ]
    if not incomplete.empty:
        raise ValueError(
            f"Airports without FAA code or coordinates: {list(incomplete)}"
        )
    if airports["faa"].duplicated().any():
        raise ValueError("Several selected airports share an FAA code.")
    return airports


def faa_to_iata(airports: pd.DataFrame) -> dict[str, str]:
    """Return the FAA-to-IATA mapping of the selected airports."""
    return dict(zip(airports["faa"], airports["iata"], strict=True))


def parse_dms(text: str) -> tuple[float, float]:
    """Parse a ``DD°MM'SS"H  DDD°MM'SS"H`` string into decimal (lat, lon).

    Raises:
        ValueError: If the text does not match the expected format.
    """
    match = _DMS_PATTERN.search(text)
    if match is None:
        raise ValueError(f"Unrecognized DMS coordinates: {text!r}")
    parts = match.groupdict()
    lat = _dms_to_decimal(parts["lat_deg"], parts["lat_min"], parts["lat_sec"])
    lon = _dms_to_decimal(parts["lon_deg"], parts["lon_min"], parts["lon_sec"])
    return (
        -lat if parts["lat_hem"] == "S" else lat,
        -lon if parts["lon_hem"] == "W" else lon,
    )


def coordinate_discrepancies(
    airports: pd.DataFrame, reference: pd.DataFrame
) -> pd.DataFrame:
    """Compare airport coordinates against two independent representations.

    Args:
        airports: Output of :func:`select_airports`.
        reference: Geolocated airports with ``icao``, ``latitude`` and
            ``longitude`` (e.g. ``aeropuertos.csv``).

    Returns:
        One row per airport with ``dms_diff_km`` (decimal vs. DMS columns of
        the catalog) and ``reference_diff_km`` (catalog vs. reference; ``NaN``
        when the airport is absent from the reference).
    """
    reference_points: dict[str, tuple[float, float]] = {
        str(icao): (float(lat), float(lon))
        for icao, lat, lon in zip(
            reference["icao"].tolist(),
            reference["latitude"].tolist(),
            reference["longitude"].tolist(),
            strict=True,
        )
    }
    rows = []
    for iata, icao, lat, lon, dms in zip(
        airports["iata"].tolist(),
        airports["icao"].tolist(),
        airports["latitude"].tolist(),
        airports["longitude"].tolist(),
        airports["coordinates_dms"].tolist(),
        strict=True,
    ):
        point = (float(lat), float(lon))
        reference_point = reference_points.get(str(icao))
        rows.append(
            {
                "iata": iata,
                "dms_diff_km": geodesic(point, parse_dms(str(dms))).km,
                "reference_diff_km": (
                    float("nan")
                    if reference_point is None
                    else geodesic(point, reference_point).km
                ),
            }
        )
    return pd.DataFrame(rows)


def _dms_to_decimal(degrees: str, minutes: str, seconds: str) -> float:
    return float(degrees) + float(minutes) / 60 + float(seconds) / 3600
