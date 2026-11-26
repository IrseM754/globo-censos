"""Tests for the Norway SSB transform (citizenship at 1 January, table 11366)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ssb_norway as ssb  # noqa: E402

pytestmark = pytest.mark.skipif(not (ssb.RAW / "11366.json").is_file(), reason="raw SSB file missing")


@pytest.fixture(scope="module")
def result():
    return ssb.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"citizenship_country"} and d["year"].nunique() == 1
    per = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert per == {"NUTS0": 1, "NUTS2": 6, "NUTS3": 15, "LAU": 357}
    sums = d.groupby(["level", "region_id"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert set(labels["citizenship_country"]) == set(d["category"])


def test_norwegians_are_the_majority(result):
    df, _ = result
    no = df[df["region_id"] == "NO"].set_index("category")["share"]
    assert no.idxmax() == "Norway" and "Stateless" in no.index
