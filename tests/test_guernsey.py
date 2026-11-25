"""Guernsey Electronic Census (country of birth, one unit) and the Bailiwick split into Guernsey, Alderney and Sark."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_guernsey_islands as tb  # noqa: E402
import transform_gov_guernsey_ecensus as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "guernsey_ecensus_register.csv"
CATALOG = schema.BOUNDARIES_DIR / "GGISL2021.regions.csv"


def test_unit_of():
    def at(x, y):
        return box(x - 0.001, y - 0.001, x + 0.001, y + 0.001)
    assert tb.unit_of(at(-2.58, 49.46)) == tb.GUERNSEY    # Guernsey island
    assert tb.unit_of(at(-2.448, 49.473)) == tb.GUERNSEY  # Herm
    assert tb.unit_of(at(-2.667, 49.46)) == tb.GUERNSEY   # Lihou
    assert tb.unit_of(at(-2.20, 49.717)) == tb.ALDERNEY
    assert tb.unit_of(at(-2.36, 49.428)) == tb.SARK
    assert tb.unit_of(at(-2.386, 49.432)) == tb.SARK      # Brecqhou
    assert Point(0, 0)  # shapely import sanity


@pytest.mark.skipif(not tg.RAW.is_file(), reason="run pipeline/download_gov_guernsey_ecensus.py")
def test_read_raw():
    year, cats, total = tg.read()
    assert year >= 2023 and sum(cats.values()) == total
    assert "Guernsey" in cats and "Country of birth unknown" in cats and "TOTAL" not in cats


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_gov_guernsey_ecensus.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    nodata = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nodata["region_id"]) == {tb.ALDERNEY, tb.SARK}
    g = df[df["region_id"] == tb.GUERNSEY]
    assert abs(g["share"].sum() - 1) < 1e-9
