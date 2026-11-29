"""Tests for the Netherlands CBS StatLine transform (nationality and country of birth at 1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_cbs_netherlands as cbs  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((cbs.RAW / f"{t}.data.json").is_file() for t in ("85644NED", "85458NED")), reason="raw CBS files missing")


@pytest.fixture(scope="module")
def result():
    return cbs.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth", "country_of_origin"}   # Q64 = A
    assert d["year"].nunique() == 1
    per_level = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert per_level == {"NUTS0": 1, "NUTS2": 12, "NUTS3": 40, "LAU": 342}
    sums = d.groupby(["level", "region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # herkomstland of the whole population: same total as the country of birth in every region
    pops = d[d["variable"] != "citizenship_country"].groupby(["region_id", "variable"])["value"].sum().unstack()
    assert ((pops["country_of_origin"] - pops["country_of_birth"]).abs() < 0.5).all()
    assert labels["country_of_origin"]["Nederland"] == "The Netherlands"
    assert set(labels["country_of_birth"]) >= set(d.loc[d["variable"] == "country_of_birth", "category"])


def test_levels_add_up(result):
    df, _ = result
    d = df[(df["category"] != schema.NO_DATA_CATEGORY)]
    tot = d.groupby(["level", "variable"])["value"].sum().unstack()
    for lv in ("NUTS2", "NUTS3", "LAU"):
        assert ((tot.loc[lv] - tot.loc["NUTS0"]).abs() < 0.5).all()


def test_residuals_and_natives(result):
    df, labels = result
    nl = df[df["region_id"] == "NL"]
    cob = set(nl.loc[nl["variable"] == "country_of_birth", "category"])
    assert "Nederland" in cob and "Nederlandse Cariben, overig (niet apart vermeld)" in cob
    assert "Nederlands" in set(nl.loc[nl["variable"] == "citizenship_country", "category"])
    # Aruba and Curaçao are their own leaves, not part of the Americas rest
    assert {"Aruba", "Curaçao"} <= cob
    assert labels["country_of_birth"]["Nederland"] == "The Netherlands"
