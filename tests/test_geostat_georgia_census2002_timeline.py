"""Georgia 2002 census (Geostat, volume I tables #22 and #29) for the timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_georgia_municipalities as tbm  # noqa: E402
import transform_boundaries_georgia_regions as tbr  # noqa: E402
import transform_geostat_georgia_census2002_timeline as t  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / f"{t.NAME}.csv"


def test_decode():
    # AcadNusx -> Unicode Georgian, same spelling as the 2014 census labels where the word is the same
    assert t.decode("qarTveli") == "ქართველი" and t.decode("azerbaijaneli") == "აზერბაიჯანელი"
    assert t.decode("marTlmadidebeli") == "მართლმადიდებელი" and t.decode("iezidi") == "იეზიდი"
    assert len(t.ACADNUSX) == 33 and len(set(t.ACADNUSX.values())) == 33


def test_rows():
    lines = ["  header words 1 2", "saqarTvelo - sul      4371535     3661173  3527    38028    248929     67671  "
             "284761       15166    7039     7110      18329", "qedis raioni      20024       19958    15  2  8  26  7"
             "    -              3         -          -"]
    found = t.rows(lines, 11, t.COUNTRY)
    assert found[0] == (t.COUNTRY, [4371535, 3661173, 3527, 38028, 248929, 67671, 284761, 15166, 7039, 7110, 18329])
    assert found[1][0] == "qedis raioni" and found[1][1][7] == 0


def test_units():
    regions = {code for _, level, code in t.ETH_ROWS if level == t.REG}
    assert regions == set(tbr.CENSUS_NAMES) | {"GE12"}
    munis = {code for _, level, code in t.ETH_ROWS if level == t.MUN and code}
    catalog = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{tbm.BOUNDARY_VERSION}.regions.csv", dtype=str)["region_id"])
    assert munis == catalog and t.NO_DATA_MUNIS <= munis
    assert {code for _, code in t.REL_ROWS if code} == set(tbr.CENSUS_NAMES) | {"GE12"}
    assert tbr.NOT_ENUMERATED <= t.NO_DATA_REGIONS


@pytest.mark.skipif(not t.have_raw(), reason="run pipeline/download_geostat_georgia_census2002_timeline.py")
def test_transform():
    df, sidecar = t.transform()
    df = df[df["level"] != tbr.COUNTRY_LEVEL]            # the country rows: test_country_rows
    assert (df["year"] == 2002).all() and (df["source_id"] == t.SOURCE_ID).all()
    assert set(zip(df["layer"], df["variable"])) == {("culture", "ethnicity"), ("religion", "religion")}
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    reg = df[df["level"] == t.REG]
    assert set(reg["region_id"]) == set(tbr.CENSUS_NAMES) | tbr.NOT_ENUMERATED
    assert set(nd.loc[nd["level"] == t.REG, "region_id"]) == t.NO_DATA_REGIONS
    assert set(nd.loc[nd["level"] == t.MUN, "region_id"]) == t.NO_DATA_MUNIS
    assert set(df.loc[df["variable"] == "religion", "level"]) == {t.REG}  # table #29: regions only
    # shares add up to 1 and both modes give the same population for each region with data
    assert (data.groupby(["region_id", "variable"])["share"].sum() - 1).abs().max() < 1e-9
    totals = data[data["level"] == t.REG].groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (totals["ethnicity"] == totals["religion"]).all()
    # the municipalities with data add up to their region where every municipality has data
    mun = data[(data["level"] == t.MUN)].assign(region=lambda d: d["region_id"].str[:4])
    m = mun.groupby(["region", "category"])["value"].sum()
    for code in ("GE23", "GE26", "GE29", "GE35", "GE38", "GE41"):
        r = data[(data["region_id"] == code) & (data["variable"] == "ethnicity")].set_index("category")["value"]
        assert m.loc[code].sort_index().equals(r.sort_index())
    assert set(sidecar) == {"ethnicity", "religion", "citizenship_country", "country_of_birth"}
    assert set(data["category"]) <= set(sidecar["ethnicity"]) | set(sidecar["religion"])


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_geostat_georgia_census2002_timeline.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    data = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] == t.REG)]
    # Adjara, Guria, Imereti, Kakheti, Racha-Lechkhumi, Samegrelo-Zemo Svaneti and Samtskhe-Javakheti (table #22)
    assert data.loc[data["variable"] == "religion", "value"].sum() == 2350888
    assert (df["year"] == 2002).all()


@pytest.mark.skipif(not t.have_raw(), reason="run pipeline/download_geostat_georgia_census2002_timeline.py")
def test_country_rows():
    """The printed row of Georgia (all the territory enumerated in 2002) goes to "GE" at the country level."""
    df, _ = t.transform()
    c = df[df["level"] == t.tbr.COUNTRY_LEVEL]
    assert set(c["boundary_version"]) == {t.tbr.COUNTRY_VERSION} and set(c["region_id"]) == {"GE", "GE12", "GE48"}
    ge = c[c["region_id"] == "GE"]
    assert ge.groupby("variable")["value"].sum().to_dict() == {
        "citizenship_country": 4371535, "country_of_birth": 4371535, "ethnicity": 4371535, "religion": 4371535}
    cit = ge[ge["variable"] == "citizenship_country"].set_index("category")["value"]     # table #27, column "sul"
    assert cit[t.decode(t.CIT_HOME)] == 4358513 and cit[t.decode("ruseTis federacia")] == 5316
    assert cit[t.decode(t.CIT_STATELESS)] == 4961 and len(cit) == 20
    born = ge[ge["variable"] == "country_of_birth"].set_index("category")["value"]       # table #27, first row
    assert born[t.decode(t.BIRTH_HOME)] == 4294493 and born[t.decode("ruseTSi")] == 38672 and len(born) == 8
    assert abs(ge.groupby("variable")["share"].sum() - 1).max() < 1e-9
    eth = ge[ge["variable"] == "ethnicity"].set_index("category")["value"]
    assert eth[t.decode("qarTveli")] == 3661173 and eth[t.OTHER_RESIDUAL] == 19802
    assert (c.loc[c["region_id"] != "GE", "category"] == schema.NO_DATA_CATEGORY).all()

