"""Tests for the Statistics Canada Census Profile 2021 transform (census divisions)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statcan_profile2021 as ca  # noqa: E402

needs_raw = pytest.mark.skipif(not ca.ZIP.exists(), reason="Census Profile zip missing")


def test_block_items_leaves_by_indent():
    chars = pd.DataFrame({"cid": [1, 2, 3, 4, 5, 6], "CHARACTERISTIC_NAME": [
        "Total - Religion", "  Buddhist", "  Christian", "    Catholic", "    Anglican", "Total - Next"]})
    assert ca.block_items(chars, 1) == [(2, "Buddhist", True), (3, "Christian", False),
                                        (4, "Catholic", True), (5, "Anglican", True)]


@needs_raw
def test_transform_ethnic_origin():
    df = ca.transform()
    eo = df[df["variable"] == "ethnic_origin"]
    assert eo["region_id"].nunique() == 293
    assert not (eo["category"] == schema.NO_DATA_CATEGORY).any()
    sums = eo.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert eo["category"].nunique() == 250 and "Québécois" in set(eo["category"])
    # Nunavut's Baffin region: Inuit is the largest published origin.
    baffin = eo[eo["region_id"] == "6204"].set_index("category")["share"]
    assert baffin.idxmax() == "Inuit, n.o.s."


@needs_raw
def test_transform_mother_tongue_leaves():
    df = ca.transform()
    mt = df[df["variable"] == "mother_tongue"]
    assert mt["region_id"].nunique() == 293 and (mt["layer"] == "language").all()
    sums = mt.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    cats = set(mt["category"])
    # Leaves only: individual languages and the multiple-response groups, never their parents.
    assert {"Inuktitut", "English and French"} <= cats
    assert not {"Single responses", "Official languages", "Indigenous languages"} & cats
    assert mt[mt["region_id"] == "2466"].set_index("category")["share"].idxmax() == "French"


@needs_raw
def test_transform_religion_denominations():
    df = ca.transform()
    rel = df[df["variable"] == "religion"]
    assert rel["region_id"].nunique() == 293 and (rel["layer"] == "religion").all()
    sums = rel.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    cats = set(rel["category"])
    assert "Christian" not in cats  # parent replaced by its published denominations
    assert {"Catholic", "Christian, n.o.s.", "No religion and secular perspectives"} <= cats
    assert len(cats) == 23


@needs_raw
def test_transform_visible_minority():
    df = ca.transform()
    vm = df[df["variable"] == "visible_minority"]
    assert vm["region_id"].nunique() == 293 and (vm["layer"] == "culture").all()
    sums = vm.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    cats = set(vm["category"])
    assert "Total visible minority population" not in cats  # parent replaced by its groups
    assert {"Not a visible minority", "South Asian", "Multiple visible minorities"} <= cats
    assert len(cats) == 13


@needs_raw
def test_transform_citizenship_status_top_level():
    df = ca.transform()
    ctz = df[df["variable"] == "citizenship"]
    assert ctz["region_id"].nunique() == 293
    assert set(ctz["category"]) == {"Canadian citizens", "Not Canadian citizens"}
    assert ((ctz.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()


@needs_raw
def test_transform_immigrant_place_of_birth_leaves():
    df = ca.transform()
    pob = df[df["variable"] == "immigrant_place_of_birth"]
    assert pob["region_id"].nunique() == 293 and (pob["layer"] == "culture").all()
    cats = set(pob["category"])
    assert {"India", "United Kingdom", "Other places of birth in Asia",
            "Oceania and other places of birth"} <= cats
    assert not {"Americas", "Europe", "Africa", "Asia"} & cats  # continents replaced by leaves
    assert ((pob.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
