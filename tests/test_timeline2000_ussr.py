"""First step of the timeline (QUESTIONS.md Q125), countries of the former USSR: Latvia 2000 (CSP), Lithuania 1989
(ethnicity, Statistics Lithuania), Moldova 1989 and Georgia 1989 (ethnicity, BNS and Geostat yearbooks; parsed and
checked, written only on request: the figures cover the whole republics of 1989).
Estonia 2000 and Belarus 1999 were already in estonia/stat_census_timeline and belarus/belstat_census2009_timeline
(tests/test_timeline_sources.py). The expected figures are the published ones, read from the downloaded files."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_bns_moldova_census1989_timeline as md  # noqa: E402
import transform_csp_latvia_y2000_timeline as lv  # noqa: E402
import transform_geostat_georgia_census1989_timeline as ge  # noqa: E402
import transform_lsd_lithuania_ethnicity1989_timeline as lt  # noqa: E402
import validate  # noqa: E402


def _data(df, labels, source_id, year):
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (df["source_id"] == source_id).all() and source_id.endswith("_timeline")
    assert set(d["year"]) == {year}
    for variable, cats in d.groupby("variable")["category"]:
        assert set(cats) <= set(labels[variable]), variable          # every category has an English label
    shares = d.groupby(["region_id", "level", "variable"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()                          # every written partition adds up to 1
    return d


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


def _total(d, rid, variable):
    return d.loc[(d["region_id"] == rid) & (d["variable"] == variable), "value"].sum()


def _counts(d):
    return d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()


@pytest.mark.skipif(not lv.have_raw(), reason="run download_csp_latvia_y2000_timeline.py")
def test_latvia_2000():
    df, labels, report = lv.transform("all")
    d = _data(df, labels, "latvija/csp_y2000_timeline", 2000)
    assert _counts(d) == {
        ("citizenship", "NUTS0"): 1, ("citizenship", "NUTS2"): 1, ("citizenship", "NUTS3"): 5,
        ("citizenship", "LAU"): 41,
        ("country_of_birth", "NUTS0"): 1, ("country_of_birth", "NUTS2"): 1,
        ("ethnicity", "NUTS3"): 5, ("ethnicity", "LAU"): 34,
        ("mother_tongue", "NUTS0"): 1, ("mother_tongue", "NUTS2"): 1, ("mother_tongue", "LAU"): 7,
    }
    # whole country: IRV010 / IRV050 (census of 31.03.2000 as published in the yearly tables), TSK00-106
    assert _total(d, "LV", "citizenship") == _total(d, "LV", "country_of_birth") == 2381715
    assert _value(d, "LV", "citizenship", "Latvijas pilsoņi") == 1771967
    assert _value(d, "LV", "citizenship", "Latvijas nepilsoņi") == 582175
    assert _value(d, "LV", "citizenship", "Krievijas pilsoņi") == 19236
    assert _value(d, "LV", "country_of_birth", "Latvija") == 1937919
    assert _total(d, "LV", "mother_tongue") == 2377383
    assert _value(d, "LV", "mother_tongue", "ar dzimto valodu latviešu") == 1383105
    assert labels["mother_tongue"]["ar dzimto valodu krievu"] == "Russian as mother tongue"
    # no subtotal is written next to its items
    cats = set(d.loc[d["variable"].isin(["citizenship", "country_of_birth"]) & (d["level"] == "NUTS0"), "category"])
    assert not cats & {"Ārvalstnieki", "Dzimuši ārvalstīs"} and len(cats) > 80
    # LV and LV00 are the same territory
    a = d[d["region_id"] == "LV"].drop(columns=["region_id", "level"]).reset_index(drop=True)
    b = d[d["region_id"] == "LV00"].drop(columns=["region_id", "level"]).reset_index(drop=True)
    assert a.equals(b)
    # experimental statistics (RIG030 / RIG040): regions and municipalities only, never the country
    assert _total(d, "LV00A", "citizenship") == _total(d, "LV00A", "ethnicity") == 959532
    assert _total(d, "LV_0001000", "citizenship") == 762505
    cities = {f"LV_000{i}000" for i in range(1, 8)}
    eth = d[d["variable"] == "ethnicity"]
    assert not set(eth["region_id"]) & (cities | {"LV", "LV00"})      # the census table of csp_census_timeline
    assert report["RIG040"]["fine"] == 5 and report["RIG040"]["coarse"] == 34
    assert set(d.loc[d["variable"] == "mother_tongue", "region_id"]) == cities | {"LV", "LV00"}
    # default: of the experimental tables only ethnicity (RIG040); citizenship stays at the official national table
    df1, labels1, _ = lv.transform()
    d1 = _data(df1, labels1, "latvija/csp_y2000_timeline", 2000)
    assert set(d1.loc[d1["variable"] == "citizenship", "level"]) == {"NUTS0", "NUTS2"}
    assert d1[d1["variable"] != "citizenship"].reset_index(drop=True).equals(
        d[d["variable"] != "citizenship"].reset_index(drop=True))
    # without the experimental tables only the official national tables and the census table remain
    df2, _, _ = lv.transform("none")
    d2 = df2[df2["category"] != schema.NO_DATA_CATEGORY]
    assert set(d2["variable"]) == {"citizenship", "country_of_birth", "mother_tongue"}
    assert set(d2["level"]) == {"NUTS0", "NUTS2", "LAU"}


@pytest.mark.skipif(not lt.have_raw(), reason="run download_lsd_lithuania_ethnicity1989_timeline.py")
def test_lithuania_ethnicity_1989():
    df, labels = lt.transform()
    d = _data(df, labels, "lietuva/lsd_ethnicity1989_timeline", 1989)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1}
    assert set(d["region_id"]) == {"LT"}
    assert _value(d, "LT", "ethnicity", "Lietuviai") == 2924251
    assert _value(d, "LT", "ethnicity", "Lenkai") == 257994
    assert d["category"].nunique() == 11
    assert _total(d, "LT", "ethnicity") == 3674802


def test_moldova_readings():
    assert md.readings(["1", "663"]) == [[1, 663], [1663]]
    assert md.readings(["2", "068"]) == [[2068]]                      # no number starts with a zero group
    assert md.readings(["420", "820"]) == [[420, 820], [420820]]
    assert md.first_four("2 884 477 3 568 873 3 949 756 4 335 360      3 383 332    2 804 801") == \
        [(2884477, 3568873, 3949756, 4335360)]


@pytest.mark.skipif(not md.PDF.exists(), reason="run download_bns_moldova_census1989_timeline.py")
def test_moldova_census1989():
    totals, values, printed = md.read_table()
    assert totals == {1959: 2884477, 1970: 3568873, 1979: 3949756, 1989: 4335360}
    assert len(values) == 9
    for year in totals:                                               # the published columns add up
        assert sum(v[year] for v in values.values()) == totals[year]
    assert values["Moldoveni"][1989] == 2794749 and values["Găgăuzi"][1989] == 153458
    assert printed["Moldoveni"] == "Moldovans"
    # nothing is written unless the whole-republic option is asked for (territory decision pending)
    df, labels = md.transform()
    assert df.empty and set(labels["ethnicity"]) == set(values)
    df, labels = md.transform(md.WHOLE_REPUBLIC)
    d = _data(df, labels, "moldova/bns_census1989_timeline", 1989)
    assert set(d["region_id"]) == {"MD", "MD-BD", "MD-SN"} and set(d["level"]) == {"NUTS0"}
    assert _total(d, "MD", "ethnicity") == 4335360


@pytest.mark.skipif(not ge.PDF.exists(), reason="run download_geostat_georgia_census1989_timeline.py")
def test_georgia_census1989():
    total, values, labels = ge.read_table()                           # tenths of a thousand persons, as printed
    assert total == 54008 and sum(values.values()) == total and len(values) == 11
    assert values["ქართველი"] == 37874 and labels["ქართველი"] == "Georgian"
    assert labels["იეზიდი"] == "Yezidis"                              # footnote 3: Yezidis and Kurds in 1989
    # nothing is written unless the whole-republic option is asked for (territory and unit decisions pending)
    df, lab = ge.transform()
    assert df.empty and lab == {"ethnicity": labels}
    df, lab = ge.transform(ge.WHOLE_REPUBLIC)
    d = _data(df, lab, "georgia/geostat_census1989_timeline", 1989)
    assert set(d["region_id"]) == {"GE", "GE12", "GE48"} and set(d["level"]) == {"NUTS0"}
    assert _total(d, "GE", "ethnicity") == 5400800
