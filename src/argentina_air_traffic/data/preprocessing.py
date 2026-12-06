"""Filtering and transformation of loaded movement data.

Every function returns a new DataFrame and leaves its input untouched. Filters
never report what they removed; callers should compare row counts before and
after each step and document the exclusions.
"""

from collections.abc import Iterable, Mapping

import pandas as pd

COMMERCIAL_FLIGHT_CLASSES: frozenset[str] = frozenset({"scheduled", "non_scheduled"})


def filter_commercial(movements: pd.DataFrame) -> pd.DataFrame:
    """Keep scheduled and non-scheduled (commercial) movements."""
    return movements[movements["flight_class"].isin(COMMERCIAL_FLIGHT_CLASSES)].copy()


def drop_self_loops(movements: pd.DataFrame) -> pd.DataFrame:
    """Drop movements whose airport and counterpart are the same.

    Their purpose is unknown and they do not represent movement between
    airports.
    """
    is_loop = movements["airport_faa"] == movements["counterpart_code"]
    return movements[~is_loop].copy()


def restrict_to_network(
    movements: pd.DataFrame, faa_to_iata: Mapping[str, str]
) -> pd.DataFrame:
    """Keep movements of the network and add IATA airport identifiers.

    A movement is kept when its airport belongs to the network and, for
    domestic movements, its counterpart also belongs to it. International
    movements are kept regardless of their (foreign) counterpart.

    Adds ``airport`` (IATA) and ``counterpart`` (IATA for domestic movements;
    the source code, usually ICAO, for international ones).

    Args:
        movements: Movements with ``airport_faa``, ``counterpart_code`` and
            ``flight_scope`` columns.
        faa_to_iata: FAA-to-IATA mapping of the network airports.
    """
    in_network = movements["airport_faa"].isin(faa_to_iata)
    domestic = movements["flight_scope"] == "domestic"
    counterpart_in_network = movements["counterpart_code"].isin(faa_to_iata)
    kept = movements[in_network & (~domestic | counterpart_in_network)].copy()

    kept["airport"] = kept["airport_faa"].map(faa_to_iata)
    kept["counterpart"] = kept["counterpart_code"].where(
        kept["flight_scope"] != "domestic",
        kept["counterpart_code"].map(faa_to_iata),
    )
    return kept


def build_timestamps(movements: pd.DataFrame, local_timezone: str) -> pd.DataFrame:
    """Replace ``date_utc`` and ``time_utc`` with timezone-aware timestamps.

    The source records UTC dates (``dd/mm/yyyy``) and times (``h:mm``). They
    are parsed as UTC into ``timestamp_utc``, the canonical column, and
    converted to ``timestamp_local`` for time-of-day and day-of-week analysis.

    Raises:
        ValueError: If any date or time cannot be parsed.
    """
    result = movements.copy()
    utc = pd.to_datetime(
        result["date_utc"] + " " + result["time_utc"],
        format="%d/%m/%Y %H:%M",
        errors="raise",
    ).dt.tz_localize("UTC")
    result["timestamp_utc"] = utc
    result["timestamp_local"] = utc.dt.tz_convert(local_timezone)
    return result.drop(columns=["date_utc", "time_utc"])


def iata_summer_season(year: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Return the IATA summer season of ``year`` as a half-open UTC interval.

    The season starts on the last Sunday of March and ends on the last
    Saturday of October, so the returned interval is
    ``[last Sunday of March 00:00 UTC, last Sunday of October 00:00 UTC)``.
    """
    return _last_sunday(year, 3), _last_sunday(year, 10)


def filter_periods(
    movements: pd.DataFrame,
    periods: Iterable[tuple[pd.Timestamp, pd.Timestamp]],
    column: str = "timestamp_utc",
) -> pd.DataFrame:
    """Keep movements inside any of the half-open ``[start, end)`` periods.

    Raises:
        ValueError: If a period bound is not timezone-aware or ``start`` is
            not before ``end``.
    """
    timestamps = movements[column]
    keep = pd.Series(False, index=movements.index)
    for start, end in periods:
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Period bounds must be timezone-aware.")
        if start >= end:
            raise ValueError(f"Empty or inverted period: {start} >= {end}.")
        keep |= (timestamps >= start) & (timestamps < end)
    return movements[keep].copy()


def _last_sunday(year: int, month: int) -> pd.Timestamp:
    month_end = pd.Timestamp(
        year=year, month=month, day=1, tz="UTC"
    ) + pd.offsets.MonthEnd(0)
    days_after_sunday = (month_end.dayofweek + 1) % 7
    return month_end - pd.Timedelta(days=days_after_sunday)
