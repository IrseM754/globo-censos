"""Older censuses for the timeline (QUESTIONS.md Q84): Ireland 2002/2006/2011/2016 (CSO), Austria 2001 (Statistik Austria),
Switzerland 2000 (FSO)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_bfs_switzerland_vz2000_timeline as ch  # noqa: E402
import transform_cso_ireland_census_timeline as ie  # noqa: E402
import transform_statistik_austria_vz2001_timeline as at  # noqa: E402


def _data(df, source_id, years):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (df["source_id"] == source_id).all()
    assert sorted(d["year"].unique()) == years
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    return d


@pytest.mark.skipif(not ie.have_raw(), reason="run download_cso_ireland_census_timeline.py")
def test_ireland():
    df, _ = ie.transform()
    d = _data(df, ie.SOURCE_ID, [2002, 2006, 2011, 2016])
    assert set(d["level"]) == {"NUTS0", "NUTS3"}
    assert d.groupby(["variable", "year"])["region_id"].nunique().eq(9).all()     # the State and 8 NUTS 3 regions
    assert "citizenship_country" not in set(d[d["year"] == 2006]["variable"])        # no 2006 county table
    # 2011/2016 ethnicity and religion are in eire/cso_saps2022_timeline, not repeated here
    assert set(d[d["year"] >= 2011]["variable"]) == {"citizenship_country", "country_of_birth"}
    n3 = d[d["level"] == "NUTS3"].groupby(["variable", "year"])["value"].sum()
    state = d[d["region_id"] == "IE"].groupby(["variable", "year"])["value"].sum()
    assert (n3 == state).all()
    # CSO published totals, population usually resident and present in the State (E7002 / E7050 "State" row)
    for var in ("citizenship_country", "country_of_birth"):
        assert state[(var, 2011)] == 4525281 and state[(var, 2016)] == 4689921
    cob = d[(d["region_id"] == "IE") & (d["variable"] == "country_of_birth")].set_index(["year", "category"])["value"]
    assert not any(c.startswith("Ireland - ") for _, c in cob.index)                 # summed into "Ireland"
    assert cob[(2016, "Ireland")] > cob[(2011, "Ireland")] > 3_500_000


@pytest.mark.skipif(not at.have_raw(), reason="run download_statistik_austria_vz2001_timeline.py")
def test_austria():
    df, labels = at.transform()
    d = _data(df, at.SOURCE_ID, [2001])
    rel = d[d["variable"] == "religion"]
    assert rel[rel["level"] == "NUTS2"]["region_id"].nunique() == 9
    assert rel[rel["level"] == "NUTS2"]["value"].sum() == rel[rel["region_id"] == "AT"]["value"].sum()
    assert set(d[d["variable"] != "religion"]["region_id"]) == {"AT"}
    assert labels["citizenship_country"]["Amerika (sonstige)"] == "America (not listed separately)"


@pytest.mark.skipif(not ch.have_raw(), reason="run download_bfs_switzerland_vz2000_timeline.py")
def test_switzerland():
    df, labels = ch.transform()
    d = _data(df, ch.SOURCE_ID, [2000])
    n3 = set(d[d["level"] == "NUTS3"]["region_id"])
    assert len(n3) == 24 and not {"CH021", "CH022"} & n3          # Bern and Fribourg changed (Clavaleyres, 2022)
    assert d[d["level"] == "NUTS2"]["region_id"].nunique() == 7
    lau = d[d["level"] == "LAU"].groupby("variable")["region_id"].nunique()
    assert lau.nunique() == 1 and 1500 < lau.iloc[0] < 2131               # unchanged communes only
    assert "CH_CH0261" in set(d["region_id"])                            # Zürich: territory unchanged since 2000
    assert set(labels) == set(ch.VARIABLES)
