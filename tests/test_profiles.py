import pandas as pd
import pytest

from argentina_air_traffic.traffic.profiles import (
    empirical_distribution,
    hourly_counts,
    hourly_slots,
    summarize_profile,
)

TZ = "America/Argentina/Buenos_Aires"
# Monday 2025-06-02 00:00 local time is 03:00 UTC.
MONDAY = pd.Timestamp("2025-06-02 03:00", tz="UTC")
WEEK = pd.Timedelta(days=7)


def _local(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=TZ)


def _movements(timestamps: list[str], origin: str = "AEP", destination: str = "COR"):
    return pd.DataFrame(
        {
            "origin": [origin] * len(timestamps),
            "destination": [destination] * len(timestamps),
            "timestamp_local": [_local(t) for t in timestamps],
        }
    )


def test_hourly_slots_covers_half_open_periods_in_local_time():
    periods = [
        (MONDAY, MONDAY + pd.Timedelta(hours=2)),
        (MONDAY + WEEK, MONDAY + WEEK + pd.Timedelta(hours=1)),
    ]

    slots = hourly_slots(periods, TZ)

    assert len(slots) == 3
    assert slots[0] == _local("2025-06-02 00:00")
    assert str(slots.tz) == TZ


@pytest.mark.parametrize(
    "period",
    [
        (pd.Timestamp("2025-06-02"), pd.Timestamp("2025-06-03")),
        (MONDAY, MONDAY),
        (MONDAY + pd.Timedelta(minutes=30), MONDAY + pd.Timedelta(hours=2)),
    ],
)
def test_hourly_slots_rejects_invalid_periods(period):
    with pytest.raises(ValueError):
        hourly_slots([period], TZ)


def test_hourly_counts_includes_hours_without_flights():
    slots = hourly_slots([(MONDAY, MONDAY + pd.Timedelta(hours=3))], TZ)
    movements = _movements(["2025-06-02 00:10", "2025-06-02 00:50", "2025-06-02 02:05"])

    counts = hourly_counts(movements, ["origin", "destination"], slots)

    assert counts["flights"].tolist() == [2, 0, 1]
    assert counts["hour_start"].tolist() == list(slots)


def test_hourly_counts_keeps_keys_separate():
    slots = hourly_slots([(MONDAY, MONDAY + pd.Timedelta(hours=1))], TZ)
    movements = pd.concat(
        [
            _movements(["2025-06-02 00:10"]),
            _movements(["2025-06-02 00:20", "2025-06-02 00:30"], "COR", "AEP"),
        ]
    )

    counts = hourly_counts(movements, ["origin", "destination"], slots)

    assert counts.set_index("origin")["flights"].to_dict() == {"AEP": 1, "COR": 2}


def test_hourly_counts_rejects_movements_outside_slots():
    slots = hourly_slots([(MONDAY, MONDAY + pd.Timedelta(hours=1))], TZ)
    movements = _movements(["2025-06-02 05:00"])

    with pytest.raises(ValueError, match="outside"):
        hourly_counts(movements, ["origin", "destination"], slots)


def _three_mondays():
    # Monday 00:00-01:00 local over three weeks, with 0, 1 and 2 flights.
    slots = hourly_slots(
        [
            (MONDAY + i * WEEK, MONDAY + i * WEEK + pd.Timedelta(hours=1))
            for i in range(3)
        ],
        TZ,
    )
    movements = _movements(["2025-06-09 00:15", "2025-06-16 00:15", "2025-06-16 00:45"])
    return hourly_counts(movements, ["origin", "destination"], slots)


def test_summarize_profile():
    summary = summarize_profile(_three_mondays(), ["origin", "destination"])

    assert len(summary) == 1
    row = summary.iloc[0]
    assert (row["weekday"], row["hour"], row["observations"]) == (0, 0, 3)
    assert row["mean"] == pytest.approx(1.0)
    assert row["variance"] == pytest.approx(1.0)
    assert row["p_any"] == pytest.approx(2 / 3)


def test_empirical_distribution_includes_zero_and_sums_to_one():
    distribution = empirical_distribution(_three_mondays(), ["origin", "destination"])

    assert distribution["flights"].tolist() == [0, 1, 2]
    assert distribution["probability"].tolist() == pytest.approx([1 / 3] * 3)
    assert distribution["probability"].sum() == pytest.approx(1.0)
