"""Georgia 2024 census (Geostat) and the first-level geometry (Geostat via OCHA COD-AB)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_georgia_regions as tb  # noqa: E402
import transform_geostat_georgia_census2024 as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "georgia_geostat_census2024.csv"
CATALOG = schema.BOUNDARIES_DIR / "GEADM2019.regions.csv"


def test_units():
    assert len(tb.CENSUS_NAMES) == 11 and not tb.NOT_ENUMERATED & set(tb.CENSUS_NAMES)
    assert len(tg.REGION_LABELS) == 11 and set(tg.REGION_LABELS.values()) == set(tb.CENSUS_NAMES)


def test_text():
    assert tg.text("  Guria  ") == "Guria" and tg.text("Mtskheta  Municipality") == "Mtskheta Municipality"
    assert tg.text(None) == ""


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_geostat_georgia_census2024.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    assert (df["year"] == 2024).all()
    modes = {("culture", "ethnicity"), ("language", "mother_tongue"), ("religion", "religion")}
    assert set(zip(df["layer"], df["variable"])) == modes
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 2 * len(modes)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    totals = data.groupby(["region_id", "variable"])["value"].sum().unstack()
    # every mode adds up to the same population of the region, and to Georgia's 3 929 581 (14 Nov 2024)
    assert (totals.nunique(axis=1) == 1).all()
    assert totals["religion"].sum() == 3929581
