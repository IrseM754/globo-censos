"""Jersey Census 2021, Island-wide tables of the report (one unit) and its Natural Earth outline."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statsjersey_census2021 as tj  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "jersey_statsjersey_census2021.csv"
CATALOG = schema.BOUNDARIES_DIR / "JENE511.regions.csv"


@pytest.mark.skipif(not tj.RAW.is_file(), reason="run pipeline/download_statsjersey_census2021_report.py")
def test_transform_raw():
    df = tj.transform()
    totals = df.groupby("variable")["value"].sum()
    assert totals["country_of_birth"] == totals["ethnicity"]
    eth = list(df[df["variable"] == "ethnicity"]["category"])
    assert eth[0] == "White: Jersey" and "Mixed: Other" in eth and not any("*" in c for c in eth)
    assert list(df[df["variable"] == "country_of_birth"]["category"]) == tj.BIRTHPLACES


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_statsjersey_census2021.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"]) == {"JE"}
    for _, g in df.groupby("variable"):
        assert abs(g["share"].sum() - 1) < 1e-9
