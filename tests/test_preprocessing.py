import pandas as pd
import pytest

from argentina_air_traffic.data.preprocessing import (
    build_timestamps,
    drop_self_loops,
    filter_commercial,
    filter_periods,
    iata_summer_season,
    restrict_to_network,
)

BUENOS_AIRES = "America/Argentina/Buenos_Aires"


def _movements(**columns):
    return pd.DataFrame(columns)


def test_filter_commercial_keeps_scheduled_and_non_scheduled():
    movements = _movements(flight_class=["scheduled", "non_scheduled", "flight_school"])

    assert filter_commercial(movements)["flight_class"].tolist() == [
        "scheduled",
        "non_scheduled",
    ]


def test_drop_self_loops():
    movements = _movements(
        airport_faa=["AER", "AER", "EZE"], counterpart_code=["AER", "CBA", "EZE"]
    )

    assert drop_self_loops(movements)["counterpart_code"].tolist() == ["CBA"]


def test_restrict_to_network_maps_codes_and_keeps_international():
    faa_to_iata = {"AER": "AEP", "CBA": "COR"}
    movements = _movements(
        airport_faa=["AER", "AER", "AER", "ECA"],
        counterpart_code=["CBA", "ECA", "LEMD", "AER"],
        flight_scope=["domestic", "domestic", "international", "domestic"],
    )

    result = restrict_to_network(movements, faa_to_iata)

    assert result["airport"].tolist() == ["AEP", "AEP"]
    assert result["counterpart"].tolist() == ["COR", "LEMD"]


def test_build_timestamps_interprets_source_as_utc():
    # 01:30 UTC on 2 Jan is 22:30 local time on 1 Jan (UTC-3).
    movements = _movements(date_utc=["02/01/2025"], time_utc=["1:30"])

    result = build_timestamps(movements, BUENOS_AIRES)

    assert result["timestamp_utc"].iloc[0] == pd.Timestamp("2025-01-02 01:30", tz="UTC")
    local = result["timestamp_local"].iloc[0]
    assert (local.day, local.hour, local.minute) == (1, 22, 30)
    assert "date_utc" not in result.columns


def test_build_timestamps_rejects_malformed_values():
    movements = _movements(date_utc=["2025-01-02"], time_utc=["1:30"])

    with pytest.raises(ValueError):
        build_timestamps(movements, BUENOS_AIRES)


@pytest.mark.parametrize(
    ("year", "start", "end"),
    [
        (2023, "2023-03-26", "2023-10-29"),
        (2024, "2024-03-31", "2024-10-27"),
        (2025, "2025-03-30", "2025-10-26"),
    ],
)
def test_iata_summer_season(year, start, end):
    assert iata_summer_season(year) == (
        pd.Timestamp(start, tz="UTC"),
        pd.Timestamp(end, tz="UTC"),
    )


def test_filter_periods_is_half_open():
    start, end = iata_summer_season(2025)
    second = pd.Timedelta(seconds=1)
    movements = _movements(
        timestamp_utc=[start - second, start, end - second, end],
        label=["before", "start", "last", "end"],
    )

    assert filter_periods(movements, [(start, end)])["label"].tolist() == [
        "start",
        "last",
    ]


def test_filter_periods_compares_instants_across_timezones():
    start, end = iata_summer_season(2025)
    # 21:00 local on the day before the season is 00:00 UTC: inside.
    inside = start.tz_convert(BUENOS_AIRES)
    movements = _movements(timestamp_local=[inside])

    assert len(filter_periods(movements, [(start, end)], column="timestamp_local")) == 1


def test_filter_periods_rejects_naive_or_inverted_bounds():
    movements = _movements(timestamp_utc=[pd.Timestamp("2025-05-01", tz="UTC")])

    with pytest.raises(ValueError):
        filter_periods(
            movements, [(pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"))]
        )
    start, end = iata_summer_season(2025)
    with pytest.raises(ValueError):
        filter_periods(movements, [(end, start)])
