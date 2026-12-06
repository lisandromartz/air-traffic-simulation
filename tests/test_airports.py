import pandas as pd
import pytest

from argentina_air_traffic.data.airports import (
    coordinate_discrepancies,
    faa_to_iata,
    parse_dms,
    select_airports,
)


def _catalog(rows):
    return pd.DataFrame(
        rows,
        columns=[
            "faa",
            "icao",
            "iata",
            "name",
            "latitude",
            "longitude",
            "coordinates_dms",
        ],
    )


AEP = (
    "AER",
    "SABE",
    "AEP",
    "AEROPARQUE",
    -34.55888889,
    -58.41638889,
    "34°33'32\"S  58°24'59\"W",
)
LPG = (
    "PTA",
    "SADL",
    "LPG",
    "LA PLATA",
    -34.96916667,
    -57.89305556,
    "34°58' 9\"S  57°53'35\"W",
)


def test_select_airports_keeps_requested_order():
    airports = select_airports(_catalog([AEP, LPG]), ["LPG", "AEP"])

    assert airports["iata"].tolist() == ["LPG", "AEP"]
    assert faa_to_iata(airports) == {"PTA": "LPG", "AER": "AEP"}


def test_select_airports_rejects_missing_code():
    with pytest.raises(ValueError, match="not found"):
        select_airports(_catalog([AEP]), ["AEP", "LPG"])


def test_select_airports_rejects_ambiguous_code():
    with pytest.raises(ValueError, match="several"):
        select_airports(_catalog([AEP, AEP]), ["AEP"])


def test_select_airports_rejects_missing_coordinates():
    incomplete = (*AEP[:4], None, None, AEP[6])

    with pytest.raises(ValueError, match="coordinates"):
        select_airports(_catalog([incomplete]), ["AEP"])


def test_parse_dms_handles_padded_fields():
    lat, lon = parse_dms("41° 9' 4\"S  71° 9'28\"W")

    assert lat == pytest.approx(-(41 + 9 / 60 + 4 / 3600))
    assert lon == pytest.approx(-(71 + 9 / 60 + 28 / 3600))


def test_parse_dms_rejects_unknown_format():
    with pytest.raises(ValueError):
        parse_dms("-34.5, -58.4")


def test_coordinate_discrepancies_reports_missing_reference():
    airports = select_airports(_catalog([AEP, LPG]), ["AEP", "LPG"])
    reference = pd.DataFrame(
        {"icao": ["SABE"], "latitude": [-34.5592], "longitude": [-58.4156]}
    )

    report = coordinate_discrepancies(airports, reference)

    assert report["iata"].tolist() == ["AEP", "LPG"]
    dms_diff = report["dms_diff_km"].tolist()
    reference_diff = report["reference_diff_km"].tolist()
    assert dms_diff[0] < 0.05
    assert reference_diff[0] < 0.1
    assert pd.isna(reference_diff[1])
