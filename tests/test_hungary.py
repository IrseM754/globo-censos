"""Tests for the KSH Hungarian census 2022 transform (nationality, mother tongue, language, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ksh_hungary as hu  # noqa: E402

needs_raw = pytest.mark.skipif(
    not all((hu.RAW / f).exists() for f in ["structure_WBS003.json"] + [f"WBS003_{g}.json" for g in hu.GROUPS]),
    reason="KSH census JSON files missing")

LABELS = {"RE_RC": "rk", "RE_GC": "gk", "RE_CA": "ref", "RE_LU": "ev", "RE_OC": "ort", "RE_CD": "cd",
          "RE_J": "j", "RE_OCD": "ocd", "RE_NOT": "not", "RE_NA": "na"}
LEAF = list(LABELS)


def test_religion_other_catholic_and_confidential_residual():
    x = dict(VALLAS_V1=100, RE_C=50, RE_RC=40, RE_GC=5, RE_CA=20, RE_LU=None, RE_OC=0, RE_CD=0, RE_J=0,
             RE_OCD=0, RE_NOT=10, RE_NA=18)
    v = hu.region_values("VALLAS_V1", x, LEAF, LABELS)
    assert v[hu.OTHER_CATHOLIC] == 5 and v[schema.NOT_PUBLISHED_CONFIDENTIAL] == 2 and sum(v.values()) == 100


def test_religion_partition_must_hold_without_suppression():
    x = dict(VALLAS_V1=100, RE_C=50, RE_RC=50, RE_GC=0, RE_CA=20, RE_LU=0, RE_OC=0, RE_CD=0, RE_J=0,
             RE_OCD=0, RE_NOT=10, RE_NA=19)
    with pytest.raises(ValueError):
        hu.region_values("VALLAS_V1", x, LEAF, LABELS)


def test_multiple_answers_shortfall_is_confidential():
    labels = {"EG_HU": "magyar", "EG_GE": "német", "EG_NA": "na"}
    v = hu.region_values("EG", dict(EG=10, EG_HU=6, EG_GE=None, EG_NA=2), list(labels), labels)
    assert v == {"magyar": 6, "na": 2, schema.NOT_PUBLISHED_CONFIDENTIAL: 2}
    v = hu.region_values("EG", dict(EG=10, EG_HU=9, EG_GE=4, EG_NA=1), list(labels), labels)
    assert v == {"magyar": 9, "német": 4, "na": 1}


@needs_raw
def test_transform_levels_and_values():
    df, labels = hu.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "mother_tongue", "language_at_home", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 8, "NUTS3": 20,
                                                                       "LAU": 3155}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "HU")].set_index("category")["value"]
    assert rel.sum() == 9603634 and rel["Református"] == 943982
    # Budapest LAU = the whole city (NUTS3 HU110), not KSH code 13578
    bud = d[(d["variable"] == "religion") & (d["region_id"] == "HU_13578")]["value"].sum()
    assert bud == d[(d["variable"] == "religion") & (d["region_id"] == "HU110")]["value"].sum() > 1_500_000
    assert labels["ethnicity"]["Német nemzetiségű"] == "German"
