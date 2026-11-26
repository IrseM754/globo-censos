"""Tests for the Germany Zensus 2022 religion transform (municipalities, Kreise, NUTS 2, country)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_destatis_zensus_religion as zr  # noqa: E402

pytestmark = pytest.mark.skipif(not zr.WORKBOOK.is_file(), reason="raw Zensus workbook missing")


@pytest.fixture(scope="module")
def result():
    return zr.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    lv = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert lv["NUTS0"] == 1 and lv["NUTS2"] == 38 and lv["NUTS3"] == 400 and lv["LAU"] > 10_700
    assert set(d["year"]) == {2022} and set(d["category"]) == set(labels["religion"])
    sums = d.groupby(["level", "region_id"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()


def test_kreise_add_up_to_germany(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    tot = d.groupby("level")["value"].sum()
    assert abs(tot["NUTS3"] / tot["NUTS0"] - 1) < 0.01 and abs(tot["NUTS2"] - tot["NUTS3"]) < 0.5


def test_catholic_south_protestant_north(result):
    df, _ = result
    s = df[df["variable"] == "religion"].set_index(["region_id", "category"])["share"]
    cath, prot = "Römisch-katholische Kirche (öffentlich-rechtlich)", "Evangelische Kirche (öffentlich-rechtlich)"
    assert s["DE21"][cath] > 2 * s["DE21"][prot]                                     # Oberbayern
    assert s["DE_01001000"]["Evangelische Kirche (öffentlich-rechtlich)"] > 0.3        # Flensburg
