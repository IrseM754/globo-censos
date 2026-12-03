"""Belarus 2019 census (Belstat) and the oblast geometry (geoBoundaries BLR ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_belstat_belarus as tb  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "belarus_belstat_census2019.csv"
CATALOG = schema.BOUNDARIES_DIR / "BYOBL2005.regions.csv"


def test_segmentation_uses_the_table_arithmetic():
    # "1 171 835  934 925" style lines: thousands and columns are both separated by spaces.
    tokens = "7 990 719 1 171 835 934 925 1 211 234 701 190 1 753 122 1 302 780 915 633".split()
    got = tb.unique(tokens, 8, lambda s: s[0] == sum(s[1:]), "белорусы")
    assert got == [7990719, 1171835, 934925, 1211234, 701190, 1753122, 1302780, 915633]
    # A dash is a zero on its own.
    assert list(tb.segmentations(["5", "–", "12"], 3)) == [[5, 0, 12]]


def test_two_readings_are_rejected():
    # "12 345 678" as two figures: 12 | 345 678 or 12 345 | 678 -> ambiguous without a check.
    with pytest.raises(ValueError):
        tb.unique(["12", "345", "678"], 2, lambda s: True, "two readings")
    assert tb.unique(["12", "345", "678"], 2, lambda s: s[0] == 12, "checked") == [12, 345678]


def test_catalog_has_the_six_oblasts_and_minsk_city():
    cat = pd.read_csv(CATALOG, dtype=str)
    assert sorted(cat["region_id"]) == sorted(code for code, _ in tb.REGIONS)
    assert set(cat["level"]) == {"oblast"} and set(cat["country"]) == {"BY"}


def test_processed_file_partitions_each_total():
    df = schema.coerce(schema.read_table(PROCESSED))
    # The Republic line of the same tables -> "BY" on the whole-country polygon (Countries level).
    rep = df[df["region_id"] == tb.COUNTRY_ID]
    assert set(rep["level"]) == {"NUTS0"} and set(rep["boundary_version"]) == {"BYADM2019"}
    assert set(rep["variable"]) == {"ethnicity", "mother_tongue", "language_at_home"}
    assert rep.groupby("variable")["value"].sum().eq(9_413_446).all()
    obl = df[df["region_id"] != tb.COUNTRY_ID]
    r = rep.set_index(["variable", "category"])["value"]
    assert r.equals(obl.groupby(["variable", "category"])["value"].sum().reindex(r.index))
    df = obl
    assert set(df["region_id"]) == {code for code, _ in tb.REGIONS}
    assert set(df["variable"]) == {"ethnicity", "mother_tongue", "language_at_home"}
    sums = df.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Same total population in every variable of a region (all from the census of 4 October 2019).
    totals = df.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (totals.nunique(axis=1) == 1).all()
    assert int(totals["ethnicity"].sum()) == 9_413_446  # published total of the Republic
    eth = df[df["variable"] == "ethnicity"]
    assert eth["category"].nunique() == tb.N_NATIONALITIES + 1
    resid = df[df["category"].str.startswith("Not published")]
    assert (resid["value"] >= 0).all() and resid["share"].max() < 0.1
