"""Tests for the UK boundaries (ONS) and the England and Wales Census 2021 transform (Nomis)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_uk as tb  # noqa: E402
import transform_nomis_ew as ew  # noqa: E402

needs_raw = pytest.mark.skipif(not (ew.RAW / "TS021_TYPE424.csv").exists()
                               or not (schema.BOUNDARIES_DIR / "UKLAD2023.regions.csv").exists(),
                               reason="Nomis files or UK boundaries missing")


def test_leaves_keep_only_most_detailed_categories():
    cats = ["Total: All usual residents", "White", "White: Irish", "White: Other White", "Other", "Mixed",
            "Mixed: A", "Mixed: A: x"]
    total, leaves = ew.leaves(cats)
    assert total == "Total: All usual residents"
    assert leaves == ["White: Irish", "White: Other White", "Other", "Mixed: A: x"]


def test_leaves_requires_total_first():
    with pytest.raises(ValueError):
        ew.leaves(["White", "Total: All usual residents"])


def test_lad_to_itl1_rejects_two_regions():
    lookup = {"features": [{"LAD23CD": "S12000001", "ITL121CD": "TLM"},
                           {"LAD23CD": "S12000001", "ITL121CD": "TLM"},
                           {"LAD23CD": "E06000001", "ITL121CD": "TLC"}]}
    assert tb.lad_to_itl1(lookup) == {"S12000001": "TLM", "E06000001": "TLC"}
    lookup["features"].append({"LAD23CD": "E06000001", "ITL121CD": "TLD"})
    with pytest.raises(ValueError):
        tb.lad_to_itl1(lookup)


def test_region_itl1_mapping_covers_england_regions_and_wales():
    assert ew.REGION_ITL1["E12000001"] == "TLC" and ew.REGION_ITL1["E12000009"] == "TLK"
    assert ew.REGION_ITL1["W92000004"] == "TLL" and len(ew.REGION_ITL1) == 10


@needs_raw
def test_transform_partitions_and_gaps():
    df = ew.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = data.groupby(schema.KEY_COLS)["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    lads = data[data["level"] == "local_authority"]
    assert lads.groupby("variable")["region_id"].nunique().eq(318).all()
    assert set(data[data["level"] == "ITL1"]["region_id"]) == set("TL" + c for c in "CDEFGHIJKL")
    gaps = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(gaps["region_id"].str[0]) == {"S", "N", "T"}
    assert set(gaps[gaps["level"] == "ITL1"]["region_id"]) == {"TLM", "TLN"}
    lon = data[(data["region_id"] == "TLI") & (data["variable"] == "religion")]
    assert "Not answered" in set(lon["category"]) and len(lon) == 9
    assert not data["category"].str.startswith("Total:").any()
    assert set(data["variable"]) == {"ethnicity", "religion", "main_language", "country_of_birth",
                                     "passports_held"}


import transform_nisra_ni as ni  # noqa: E402

needs_ni = pytest.mark.skipif(not (ni.RAW / "census-2021-ms-b01.xlsx").exists()
                              or not (schema.BOUNDARIES_DIR / "UKLAD2023.regions.csv").exists(),
                              reason="NISRA workbooks or UK boundaries missing")


def test_nisra_clean_label_drops_notes_and_line_breaks():
    assert ni.clean_label("Europe: \nUnited Kingdom:\n Northern Ireland") == "Europe: United Kingdom: Northern Ireland"
    assert ni.clean_label("Catholic \n[note 2]") == "Catholic"
    assert ni.clean_label("Europe: \nOther EU countries\n[notes 1, 2]") == "Europe: Other EU countries"
    assert ni.clean_label("Tagalog/\nFilipino") == "Tagalog/Filipino"


@needs_ni
def test_nisra_transform_lgd_and_ni():
    df = ni.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = data.groupby(schema.KEY_COLS)["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    lads = data[data["level"] == "local_authority"]
    assert set(lads["region_id"].str[:3]) == {"N09"}
    assert lads.groupby("variable")["region_id"].nunique().eq(11).all()
    assert set(data[data["level"] == "ITL1"]["region_id"]) == {"TLN"}
    assert not data["category"].str.contains(r"\[note|\n", regex=True).any()
