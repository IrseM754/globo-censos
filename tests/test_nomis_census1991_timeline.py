"""Great Britain, 1991 Census via Nomis, for the first year of the timeline (QUESTIONS.md Q125):
pipeline/transform_nomis_census1991_timeline.py. Check figures read from the downloaded Nomis files."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_nomis_census1991_timeline as uk  # noqa: E402
import validate  # noqa: E402


@pytest.fixture(scope="module")
def result():
    if not uk.have_raw():
        pytest.skip("run download_nomis_census1991_timeline.py")
    return uk.transform()


def _get(df, rid, variable, category):
    r = df[(df["region_id"] == rid) & (df["variable"] == variable) & (df["category"] == category)]
    assert len(r) == 1
    return float(r["value"].iloc[0])


def test_valid(result):
    df, labels = result
    assert validate.validate(df, validate.load_region_catalog()) == []
    assert set(df["year"]) == {1991} and set(df["source_id"]) == {uk.SOURCE_ID}
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"ethnicity", "country_of_birth"} == set(labels)
    assert set(d["level"]) == {"ITL1", "nation"}
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert d.groupby("variable")["category"].nunique().to_dict() == {"country_of_birth": 18, "ethnicity": 10}
    # sub-totals and the separate "Born in Ireland" count are not categories; the UK is kept whole
    cats = set(d["category"])
    assert not cats & {"Black", "Asian", "Chinese/Other", "Born in Ireland", "New Commonwealth",
                       "United Kingdom: England"}
    assert "United Kingdom" in cats


def test_levels_and_gaps(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable in ("ethnicity", "country_of_birth"):
        v = d[d["variable"] == variable]
        assert set(v.loc[v["level"] == "nation", "region_id"]) == {"E92000001", "W92000004", "S92000003"}
        assert set(v.loc[v["level"] == "ITL1", "region_id"]) == {f"TL{c}" for c in "CDEFGHIJKLM"}
    nod = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nod["region_id"]) == {"TLN", "N92000002"}      # Northern Ireland is not in the source


def test_published_figures(result):
    df, _ = result
    # England, Wales and Scotland as published by Nomis ("countries" geography); never sums of regions
    assert _get(df, "E92000001", "ethnicity", "White") == 44144339
    assert _get(df, "E92000001", "ethnicity", "Indian") == 823821
    assert _get(df, "W92000004", "ethnicity", "White") == 2793522
    assert _get(df, "S92000003", "ethnicity", "Pakistani") == 21192
    assert _get(df, "E92000001", "country_of_birth", "United Kingdom") == 41686497
    assert _get(df, "E92000001", "country_of_birth", "Irish Republic") == 732926
    assert _get(df, "TLL", "country_of_birth", "United Kingdom") == _get(df, "W92000004", "country_of_birth",
                                                                         "United Kingdom") == 2706898
    assert _get(df, "TLI", "ethnicity", "Black Caribbean") == 290968      # London
    eng = df[(df["region_id"] == "E92000001") & (df["variable"] == "ethnicity")]
    assert eng["value"].sum() == 47055204
