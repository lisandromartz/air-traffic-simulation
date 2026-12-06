import pandas as pd
import pytest

from argentina_air_traffic.data.loader import (
    MOVEMENT_COLUMNS,
    load_airport_catalog,
    load_movements,
)

HEADER = ";".join(MOVEMENT_COLUMNS)


def _write_movements(path, rows):
    path.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    return path


def test_load_movements_translates_columns_and_values(tmp_path):
    path = _write_movements(
        tmp_path / "mv.csv",
        [
            "01/01/2025;0:00;Regular;Doméstico;Despegue;AER;CBA;X;A320;"
            "167,00;83,50;DEFINITIVO",
            "01/01/2025;0:03;No Regular;Internacional;Aterrizaje;EZE;LEMD;Y;B788;"
            "281,00;281,00;DEFINITIVO",
        ],
    )

    movements = load_movements([path])

    assert list(movements.columns) == list(MOVEMENT_COLUMNS.values())
    assert movements["flight_class"].tolist() == ["scheduled", "non_scheduled"]
    assert movements["flight_scope"].tolist() == ["domestic", "international"]
    assert movements["movement_type"].tolist() == ["takeoff", "landing"]
    assert movements["passengers"].tolist() == [167, 281]
    assert movements["pax"].tolist() == [83.5, 281.0]
    assert movements["passengers"].dtype == "int64"


def test_load_movements_concatenates_files(tmp_path):
    row = (
        "01/01/2025;0:00;Regular;Doméstico;Despegue;AER;CBA;X;A320;1,00;0,50;DEFINITIVO"
    )
    paths = [_write_movements(tmp_path / f"mv{i}.csv", [row]) for i in range(3)]

    assert len(load_movements(paths)) == 3


def test_load_movements_rejects_unmapped_value(tmp_path):
    path = _write_movements(
        tmp_path / "mv.csv",
        [
            "01/01/2025;0:00;Regular;Doméstico;Despegue;AER;CBA;X;A320;1,00;1,00;PROVISORIO"
        ],
    )

    with pytest.raises(ValueError, match="data_quality"):
        load_movements([path])


def test_load_movements_rejects_schema_change(tmp_path):
    path = tmp_path / "mv.csv"
    path.write_text("Fecha UTC;Otra\n01/01/2025;x\n", encoding="utf-8")

    with pytest.raises(ValueError, match="schema"):
        load_movements([path])


def test_load_movements_rejects_fractional_passengers(tmp_path):
    path = _write_movements(
        tmp_path / "mv.csv",
        [
            "01/01/2025;0:00;Regular;Doméstico;Despegue;AER;CBA;X;A320;1,50;1,00;DEFINITIVO"
        ],
    )

    with pytest.raises(ValueError, match="passenger"):
        load_movements([path])


def test_load_movements_requires_files():
    with pytest.raises(ValueError):
        load_movements([])


def test_load_airport_catalog_swaps_coordinates_and_normalizes_codes(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "local;oaci;iata;tipo;denominacion;coordenadas;latitud;longitud;provincia\n"
        ' pta ;sadl;LPG;Aeródromo;LA PLATA;"34°58\' 9""S  57°53\'35""W";'
        "-57.89305556;-34.96916667;BUENOS AIRES\n"
        'HLP;;;Helipuerto;X;"34°57\'35""S  57°53\'35""W";-57.89;-34.95;BA\n',
        encoding="utf-8-sig",
    )

    catalog = load_airport_catalog(path)

    lpg = catalog.iloc[0]
    assert (lpg["faa"], lpg["icao"], lpg["iata"]) == ("PTA", "SADL", "LPG")
    assert lpg["latitude"] == pytest.approx(-34.96916667)
    assert lpg["longitude"] == pytest.approx(-57.89305556)
    assert pd.isna(catalog.iloc[1]["iata"])
