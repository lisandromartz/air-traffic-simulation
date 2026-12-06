import pandas as pd
import pytest

from argentina_air_traffic.routes import (
    add_candidate_routes,
    add_geodesic_distance,
    extract_observed_routes,
    flight_time_minutes,
)


def test_extract_observed_routes_keeps_direction_and_counts_takeoffs():
    movements = pd.DataFrame(
        {
            "airport": ["AEP", "AEP", "COR", "COR", "AEP"],
            "counterpart": ["COR", "COR", "AEP", "AEP", "LEMD"],
            "flight_scope": ["domestic"] * 4 + ["international"],
            "movement_type": ["takeoff", "takeoff", "takeoff", "landing", "takeoff"],
        }
    )

    routes = extract_observed_routes(movements)

    assert routes[["origin", "destination", "takeoffs"]].values.tolist() == [
        ["AEP", "COR", 2],
        ["COR", "AEP", 1],
    ]
    assert routes["observed"].all()


def test_add_candidate_routes_adds_both_directions_without_duplicates():
    routes = pd.DataFrame(
        {"origin": ["AEP"], "destination": ["LPG"], "takeoffs": [5], "observed": [True]}
    )

    result = add_candidate_routes(routes, "LPG", ["AEP", "COR", "LPG"])

    assert result[["origin", "destination", "observed"]].values.tolist() == [
        ["AEP", "LPG", True],
        ["COR", "LPG", False],
        ["LPG", "AEP", False],
        ["LPG", "COR", False],
    ]


def test_add_geodesic_distance_matches_reference_and_keeps_missing():
    # One degree of longitude on the equator is 111.319 km on WGS-84.
    airports = pd.DataFrame(
        {"iata": ["AAA", "BBB"], "latitude": [0.0, 0.0], "longitude": [0.0, 1.0]}
    )
    routes = pd.DataFrame(
        {"origin": ["AAA", "BBB", "AAA"], "destination": ["BBB", "AAA", "ZZZ"]}
    )

    result = add_geodesic_distance(routes, airports)

    assert len(result) == len(routes)
    assert result["distance_km"].iloc[0] == pytest.approx(111.319, abs=1e-3)
    assert result["distance_km"].iloc[1] == pytest.approx(result["distance_km"].iloc[0])
    assert pd.isna(result["distance_km"].iloc[2])


def test_add_geodesic_distance_rejects_duplicated_airports():
    airports = pd.DataFrame(
        {"iata": ["AAA", "AAA"], "latitude": [0.0, 0.0], "longitude": [0.0, 1.0]}
    )
    routes = pd.DataFrame({"origin": ["AAA"], "destination": ["AAA"]})

    with pytest.raises(pd.errors.MergeError):
        add_geodesic_distance(routes, airports)


def test_flight_time_minutes():
    assert flight_time_minutes(800.0, 800.0) == pytest.approx(60.0)
    times = flight_time_minutes(pd.Series([0.0, 400.0]), 800.0)
    assert times.tolist() == [0.0, 30.0]


@pytest.mark.parametrize("speed", [0.0, -100.0])
def test_flight_time_minutes_rejects_non_positive_speed(speed):
    with pytest.raises(ValueError):
        flight_time_minutes(100.0, speed)


def test_flight_time_minutes_rejects_negative_distance():
    with pytest.raises(ValueError):
        flight_time_minutes(pd.Series([-1.0]), 800.0)
