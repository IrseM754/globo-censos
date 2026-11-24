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


def test_units():
    assert len(tb.STATGL_NAMES) == 6 and tb.STATGL_NAMES["GL-UO"] == "Outside municipalities"


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_statgl_greenland.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    assert set(zip(df["layer"], df["variable"])) == {("culture", "country_of_birth")}
    assert "Total" not in set(df["category"]) and "Greenland" in set(df["category"])
    shares = df.groupby("region_id")["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
