"""Tests for the FSO STATPOP transform (Switzerland: citizenship and place of birth by commune)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_bfs_switzerland as ch  # noqa: E402

needs_raw = pytest.mark.skipif(not (ch.MUTATIONS.exists() and any(ch.RAW.glob("birthplace.part*.json"))),
                               reason="FSO STATPOP files missing")


def test_norm_ignores_case_and_spaces():
    assert ch.norm("Aeugst  am Albis") == ch.norm("aeugst am albis")


@needs_raw
def test_mutated_communes_include_mergers():
    m = ch.mutated_communes()
    assert {"4042", "4021", "2200", "2239"} <= m   # Turgi -> Baden (2024), Grolley -> Grolley-Ponthaux (2025)


@needs_raw
def test_transform_partitions_and_gaps():
    df = ch.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["level"]) == {"LAU"} and d["region_id"].str.startswith("CH_CH").all()
    assert ((d.groupby(["variable", "region_id"])["share"].sum() - 1).abs() < 1e-9).all()
    n = d.groupby("variable")["region_id"].nunique()
    assert n["citizenship_country"] == n["country_of_birth"] > 2000
    gaps = set(df[(df["category"] == schema.NO_DATA_CATEGORY) & (df["variable"] == "country_of_birth")]["region_id"])
    assert {"CH_CH4042", "CH_CH4021", "CH_CH9040"} <= gaps   # merged communes and a lake
    assert set(d[d["variable"] == "country_of_birth"]["category"]) == {"In Switzerland", "Abroad"}
    zh = d[(d["variable"] == "citizenship_country") & (d["region_id"] == "CH_CH0261")].set_index("category")
    assert zh.loc["Switzerland", "value"] > zh.loc["Germany", "value"] > 0   # City of Zurich
