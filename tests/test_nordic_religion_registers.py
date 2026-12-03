"""Tests for the Danish and Norwegian church / religious community register transforms."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_dst_church_membership as dk  # noqa: E402
import transform_ssb_religious_communities as no  # noqa: E402

DK_RAW = [dk.RAW / "dst_church" / "KM6.csv", dk.RAW / "dst_church_quarterly" / "KM1.csv"]
NO_RAW = [no.RAW / "ssb_church_members" / "12026.no.json", no.RAW / "ssb_church_members" / "12026.en.json",
          no.RAW / "ssb_religious_communities" / "06326.no.json",
          no.RAW / "ssb_religious_communities" / "06326.en.json"]


def _partitions_ok(df: pd.DataFrame) -> None:
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = d.groupby(["level", "region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert not df.duplicated(["region_id", "layer", "variable", "year", "category"]).any()


@pytest.mark.skipif(not all(p.is_file() for p in DK_RAW), reason="raw DST church files missing")
class TestDenmark:
    @pytest.fixture(scope="class")
    def result(self):
        return dk.transform()

    def test_levels(self, result):
        df, labels = result
        _partitions_ok(df)
        d = df[df["category"] != schema.NO_DATA_CATEGORY]
        assert d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict() == {
            "LAU": 99, "NUTS0": 1, "NUTS2": 5, "NUTS3": 11}
        assert set(labels["national_church_membership"]) == set(d["category"])
        assert set(d.loc[d["level"] == "NUTS0", "source_id"]) == {"danmark/dst_church_quarterly"}

    def test_municipalities_add_up_to_regions(self, result):
        df, _ = result
        d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] != "NUTS0")]
        tot = d.groupby("level")["value"].sum()
        assert (tot - tot["LAU"]).abs().max() < 0.5

    def test_country_total_matches_folk1b(self, result):
        """KM1's members + non-members = the published FOLK1B population of the same quarter."""
        folk = dk.RAW / "dst_folk1b" / "FOLK1B.csv"
        if not folk.is_file():
            pytest.skip("FOLK1B missing")
        f = pd.read_csv(folk, sep=";", encoding="utf-8-sig", dtype=str)
        km1 = pd.read_csv(dk.RAW / "dst_church_quarterly" / "KM1.csv", sep=";", encoding="utf-8-sig", dtype=str)
        if km1["TID"].iloc[0].split()[0] != f["TID"].iloc[0].split()[0]:
            pytest.skip("FOLK1B and KM1 quarters differ")
        published = pd.to_numeric(f.loc[f["OMRÅDE"].str.startswith("000 ") & f["STATSB"].str.endswith(" Total"),
                                        "INDHOLD"]).sum()
        df, _ = result
        assert df.loc[df["region_id"] == "DK", "value"].sum() == published


@pytest.mark.skipif(not all(p.is_file() for p in NO_RAW), reason="raw SSB religion files missing")
class TestNorway:
    @pytest.fixture(scope="class")
    def result(self):
        # the whole-country partition is built but not shown (WITH_COMMUNITIES, Q106.2); test it anyway
        old, no.WITH_COMMUNITIES = no.WITH_COMMUNITIES, True
        try:
            return no.transform()
        finally:
            no.WITH_COMMUNITIES = old

    def test_levels(self, result):
        df, labels = result
        _partitions_ok(df)
        d = df[df["category"] != schema.NO_DATA_CATEGORY]
        lv = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()
        assert lv == {("national_church_membership", "LAU"): 357, ("national_church_membership", "NUTS0"): 1,
                      ("national_church_membership", "NUTS2"): 6, ("national_church_membership", "NUTS3"): 15,
                      ("religion", "NUTS0"): 1}
        for v in labels:
            assert set(labels[v]) == set(d.loc[d["variable"] == v, "category"])

    def test_population_matches_07459(self, result):
        """The partitions add up to SSB's published population on 1 January (table 07459)."""
        pop = schema.RAW_DIR / "norge" / "ssb_population" / "07459.json"
        if not pop.is_file():
            pytest.skip("07459 missing")
        j = json.loads(pop.read_text(encoding="utf-8"))
        cats = [list(j["dimension"][d]["category"]["index"]) for d in j["id"]]
        cells = dict(zip(itertools.product(*cats), j["value"]))
        df, _ = result
        rel = df[(df["region_id"] == "NO") & (df["variable"] == "religion")]
        year = str(rel["year"].iloc[0])
        published = next(v for k, v in cells.items() if k[0] == "0" and k[-1] == year)
        assert rel["value"].sum() == published
        mem = df[(df["region_id"] == "NO") & (df["variable"] == "national_church_membership")]
        assert mem["value"].sum() == published

    def test_other_communities_match_06326_total(self, result):
        j = json.loads((no.RAW / "ssb_religious_communities" / "06326.en.json").read_text(encoding="utf-8"))
        idx = j["dimension"]["ReligionLivs"]["category"]["index"]
        total = j["value"][idx[no.ALL] if isinstance(idx, dict) else idx.index(no.ALL)]
        df, labels = result
        rel = df[(df["region_id"] == "NO") & (df["variable"] == "religion")].set_index("category")["value"]
        member = next(k for k, v in labels["national_church_membership"].items() if k != no.NOT_MEMBER)
        assert rel.drop([member, no.NO_COMMUNITY]).sum() == total
