"""Moldova 2004 census (BNS, timeline): nationality and religion by raion."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_bns_moldova_census2004_timeline as md04  # noqa: E402


@pytest.mark.skipif(not md04.have_raw(), reason="run download_bns_moldova_census2004_timeline.py")
def test_moldova_census2004():
    df, labels = md04.transform()
    country = df[df["level"] == "NUTS0"]                                  # the published national rows
    assert set(country["boundary_version"]) == {"MDADM2024"} and set(country["region_id"]) == {"MD", "MD-BD", "MD-SN"}
    md = country[country["region_id"] == "MD"]
    assert md.groupby("variable")["value"].sum().eq(3383332).all()
    assert md.set_index(["variable", "category"]).loc[("ethnicity", "Moldoveni"), "value"] == 2564850
    assert set(md["variable"]) == {"ethnicity", "religion", "mother_tongue", "language_usually_spoken", "citizenship",
                                   "country_of_birth"}                    # the last four: country only
    v = md.set_index(["variable", "category"])["value"]
    assert v[("mother_tongue", "Moldovenească")] == 2029847 and v[("language_usually_spoken", "Rusă")] == 540990
    assert v[("citizenship", "Cetăţeni ai altor state: ai altor ţări")] == 932
    assert v[("country_of_birth", "Ţările CSI şi Baltice")] == 174654
    df = df[df["level"] != "NUTS0"]
    nd = df["category"] == schema.NO_DATA_CATEGORY
    d = df[~nd]
    assert set(d["year"]) == {2004} and (df["source_id"] == "moldova/bns_census2004_timeline").all()
    assert set(d["variable"]) == {"ethnicity", "religion"}
    assert d.groupby("variable")["region_id"].nunique().eq(35).all()      # Bender and the Left Bank not enumerated
    assert set(df.loc[nd, "region_id"]) == {"MD-BD", "MD-SN"}
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    tot = d.groupby("variable")["value"].sum()
    assert tot.eq(3383332).all()                                          # BNS published census population
    eth = d[d["variable"] == "ethnicity"].groupby("category")["value"].sum()
    assert eth["Moldoveni"] == 2564850 and eth["Țigani"] == 12271 and eth["Ruși"] == 201219
    rel = d[d["variable"] == "religion"].groupby("category")["value"].sum()
    assert rel["Ortodoxă"] == 3158015 and rel["Nedeclarată"] == 75727
    cu = d[(d["region_id"] == "MD-CL") & (d["variable"] == "religion")]   # "Raionul ălăraşi" typo in table 10
    assert cu["value"].sum() == 75075
    assert labels["ethnicity"]["Moldoveni"] == "Moldovans" and labels["religion"]["Ortodoxă"] == "Orthodox"
