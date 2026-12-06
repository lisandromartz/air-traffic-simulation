"""Probabilistic traffic profiles from historical movements.

A profile describes, for each key (e.g. a directed route, or an airport and
movement type) and each weekday-hour cell, the distribution of the number of
flights observed in one hour. It is estimated from a complete hourly grid that
includes hours without flights, so that zero counts are represented.

Weekdays follow pandas' convention: Monday is 0 and Sunday is 6. Weekdays and
hours are taken from the timestamps given, which should be local time.
"""

from collections.abc import Iterable, Sequence

import pandas as pd

CELL_COLUMNS: list[str] = ["weekday", "hour"]


def hourly_slots(
    periods: Iterable[tuple[pd.Timestamp, pd.Timestamp]], timezone: str
) -> pd.DatetimeIndex:
    """Return every hour start within the half-open ``[start, end)`` periods.

    Args:
        periods: Timezone-aware period bounds, aligned to whole hours.
        timezone: Time zone of the returned slots.

    Raises:
        ValueError: If a bound is not timezone-aware or not on the hour, or a
            period is empty.
    """
    ranges = []
    for start, end in periods:
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Period bounds must be timezone-aware.")
        if start >= end:
            raise ValueError(f"Empty or inverted period: {start} >= {end}.")
        if start != start.floor("h") or end != end.floor("h"):
            raise ValueError("Period bounds must be aligned to whole hours.")
        ranges.append(pd.date_range(start, end, freq="h", inclusive="left"))
    if not ranges:
        raise ValueError("No periods were given.")
    slots = ranges[0].append(ranges[1:]) if len(ranges) > 1 else ranges[0]
    return pd.DatetimeIndex(slots).tz_convert(timezone)


def hourly_counts(
    movements: pd.DataFrame,
    keys: Sequence[str],
    slots: pd.DatetimeIndex,
    timestamp_column: str = "timestamp_local",
) -> pd.DataFrame:
    """Count movements per key and hour, including hours without movements.

    Every key combination present in ``movements`` gets one row per slot.

    Returns:
        Columns ``keys``, ``hour_start`` (the slot) and ``flights`` (count).

    Raises:
        ValueError: If a movement falls outside the slots, which would mean the
            movements and the periods are inconsistent.
    """
    hour_start = movements[timestamp_column].dt.floor("h")
    outside = ~hour_start.isin(slots)
    if outside.any():
        raise ValueError(f"{int(outside.sum())} movements fall outside the slots.")

    observed = (
        movements[list(keys)]
        .assign(hour_start=hour_start)
        .groupby([*keys, "hour_start"], observed=True)
        .size()
        .rename("flights")
        .reset_index()
    )
    grid = (
        observed[list(keys)]
        .drop_duplicates()
        .merge(pd.DataFrame({"hour_start": slots}), how="cross")
    )
    counts = grid.merge(observed, on=[*keys, "hour_start"], how="left")
    counts["flights"] = counts["flights"].fillna(0).astype("int64")
    return counts


def summarize_profile(counts: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Summarize hourly counts per key and weekday-hour cell.

    Returns:
        Columns ``keys``, ``weekday``, ``hour``, ``observations`` (number of
        hours observed in the cell), ``mean`` (expected flights per hour),
        ``variance`` (sample variance) and ``p_any`` (share of hours with at
        least one flight).
    """
    return (
        _with_cell(counts)
        .groupby([*keys, *CELL_COLUMNS], observed=True)["flights"]
        .agg(
            observations="size",
            mean="mean",
            variance="var",
            p_any=lambda flights: (flights > 0).mean(),
        )
        .reset_index()
    )


def empirical_distribution(counts: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Estimate ``P(X = k)`` per key and weekday-hour cell.

    ``X`` is the number of flights in one hour of the cell. Only observed
    values of ``k`` are listed; the probabilities of each cell sum to one.

    Returns:
        Columns ``keys``, ``weekday``, ``hour``, ``flights`` (``k``) and
        ``probability``, sorted by key, cell and ``k``.
    """
    group = [*keys, *CELL_COLUMNS]
    return (
        _with_cell(counts)
        .groupby(group, observed=True)["flights"]
        .value_counts(normalize=True)
        .rename("probability")
        .reset_index()
        .sort_values([*group, "flights"], ignore_index=True)
    )


def _with_cell(counts: pd.DataFrame) -> pd.DataFrame:
    return counts.assign(
        weekday=counts["hour_start"].dt.dayofweek,
        hour=counts["hour_start"].dt.hour,
    )
