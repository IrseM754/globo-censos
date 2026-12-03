"""United States, Census 2000 Summary File 3 for the first year of the timeline (QUESTIONS.md Q125):
pipeline/transform_census_us_sf3_timeline.py. Check figures read from the downloaded Census Bureau files."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_census_us_decennial_timeline as sf1  # noqa: E402
import transform_census_us_sf3_timeline as sf3  # noqa: E402
import validate  # noqa: E402


@pytest.fixture(scope="module")
def result():
    if not sf3.have_raw():
        pytest.skip("run download_census_us_decennial_timeline.py")
    return sf3.transform()


def _get(df, rid, variable, category):
    r = df[(df["region_id"] == rid) & (df["variable"] == variable) & (df["category"] == category)]
    assert len(r) == 1
    return float(r["value"].iloc[0])


def test_valid(result):
    df, labels = result
    assert validate.validate(df, validate.load_region_catalog()) == []
    assert set(df["year"]) == {2000} and set(df["source_id"]) == {sf1.SOURCE_ID}
    assert set(df["boundary_version"]) == {"CB2024"}
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == set(sf3.VARIABLES) == set(labels)
    assert set(d.loc[d["variable"] == "language_at_home", "layer"]) == {"language"}
    sums = d.groupby(["region_id", "level", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    n = d.groupby(["variable", "level"])["region_id"].nunique()
    for variable in sf3.VARIABLES:
        assert n[(variable, "nation")] == 1 and n[(variable, "state")] == 52 and n[(variable, "county")] == 3196
    assert d.groupby("variable")["category"].nunique().to_dict() == {
        "ancestry": 105, "citizenship": 7, "language_at_home": 40, "nativity_place_of_birth": 101}


def test_published_united_states_figures(result):
    df, _ = result
    # Census 2000 SF3, United States record (50 states and DC), as published
    assert _get(df, "US", "nativity_place_of_birth", "Native") == 250314017
    assert _get(df, "US", "nativity_place_of_birth", "Americas: Latin America: Central America: Mexico") == 9177487
    assert _get(df, "US", "citizenship", "Foreign born: Naturalized citizen") == 12542626
    assert _get(df, "US", "citizenship", "Foreign born: Not a citizen") == 18565263
    assert _get(df, "US", "ancestry", "German") == 42885162
    # language: the two published age groups (5 to 17 years, 18 years and over) added
    assert _get(df, "US", "language_at_home", "Speak only English") == 215423557
    assert _get(df, "US", "language_at_home", "Spanish or Spanish Creole") == 28101052
    us = df[(df["region_id"] == "US") & (df["variable"] == "citizenship")]
    assert us["value"].sum() == 281421906       # total population, 1 April 2000


def test_nation_is_not_a_sum_of_states_with_puerto_rico(result):
    df, _ = result
    d = df[(df["variable"] == "citizenship") & (df["category"] != schema.NO_DATA_CATEGORY)]
    states = d[d["level"] == "state"].groupby("region_id")["value"].sum()
    assert "72" in states.index
    assert states.drop("72").sum() == d[d["level"] == "nation"]["value"].sum()


def test_changed_counties_have_no_data(result):
    df, _ = result
    c = df[(df["level"] == "county") & (df["variable"] == "ancestry")]
    nodata = set(c.loc[c["category"] == schema.NO_DATA_CATEGORY, "region_id"])
    assert sf1.CHANGED[2000] <= nodata             # Broomfield and its neighbours, the Alaska and Virginia changes
    assert "08014" in nodata and "02158" not in nodata and "46102" not in nodata   # renamed counties keep their data
    assert {r for r in nodata if r.startswith("09")}                                 # Connecticut planning regions
