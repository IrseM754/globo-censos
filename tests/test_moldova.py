"""Moldova 2014 census (BNS) and the first-level geometry (geoBoundaries MDA ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_bns_moldova as tm  # noqa: E402
import transform_boundaries_moldova_raions as tb  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "moldova_bns_census2014.csv"
CATALOG = schema.BOUNDARIES_DIR / "MDRAI2020.regions.csv"


def test_cells():
    assert tm.num(12.0) == 12.0 and tm.num("-") == 0.0 and tm.num(" - ") == 0.0
    with pytest.raises(ValueError):
        tm.num("x")


def test_header_check():
    tm.check_header("Moldoveni\nМолдоване\nMoldovans", "Moldoveni", "t")
    with pytest.raises(ValueError):
        tm.check_header("Români\nРумыны\nRomanians", "Moldoveni", "t")


def test_units():
    assert len(tb.BNS_NAMES) == 37 and tb.NOT_ENUMERATED <= set(tb.BNS_NAMES)


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_bns_moldova.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    modes = {("culture", "ethnicity"), ("language", "mother_tongue"),
             ("language", "language_usually_spoken"), ("religion", "religion")}
    assert set(zip(df["layer"], df["variable"])) == modes
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 2 * len(modes)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (data["value"] == data["value"].round()).all()
    totals = data.groupby(["region_id", "variable"])["value"].sum().unstack()
    # every mode adds up to the same enumerated population of the unit (sheet 2.1)
    assert (totals.nunique(axis=1) == 1).all()
    assert totals["religion"].sum() == 2804801
