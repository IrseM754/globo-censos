"""Greenland population by place of birth (Statistics Greenland register) and the municipality geometry
(geoBoundaries GRL ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_greenland_municipalities as tb  # noqa: E402
import transform_statgl_greenland as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "greenland_statgl_register.csv"
CATALOG = schema.BOUNDARIES_DIR / "GLMUN2018.regions.csv"


def _dataset(values):
    def dim(labels):
        return {"category": {"index": {str(i): i for i in range(len(labels))},
                             "label": {str(i): lab for i, lab in enumerate(labels)}}}
    return {"id": ["place of birth", "gender", "district", "time"], "size": [3, 1, 2, 1],
            "dimension": {"place of birth": dim(["Total", "Greenland", "Denmark"]), "gender": dim(["Total"]),
                          "district": dim(["Total", "Kommune Kujalleq"]),
                          "time": {"category": {"index": {"2026": 0}, "label": {"2026": "2026"}}}},
            "value": values}


def test_cells():
    places, units, val, year = tg.cells(_dataset([10, 10, 8, 8, 2, 2]))
    assert year == 2026 and units[1] == ("1", "Kommune Kujalleq") and places[2] == ("2", "Denmark")
    assert val["1", "1"] == 8 and val["0", "0"] == 10


def test_transform_country_rows():
    names = list(tb.STATGL_NAMES.values())
    born_gl, born_dk = [5, 4, 3, 2, 1, 1], [1, 1, 1, 0, 0, 1]          # per unit; Total = their sums
    units = [sum(born_gl) + sum(born_dk)] + [a + b for a, b in zip(born_gl, born_dk)]
    ds = _dataset(units + [sum(born_gl)] + born_gl + [sum(born_dk)] + born_dk)
    ds["size"] = [3, 1, 7, 1]
    ds["dimension"]["district"] = {"category": {"index": {str(i): i for i in range(7)},
                                                "label": {str(i): lab for i, lab in enumerate(["Total"] + names)}}}
    df, country, year, n = tg.transform(ds)
    assert country == 20 and year == 2026 and n == 2
    gl = df[df["region_id"] == "GL"]
    assert set(gl["level"]) == {"NUTS0"} and set(gl["boundary_version"]) == {tb.COUNTRY_VERSION}
    assert gl.set_index("category")["value"].to_dict() == {"Greenland": 16.0, "Denmark": 4.0}
    assert "Denmark" not in set(df.loc[df["region_id"] == "GL-QT", "category"])   # zero cells left out
    assert set(df.loc[df["region_id"] == "GL-KU", "level"]) == {tb.LEVEL}


def test_country_geometry():
    path = schema.BOUNDARIES_DIR / f"{tb.COUNTRY_VERSION}.regions.csv"
    if not path.is_file():
        pytest.skip("run pipeline/transform_boundaries_greenland_municipalities.py")
    cat = pd.read_csv(path, dtype=str)
    assert cat[["region_id", "level", "country"]].values.tolist() == [["GL", "NUTS0", "GL"]]


def test_units():
    assert len(tb.STATGL_NAMES) == 6 and tb.STATGL_NAMES["GL-UO"] == "Outside municipalities"


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_statgl_greenland.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df.loc[df["boundary_version"] == "GLMUN2018", "region_id"]) == set(cat["region_id"])
    # Greenland as a whole: the published "Total" unit on the whole-country polygon (Countries level).
    gl = df[df["region_id"] == "GL"]
    assert set(gl["level"]) == {"NUTS0"} and set(gl["boundary_version"]) == {"GLADM2026"}
    units = df[df["boundary_version"] == "GLMUN2018"]
    assert gl["value"].sum() == units["value"].sum()
    assert gl.set_index("category")["value"].to_dict() == units.groupby("category")["value"].sum().to_dict()
    assert set(zip(df["layer"], df["variable"])) == {("culture", "country_of_birth")}
    assert "Total" not in set(df["category"]) and "Greenland" in set(df["category"])
    shares = df.groupby("region_id")["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
