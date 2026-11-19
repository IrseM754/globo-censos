"""Tests for the CSO Ireland SAPS 2022 transform (ethnicity, religion, place of birth, citizenship)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_cso_ireland as ie  # noqa: E402

needs_raw = pytest.mark.skipif(not all(f.exists() for f in (ie.LEA_FILE, ie.NUTS3_FILE, ie.GLOSSARY)),
                               reason="CSO SAPS files missing")


def test_norm_ignores_case_and_dashes():
    assert ie.norm("LAYTOWN-BETTYSTOWN") == ie.norm("Laytown Bettystown")


@needs_raw
def test_glossary_labels_drop_column_group():
    labels = ie.glossary()
    assert labels["T2_1IEBP"] == "Ireland" and labels["T2_1RWC"] == "Rest of world"
    assert labels["T2_2WIT"] == "White Irish Traveller"


@needs_raw
def test_transform_levels_and_partitions():
    df = ie.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    levels = d.groupby(["variable", "level"])["region_id"].nunique().to_dict()
    for var in ("ethnicity", "religion"):
        assert {k[1]: v for k, v in levels.items() if k[0] == var} == {"LAU": 166, "NUTS3": 8, "NUTS0": 1}
    for var in ("country_of_birth", "citizenship_country"):
        assert {k[1]: v for k, v in levels.items() if k[0] == var} == {"LAU": 166}
    assert ((d.groupby(["variable", "region_id"])["share"].sum() - 1).abs() < 1e-9).all()
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "IE")].set_index("category")["value"]
    assert rel["Catholic"] > rel["No religion"] > 0
