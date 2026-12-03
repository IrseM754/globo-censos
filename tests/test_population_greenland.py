"""Total population of Greenland's municipalities (Phase 0c F2): parsing of Statistics Greenland BEXSTB."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_statgl_population as gl  # noqa: E402


def _ds(sermersooq: int = 20) -> dict:
    labels = {"GRL": "Total", "955": "Kommune Kujalleq", "956": "Kommuneqarfik Sermersooq", "957": "Qeqqata Kommunia",
              "959": "Kommune Qeqertalik", "960": "Avannaata Kommunia", "961": "Outside municipalities"}
    one = lambda code, label: {"category": {"index": {code: 0}, "label": {code: label}}}  # noqa: E731
    return {"id": ["residence", "place of birth", "gender", "municipality", "time"], "size": [1, 1, 1, 7, 1],
            "dimension": {"residence": one("0", "Total"), "place of birth": one("T", "Total"),
                          "gender": one("T", "Total"), "time": one("2026", "2026"),
                          "municipality": {"category": {"index": {c: i for i, c in enumerate(labels)},
                                                        "label": labels}}},
            "value": [70, 10, sermersooq, 10, 10, 19, 1]}


def test_parse_municipalities():
    df = gl.parse(_ds())
    got = dict(zip(df["region_id"], df["population"]))
    assert got == {"GL-KU": 10, "GL-SM": 20, "GL-QE": 10, "GL-QT": 10, "GL-AV": 19, "GL-UO": 1, "GL": 70}   # GL = published Greenland total
    assert set(df["year"]) == {2026} and set(df["boundary_version"]) == {"GLMUN2018", "GLADM2026"}


def test_municipalities_must_add_up_to_the_total():
    with pytest.raises(SystemExit):
        gl.parse(_ds(sermersooq=21))
