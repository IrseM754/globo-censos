"""Total population of Andorra's parishes (Phase 0c F2): parsing of the Departament d'Estadística table 798."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_estadistica_andorra_population as ad  # noqa: E402

PARISHES = {"AD-02": "Canillo", "AD-03": "Encamp", "AD-04": "La Massana", "AD-05": "Ordino",
            "AD-06": "Sant Julià de Lòria", "AD-07": "Andorra la Vella", "AD-08": "Escaldes-Engordany"}
NAMES = ["TOTAL", "CANILLO", "ENCAMP", "ORDINO", "LA MASSANA", "ANDORRA LA VELLA", "SANT JULIÀ DE LÒRIA",
         "ESCALDES-ENGORDANY"]


def _ds(newest: list[int]) -> dict:
    codes = [f"01010101000200{i:02d}" for i in range(1, 9)]
    values = []
    for v in newest:
        values += [v - 1, v]   # 2024, 2025
    return {"id": ["DOBJECTID", "SCODIEXTENDED", "TIME_PERIOD"], "size": [1, 8, 2],
            "dimension": {"DOBJECTID": {"category": {"index": {"798": 0}}},
                          "SCODIEXTENDED": {"category": {"index": {c: i for i, c in enumerate(codes)},
                                                         "label": {c: f"POBLACIÓ PER PARRÒQUIA. {n}"
                                                                   for c, n in zip(codes, NAMES)}}},
                          "TIME_PERIOD": {"category": {"index": {"2024": 0, "2025": 1}}}},
            "value": values}


def test_parse_newest_year_and_parish_order():
    df = ad.parse(_ds([28, 1, 2, 3, 4, 5, 6, 7]), PARISHES)
    got = dict(zip(df["region_id"], df["population"]))
    # publisher order: Ordino before La Massana, Andorra la Vella before Sant Julià
    assert got == {"AD-02": 1, "AD-03": 2, "AD-05": 3, "AD-04": 4, "AD-07": 5, "AD-06": 6, "AD-08": 7}
    assert set(df["year"]) == {2025}


def test_parishes_must_add_up_to_the_total():
    with pytest.raises(SystemExit):
        ad.parse(_ds([29, 1, 2, 3, 4, 5, 6, 7]), PARISHES)


def test_name_mismatch_fails():
    with pytest.raises(SystemExit):
        ad.parse(_ds([28, 1, 2, 3, 4, 5, 6, 7]), {**PARISHES, "AD-05": "Encamp"})
