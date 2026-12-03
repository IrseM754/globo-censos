"""Older Canadian censuses by census division for the timeline (QUESTIONS.md Q84, Q125): 2016, 2011 (Census + NHS),
2006, 2001, 1996 (pipeline/transform_statcan_census_timeline.py). Check figures read from the downloaded StatCan files."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statcan_census_timeline as ca  # noqa: E402
import validate  # noqa: E402


@pytest.fixture(scope="module")
def result():
    if not ca.have_raw():
        pytest.skip("run download_statcan_census_timeline.py")
    return ca.transform()


def _get(df, rid, year, variable, category):
    r = df[(df["region_id"] == rid) & (df["year"] == year) & (df["variable"] == variable) & (df["category"] == category)]
    assert len(r) == 1
    return float(r["value"].iloc[0]), float(r["share"].iloc[0])


def test_valid(result):
    df, _ = result
    errs = validate.validate(df, validate.load_region_catalog())
    assert errs == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert sorted(d["year"].unique()) == [1996, 2001, 2006, 2011, 2016]
    # the 1996 census did not ask religion
    assert "religion" not in set(d.loc[d["year"] == 1996, "variable"])
    assert set(d.loc[d["year"] == 1996, "variable"]) == set(d.loc[d["year"] == 2001, "variable"]) - {"religion"}
    assert (d["source_id"] == "canada/census_timeline").all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    # religion only in the 2011 NHS and the 2001 census
    assert sorted(d.loc[d["variable"] == "religion", "year"].unique()) == [2001, 2011]


def test_geography(result):
    df, _ = result
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] == "census_division")]
    n = d[d["variable"] == "mother_tongue"].groupby("year")["region_id"].nunique()
    assert n.to_dict() == {1996: 190, 2001: 212, 2006: 239, 2011: 254, 2016: 276}
    changed = ca.transform.changed
    assert "6101" in changed["2006"] and "5924" in changed["2001"]      # created after 2006 / 2001
    assert "1102" in changed["2016"]                                    # Queens, PEI: 2016 population moved by 2021
    assert "3520" not in changed["2001"]                                # Toronto unchanged since 2001


def test_figures(result):
    df, labels = result
    assert _get(df, "3520", 2016, "visible_minority", "South Asian")[0] == 338965
    assert _get(df, "3520", 2011, "religion", "Catholic")[0] == 725560
    assert _get(df, "2466", 2006, "mother_tongue", "French")[0] == 889960
    v, s = _get(df, "3520", 2001, "religion", ca.RELIGION_REST_2001)
    assert v == 42200 and abs(s - 0.0172) < 0.0005
    assert _get(df, "2466", 2001, "ethnic_origin", "Canadian - Total responses")[0] == 745565
    assert labels["ethnic_origin"]["Canadian - Total responses"] == "Canadian"
    assert _get(df, "1217", 2011, "immigrant_place_of_birth", ca.NHS_REST)[0] == 225
    # 1996 Census (profile 95F0181XDB96001), Canada as published
    assert _get(df, "01", 1996, "mother_tongue", "French")[0] == 6636655
    assert _get(df, "01", 1996, "ethnic_origin", "Canadian - Total responses")[0] == 8806275
    assert _get(df, "01", 1996, "visible_minority", "Chinese")[0] == 860150
    assert _get(df, "01", 1996, "citizenship", "Canadian citizenship")[0] == 26984840
    assert _get(df, "01", 1996, "immigrant_status_place_of_birth", "Non-immigrant population")[0] == 23390340


def test_province_and_country_levels(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for level, n in (("province", 13), ("country", 1)):
        part = d[d["level"] == level]
        # every year and variable of the census divisions, for every province/territory and for Canada (1996: the
        # Northwest Territories still included Nunavut -> 61 and 62 have no 1996 figures)
        counts = part.groupby(["year", "variable"])["region_id"].nunique()
        assert (counts[counts.index.get_level_values("year") > 1996] == n).all()
        assert (counts[counts.index.get_level_values("year") == 1996] == (11 if level == "province" else 1)).all()
        cd = d[d["level"] == "census_division"]
        assert set(zip(part["year"], part["variable"])) == set(zip(cd["year"], cd["variable"]))
    for key in ("2016", "2011c", "2006", "2001"):
        assert not {r for r in ca.transform.changed[key] if len(r) == 2}   # provinces and Canada unchanged
    assert {r for r in ca.transform.changed["1996"] if len(r) == 2} == {"61", "62"}   # Nunavut created in 1999
    # Figures as published for the geography, e.g. Quebec's and Canada's French mother tongue in 2006
    mt = d[(d["variable"] == "mother_tongue") & (d["year"] == 2006)]
    assert mt[mt["region_id"] == "24"].set_index("category")["share"].idxmax() == "French"
    assert mt[mt["region_id"] == "01"].set_index("category")["share"].idxmax() == "English"
