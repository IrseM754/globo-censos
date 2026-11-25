"""Tests for the Bosnia and Herzegovina Census 2013 transform (BHAS Book 2, entity level)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_bhas_bih as bih  # noqa: E402

needs_raw = pytest.mark.skipif(not (bih.RAW / "K2_T2_B.xlsx").exists(), reason="raw BHAS files missing")


def test_clean_joins_two_line_labels():
    assert bih.clean("Bošnjak/\nBošnjakinja") == "Bošnjak/Bošnjakinja"
    assert bih.clean("Slovenac/Slovenka") == "Slovenac/Slovenka"
    assert bih.clean("Ne izjašnjava se") == "Ne izjašnjava se"


def test_num_dash_is_zero():
    assert bih.num("-") == 0 and bih.num(None) == 0 and bih.num(5) == 5


@needs_raw
def test_transform_regions_and_partitions():
    df, labels = bih.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(data["region_id"]) == {"BA", "BA01", "BA02", "BA03"}
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all() and len(sums) == 16
    assert labels["ethnicity"]["Bošnjak/Bošnjakinja"] == "Bosniak"
    assert labels["mother_tongue"]["Bosanski"] == "Bosnian"


@needs_raw
def test_birthplace_cantons_without_federation_subtotal():
    df, labels = bih.transform()
    pob = df[(df["variable"] == "place_of_birth") & (df["category"] != schema.NO_DATA_CATEGORY)]
    cats = set(pob["category"])
    assert "Svega" not in cats and len([c for c in cats if "anton" in c]) == 10
    assert {"Republika Srpska", "Brčko Distrikt BiH", "Druga država", "Nepoznato"} <= cats
    assert labels["place_of_birth"]["Kanton Sarajevo"] == "Sarajevo Canton"
