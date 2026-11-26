"""Tests for the Iceland Hagstofa transform (citizenship and country of birth at 1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_hagstofa_iceland as hag  # noqa: E402

pytestmark = pytest.mark.skipif(not all((hag.RAW / f"{t}.json").is_file() for t in hag.TABLES.values()),
                                reason="raw Hagstofa files missing")


@pytest.fixture(scope="module")
def result():
    return hag.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth"} and d["year"].nunique() == 1
    assert set(d["region_id"]) == {"IS", "IS00", "IS001", "IS002"}
    sums = d.groupby(["level", "region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    tot = d.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert ((tot.loc["IS001"] + tot.loc["IS002"] - tot.loc["IS"]).abs() < 0.5).all()
    for v in labels:
        assert set(labels[v]) == set(d.loc[d["variable"] == v, "category"])


def test_icelanders_are_the_majority(result):
    df, _ = result
    for v in ("citizenship_country", "country_of_birth"):
        s = df[(df["region_id"] == "IS") & (df["variable"] == v)].set_index("category")["share"]
        assert s.idxmax() == "Iceland"
