"""Tests for the Spain INE ECP transform (nationality and country of birth at 1 January, NUTS 0, 2 and 3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ine_spain_ecp as ecp  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((ecp.RAW / f"{t}.json").is_file() for ts in ecp.TABLES.values() for t in ts), reason="raw INE ECP files missing")


@pytest.fixture(scope="module")
def result():
    return ecp.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth"}
    assert d["year"].nunique() == 1
    assert set(d.loc[d["level"] == "NUTS0", "region_id"]) == {"ES"}
    assert len(set(d.loc[d["level"] == "NUTS2", "region_id"])) == 19
    # 52 provinces minus the three island provinces (Balearic, Las Palmas, Santa Cruz de Tenerife)
    assert len(set(d.loc[d["level"] == "NUTS3", "region_id"])) == 49
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert labels  # English labels for every category shown


def test_natives_present(result):
    df, _ = result
    es = df[df["region_id"] == "ES"]
    assert "Española" in set(es.loc[es["variable"] == "citizenship_country", "category"])
    assert "España" in set(es.loc[es["variable"] == "country_of_birth", "category"])
