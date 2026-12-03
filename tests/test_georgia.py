"""Georgia 2024 census (Geostat) and the first-level and municipal geometry (Geostat via OCHA COD-AB)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_georgia_municipalities as tbm  # noqa: E402
import transform_boundaries_georgia_regions as tb  # noqa: E402
import transform_geostat_georgia_census2024 as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "georgia_geostat_census2024.csv"
CATALOG = schema.BOUNDARIES_DIR / "GEADM2019.regions.csv"
MUNI_CATALOG = schema.BOUNDARIES_DIR / "GEMUN2019.regions.csv"


def test_units():
    assert len(tb.CENSUS_NAMES) == 11 and not tb.NOT_ENUMERATED & set(tb.CENSUS_NAMES)
    assert len(tg.REGION_LABELS) == 11 and set(tg.REGION_LABELS.values()) == set(tb.CENSUS_NAMES)


def test_text():
    assert tg.text("  Guria  ") == "Guria" and tg.text("Mtskheta  Municipality") == "Mtskheta Municipality"
    assert tg.text(None) == ""


def test_muni_name():
    assert tg.muni_name("C. Batumi") == "Batumi" and tg.muni_name("Keda Municipality") == "Keda"
    assert tg.muni_name("Sighnagi Municipality") == "Sighnaghi"
    # every dissolved former town merges into a municipality of the same region (same 4-character prefix)
    assert all(t[:4] == m[:4] and t != m for t, m in tbm.MERGED.items())
    assert tbm.UNITS - len(tbm.MERGED) == 63


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_geostat_georgia_census2024.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    muni_cat = pd.read_csv(MUNI_CATALOG, dtype=str)
    muni = df[df["level"] == tbm.LEVEL]
    assert set(muni["region_id"]) == set(muni_cat["region_id"]) and len(muni_cat) == 63
    assert set(muni["boundary_version"]) == {tbm.BOUNDARY_VERSION}
    assert not (muni["category"] == schema.NO_DATA_CATEGORY).any()
    # the self-governed units add up to their regions in every category (Tbilisi has no municipal split)
    m = muni.assign(region=muni["region_id"].str[:4]).groupby(["region", "variable", "category"])["value"].sum()
    df = df[df["level"] == tb.LEVEL]
    r = df[df["region_id"].isin(set(m.index.get_level_values(0)))].groupby(
        ["region_id", "variable", "category"])["value"].sum()
    assert m.rename_axis(r.index.names).sort_index().equals(r.sort_index())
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


COUNTRY = schema.PROCESSED_DIR / "georgia_geostat_census2024_country.csv"


@pytest.mark.skipif(not COUNTRY.is_file(), reason="run pipeline/transform_geostat_georgia_census2024.py")
def test_country_rows():
    """The published "Georgia" row -> "GE" on GEADM2024 (Countries level); Abkhazia and Tskhinvali "no data"."""
    df = schema.coerce(schema.read_table(COUNTRY))
    assert set(df["level"]) == {"NUTS0"} and set(df["boundary_version"]) == {tb.COUNTRY_VERSION}
    assert set(df["region_id"]) == {"GE"} | tb.NOT_ENUMERATED
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 6
    ge = df[df["region_id"] == "GE"]
    assert ge.groupby("variable")["value"].sum().eq(3929581).all()
    assert set(ge["variable"]) == {"ethnicity", "mother_tongue", "religion"}
