"""Tests for the INS Romania census 2021 transform (ethnicity, mother tongue, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ins_romania as ro  # noqa: E402

needs_raw = pytest.mark.skipif(not all((ro.RAW / b).exists() for b in ro.BOOKS), reason="INS workbooks missing")


def test_norm():
    assert ro.norm("  MUNICIPIUL ALBA IULIA") == "ALBAIULIA"
    assert ro.norm("ORAȘ ȚĂNDĂREI") == "TANDAREI"
    assert ro.norm("Bistriţa-Năsăud") == ro.norm("BISTRIȚA-NĂSĂUD") == "BISTRITANASAUD"


def test_rows_for_confidential_residual():
    tgt = ("RO_1", "LAU", "LAU2024")
    rows = ro.rows_for(tgt, "culture", "ethnicity", ["A", "B", "C"], 10, [6, None, 0])
    assert [(r["category"], r["value"]) for r in rows] == [("A", 6), (schema.NOT_PUBLISHED_CONFIDENTIAL, 4)]
    with pytest.raises(ValueError):  # no confidential cell: must add up exactly
        ro.rows_for(tgt, "culture", "ethnicity", ["A", "B"], 10, [6, 3])
    with pytest.raises(ValueError):  # published categories above the total
        ro.rows_for(tgt, "culture", "ethnicity", ["A", "B"], 10, [11, None])


def test_merge_county_rows():
    assert ro.merge((10, [5, None, None]), (10, [5, 3, None]), "x") == (10, [5, 3, None])
    with pytest.raises(ValueError):
        ro.merge((10, [5, None]), (10, [4, None]), "x")


@needs_raw
def test_transform_levels_and_partitions():
    df = ro.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "mother_tongue", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 8, "NUTS3": 42,
                                                                       "LAU": 3181}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    eth = d[d["variable"] == "ethnicity"]
    for county in ("RO123", "RO124"):  # Covasna, Harghita: Hungarian majority
        assert eth[eth["region_id"] == county].set_index("category")["share"].idxmax() == "Maghiari"
    assert eth[eth["region_id"] == "RO"].set_index("category")["share"].idxmax() == "Români"


def test_lost_i_match():
    lau = {("RO311", "TITESTI"): "RO_1", ("RO421", "DOROBANTI"): "RO_2"}
    assert ro.lost_i_match("ȚȚEȘTI", "RO311", lau) == "RO_1"
    assert ro.lost_i_match("DOROBANȚ", "RO421", lau) == "RO_2"
    assert ro.lost_i_match("ABC", "RO421", lau) is None


@needs_raw
def test_place_of_birth():
    df = ro.transform()
    v = df[(df["variable"] == "place_of_birth") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS3": 42, "LAU": 3181}
    assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    buc = v[v["region_id"] == ro.BUCHAREST_LAU].set_index("category")["value"]
    assert buc.equals(v[v["region_id"] == ro.BUCHAREST_NUTS3].set_index("category")["value"])
