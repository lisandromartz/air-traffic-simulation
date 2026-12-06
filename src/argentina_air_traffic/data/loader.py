"""Loading of raw datasets into English, typed DataFrames.

Raw files are never modified. Column names are translated to English
``snake_case`` and categorical values are mapped through explicit dictionaries.
Unknown columns or values raise an error instead of being silently kept or
dropped, so schema changes in new source releases are detected.
"""

from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

# ANAC "Aterrizajes y despegues" ---------------------------------------------

MOVEMENT_COLUMNS: dict[str, str] = {
    "Fecha UTC": "date_utc",
    "Hora UTC": "time_utc",
    "Clase de Vuelo (todos los vuelos)": "flight_class",
    "Clasificación Vuelo": "flight_scope",
    "Tipo de Movimiento": "movement_type",
    "Aeropuerto": "airport_faa",
    "Origen / Destino": "counterpart_code",
    "Aerolinea Nombre": "airline",
    "Aeronave": "aircraft",
    "Pasajeros": "passengers",
    "PAX": "pax",
    "Calidad dato": "data_quality",
}

FLIGHT_CLASS: dict[str, str] = {
    "Regular": "scheduled",
    "No Regular": "non_scheduled",
    "Trabajo Aéreo": "aerial_work",
    "Vuelo Escuela": "flight_school",
    "Vuelo de Adiestramiento": "training",
    "Vuelo Oficial Nacional": "government_national",
    "Vuelo Oficial Extranjero": "government_foreign",
    "Vuelo Privado con Matrícula Nacional": "private_national_registration",
    "Vuelo Privado con Matrícula Extranjera": "private_foreign_registration",
}

FLIGHT_SCOPE: dict[str, str] = {
    "Doméstico": "domestic",
    "Internacional": "international",
}

MOVEMENT_TYPE: dict[str, str] = {
    "Despegue": "takeoff",
    "Aterrizaje": "landing",
}

DATA_QUALITY: dict[str, str] = {
    "DEFINITIVO": "final",
}

_MOVEMENT_VALUE_MAPS: dict[str, dict[str, str]] = {
    "flight_class": FLIGHT_CLASS,
    "flight_scope": FLIGHT_SCOPE,
    "movement_type": MOVEMENT_TYPE,
    "data_quality": DATA_QUALITY,
}

# Datos Argentina "Lista de Aeropuertos" (aeropuertos_detalle.csv) -------------

# The source's ``latitud`` column holds longitudes and ``longitud`` holds
# latitudes; the mapping below swaps them back.
AIRPORT_CATALOG_COLUMNS: dict[str, str] = {
    "local": "faa",
    "oaci": "icao",
    "iata": "iata",
    "tipo": "airport_type",
    "denominacion": "name",
    "coordenadas": "coordinates_dms",
    "latitud": "longitude",
    "longitud": "latitude",
    "provincia": "province",
}

# Datos Argentina "Conectividad Aérea / Aeropuertos" (aeropuertos.csv) ---------

GEOLOCATED_AIRPORT_COLUMNS: dict[str, str] = {
    "aeropuerto": "icao",
    "aeropuerto_etiqueta_anac": "name",
    "latitud": "latitude",
    "longitud": "longitude",
}


def load_movements(paths: Iterable[str | Path]) -> pd.DataFrame:
    """Load and concatenate ANAC movement files.

    Args:
        paths: CSV files in the ANAC format (``;`` separator, decimal comma).

    Returns:
        One row per movement with English column names. Categorical columns
        use English values; ``passengers`` is an integer and ``pax`` a float
        (half-counts occur for domestic flights, which are recorded twice).

    Raises:
        ValueError: If no paths are given, the columns differ from
            ``MOVEMENT_COLUMNS``, a categorical value is not mapped, or
            ``passengers`` contains non-integer values.
    """
    frames = [_read_movement_file(Path(path)) for path in paths]
    if not frames:
        raise ValueError("No movement files were given.")
    return pd.concat(frames, ignore_index=True)


def load_airport_catalog(path: str | Path) -> pd.DataFrame:
    """Load the detailed airport catalog (``aeropuertos_detalle.csv``).

    Codes are stripped and upper-cased; missing codes are ``NA``. Latitude and
    longitude are decimal degrees, with the source's column swap corrected.
    """
    raw = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig")
    catalog = _select_and_rename(raw, AIRPORT_CATALOG_COLUMNS, path)
    for column in ("faa", "icao", "iata"):
        catalog[column] = _normalize_code(catalog[column])
    for column in ("latitude", "longitude"):
        catalog[column] = pd.to_numeric(catalog[column], errors="raise")
    return catalog


def load_geolocated_airports(path: str | Path) -> pd.DataFrame:
    """Load the geolocated airport list (``aeropuertos.csv``).

    Used as an independent reference to validate catalog coordinates.
    """
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    airports = _select_and_rename(raw, GEOLOCATED_AIRPORT_COLUMNS, path)
    airports["icao"] = _normalize_code(airports["icao"])
    for column in ("latitude", "longitude"):
        airports[column] = pd.to_numeric(airports[column], errors="raise")
    return airports


def _read_movement_file(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig")

    missing = set(MOVEMENT_COLUMNS) - set(raw.columns)
    unexpected = set(raw.columns) - set(MOVEMENT_COLUMNS)
    if missing or unexpected:
        raise ValueError(
            f"Unexpected movement schema in {path}: "
            f"missing={sorted(missing)}, unexpected={sorted(unexpected)}"
        )

    movements = raw.rename(columns=MOVEMENT_COLUMNS)
    for column, mapping in _MOVEMENT_VALUE_MAPS.items():
        movements[column] = _map_values(movements[column], mapping, column)

    passengers = _parse_decimal_comma(movements["passengers"])
    if not (passengers % 1 == 0).all():
        raise ValueError(f"Non-integer passenger counts in {path}.")
    movements["passengers"] = passengers.astype("int64")
    movements["pax"] = _parse_decimal_comma(movements["pax"])
    return movements


def _map_values(
    values: pd.Series, mapping: Mapping[str, str], column: str
) -> pd.Series:
    unknown = set(values.dropna().unique()) - set(mapping)
    if unknown:
        raise ValueError(f"Unmapped values in '{column}': {sorted(unknown)}")
    return values.map(mapping).astype(
        pd.CategoricalDtype(categories=list(mapping.values()))
    )


def _parse_decimal_comma(values: pd.Series) -> pd.Series:
    return pd.to_numeric(values.str.replace(",", ".", regex=False), errors="raise")


def _normalize_code(codes: pd.Series) -> pd.Series:
    normalized = codes.str.strip().str.upper()
    return normalized.mask(normalized == "")


def _select_and_rename(
    raw: pd.DataFrame, columns: Mapping[str, str], path: str | Path
) -> pd.DataFrame:
    missing = set(columns) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns in {path}: {sorted(missing)}")
    return raw[list(columns)].rename(columns=columns)
