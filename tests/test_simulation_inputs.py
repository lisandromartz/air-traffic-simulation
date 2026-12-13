from pathlib import Path

import pandas as pd
import pytest

from argentina_air_traffic.simulation.inputs import (
    check_flight_times,
    load_domestic_profiles,
    load_flight_times,
    load_international_profiles,
)

ROUTE_COLUMNS = ["origin", "destination"]
INTERNATIONAL_COLUMNS = ["airport", "movement_type"]
ALWAYS_ZERO = ((0, 1.0),)


def _profile_table(
    keys: list[tuple[str, str]],
    key_columns: list[str],
    distribution: tuple[tuple[int, float], ...] = ALWAYS_ZERO,
) -> pd.DataFrame:
    """Complete profile table: every key and cell with the same distribution."""
    return pd.DataFrame(
        [
            {
                key_columns[0]: first,
                key_columns[1]: second,
                "weekday": weekday,
                "hour": hour,
                "flights": flights,
                "probability": probability,
            }
            for first, second in keys
            for weekday in range(7)
            for hour in range(24)
            for flights, probability in distribution
        ]
    )


def _write(tmp_path: Path, table: pd.DataFrame) -> Path:
    path = tmp_path / "table.csv"
    table.to_csv(path, index=False)
    return path


def _load_routes(tmp_path: Path, table: pd.DataFrame):
    return load_domestic_profiles(_write(tmp_path, table))


# --- Profiles ---


def test_domestic_profiles_are_indexed_by_cell_and_route(tmp_path):
    table = _profile_table(
        [("AEP", "COR"), ("COR", "AEP")], ROUTE_COLUMNS, ((0, 0.25), (1, 0.75))
    )

    profiles = _load_routes(tmp_path, table)

    assert len(profiles) == 168
    assert set(profiles[(6, 23)]) == {("AEP", "COR"), ("COR", "AEP")}
    distribution = profiles[(2, 8)][("AEP", "COR")]
    assert distribution.flights.tolist() == [0, 1]
    assert distribution.probabilities.tolist() == [0.25, 0.75]


def test_probabilities_sum_with_rounding_error_is_accepted(tmp_path):
    table = _profile_table(
        [("AEP", "COR")], ROUTE_COLUMNS, ((0, 0.7), (1, 0.2), (2, 0.1))
    )

    profiles = _load_routes(tmp_path, table)

    assert len(profiles) == 168


@pytest.mark.parametrize(
    "distribution",
    [
        ((0, 0.5), (1, 0.4)),  # does not sum to one
        ((0, 1.2), (1, -0.2)),  # negative probability
        ((0, 0.5), (0, 0.5)),  # repeated value of k
        ((-1, 1.0),),  # negative number of flights
    ],
)
def test_invalid_distribution_is_rejected(tmp_path, distribution):
    table = _profile_table([("AEP", "COR")], ROUTE_COLUMNS, distribution)

    with pytest.raises(ValueError):
        _load_routes(tmp_path, table)


def test_missing_cell_is_rejected(tmp_path):
    table = _profile_table([("AEP", "COR")], ROUTE_COLUMNS)
    table = table[~((table["weekday"] == 6) & (table["hour"] == 23))]

    with pytest.raises(ValueError, match="missing"):
        _load_routes(tmp_path, table)


def test_cell_out_of_range_is_rejected(tmp_path):
    table = _profile_table([("AEP", "COR")], ROUTE_COLUMNS)
    extra = table.iloc[[0]].assign(weekday=7)

    with pytest.raises(ValueError, match="out of range"):
        _load_routes(tmp_path, pd.concat([table, extra]))


def test_key_missing_from_a_cell_is_rejected(tmp_path):
    table = _profile_table([("AEP", "COR"), ("COR", "AEP")], ROUTE_COLUMNS)
    absent = (table["origin"] == "COR") & (table["weekday"] == 3) & (table["hour"] == 5)

    with pytest.raises(ValueError, match=r"\(3, 5\)"):
        _load_routes(tmp_path, table[~absent])


def test_international_profiles_are_indexed_by_airport_and_movement(tmp_path):
    table = _profile_table(
        [("EZE", "takeoff"), ("EZE", "landing")], INTERNATIONAL_COLUMNS
    )

    profiles = load_international_profiles(_write(tmp_path, table))

    assert set(profiles[(0, 0)]) == {("EZE", "takeoff"), ("EZE", "landing")}


def test_unknown_movement_type_is_rejected(tmp_path):
    table = _profile_table([("EZE", "departure")], INTERNATIONAL_COLUMNS)

    with pytest.raises(ValueError, match="departure"):
        load_international_profiles(_write(tmp_path, table))


# --- Flight times ---


def _routes(*rows: tuple[str, str, float]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["origin", "destination", "flight_time_min"])


def test_flight_times_by_directed_route(tmp_path):
    table = _routes(("AEP", "COR", 48.8), ("COR", "AEP", 48.8), ("AEP", "LPG", 4.0))

    flight_times = load_flight_times(_write(tmp_path, table))

    assert flight_times == {
        ("AEP", "COR"): 48.8,
        ("COR", "AEP"): 48.8,
        ("AEP", "LPG"): 4.0,
    }


def test_repeated_route_is_rejected(tmp_path):
    table = _routes(("AEP", "COR", 48.8), ("AEP", "COR", 50.0))

    with pytest.raises(ValueError, match="repeated"):
        load_flight_times(_write(tmp_path, table))


@pytest.mark.parametrize("flight_time", [0.0, -1.0])
def test_non_positive_flight_time_is_rejected(tmp_path, flight_time):
    table = _routes(("AEP", "COR", flight_time))

    with pytest.raises(ValueError, match="positive"):
        load_flight_times(_write(tmp_path, table))


def test_check_flight_times(tmp_path):
    profiles = _load_routes(
        tmp_path, _profile_table([("AEP", "COR"), ("COR", "AEP")], ROUTE_COLUMNS)
    )

    check_flight_times(profiles, {("AEP", "COR"): 48.8, ("COR", "AEP"): 48.8})
    with pytest.raises(ValueError, match="COR"):
        check_flight_times(profiles, {("AEP", "COR"): 48.8})
