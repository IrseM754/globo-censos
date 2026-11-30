"""Tests for the Denmark DST transform (citizenship by quarter, country of birth at 1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_dst_denmark as dst  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((dst.RAW / f"dst_{t.lower()}" / f"{t}.csv").is_file() for t in ("FOLK1B", "BEF5")),
    reason="raw DST files missing")


@pytest.fixture(scope="module")
def result():
    return dst.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    lv = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()
    assert lv == {("citizenship_country", "LAU"): 99, ("citizenship_country", "NUTS0"): 1,
                  ("citizenship_country", "NUTS2"): 5, ("citizenship_country", "NUTS3"): 11,
                  ("country_of_birth", "NUTS0"): 1, ("country_of_origin", "LAU"): 99,
                  ("country_of_origin", "NUTS0"): 1, ("country_of_origin", "NUTS2"): 5,
                  ("country_of_origin", "NUTS3"): 11}
    sums = d.groupby(["level", "region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    c = d[d["variable"] == "citizenship_country"]
    tot = c.groupby(["level"])["value"].sum()
    assert (tot - tot["NUTS0"]).abs().max() < 0.5
    for v in labels:
        assert set(labels[v]) == set(d.loc[d["variable"] == v, "category"])


def test_danes_are_the_majority(result):
    df, _ = result
    for v in ("citizenship_country", "country_of_birth"):
        s = df[(df["region_id"] == "DK") & (df["variable"] == v)].set_index("category")["share"]
        assert s.idxmax() == "Denmark"
