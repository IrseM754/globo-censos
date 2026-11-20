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


# ---------------------------------------------------------------- Structural Survey (languages, religion)
import transform_bfs_switzerland_se as se  # noqa: E402

needs_se = pytest.mark.skipif(not all((se.RAW / f"{s}.{l}.xlsx").exists() for s in ("languages", "religion")
                                      for l in ("d", "f")), reason="FSO Structural Survey files missing")


def test_close_relative_tolerance():
    assert se.close(1_000_000.0, 1_000_000.5) and not se.close(1000.0, 1001.0)


@needs_se
def test_structural_survey_levels_and_shares():
    df = se.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    levels = d.groupby(["variable", "level"])["region_id"].nunique().to_dict()
    for var in ("main_language", "religion"):
        assert {k[1]: v for k, v in levels.items() if k[0] == var} == {"NUTS0": 1, "NUTS2": 7, "NUTS3": 26}
    assert ((d.groupby(["variable", "region_id"])["share"].sum() - 1).abs() < 1e-9).all()
    lang = d[(d["variable"] == "main_language") & (d["region_id"] == "CH070")].set_index("category")["share"]
    assert lang.idxmax().startswith("Italienisch")              # Ticino
    assert "Rätoromanisch" in set(d[(d["variable"] == "main_language") & (d["region_id"] == "CH056")]["category"])
    rel = d[d["variable"] == "religion"]
    ai = rel[rel["region_id"] == "CH054"].set_index("category")["value"]   # Appenzell I. Rh.: 3 suppressed cells
    assert schema.NOT_PUBLISHED_CONFIDENTIAL in ai and "Römisch-katholisch" in ai
    assert schema.NOT_PUBLISHED_CONFIDENTIAL not in set(rel[rel["region_id"] == "CH025"]["category"])  # X = 0 (Jura)
    assert set(df[df["category"] == schema.NO_DATA_CATEGORY]["region_id"]) >= {"DE", "FR10", "AT130"}
