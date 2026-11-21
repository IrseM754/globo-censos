"""Tests for the ŠÚ SR Slovak census 2021 transform (ethnicity, mother tongue, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_susr_slovakia as sk  # noqa: E402

needs_raw = pytest.mark.skipif(
    not all((sk.RAW / f"Z01_{i}_SR_SK0_{u}.json").exists() for i in sk.INDICATORS for u in sk.UNITS),
    reason="ŠÚ SR JSON files missing")


def test_norm_ignores_okres_spellings():
    assert sk.norm("Rohožník (Okres Malacky)") == sk.norm("Rohožník (okres Malacky)")
    assert sk.norm("Vozokany (Okres Galanta)") == sk.norm("Vozokany (okres (Galanta)")
    assert sk.norm("Radošovce (Okres Skalica)") == sk.norm("Radošovce (Skalica)")


@needs_raw
def test_transform_levels_and_partitions():
    df, labels = sk.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "mother_tongue", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 4, "NUTS3": 8,
                                                                       "LAU": 2926}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "SK")].set_index("category")["value"]
    assert eth["slovenská"] == 4567547 and eth["maďarská"] == 422065 and eth.sum() == 5449270
    assert labels["ethnicity"]["maďarská"] == "Hungarian"


@needs_raw
def test_nuts2_aggregated_from_kraje():
    df, _ = sk.transform()
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["variable"] == "religion")]
    val = d.set_index(["region_id", "category"])["value"]
    for n2, kraje in {"SK02": ("SK021", "SK022", "SK023"), "SK03": ("SK031", "SK032"),
                      "SK04": ("SK041", "SK042")}.items():
        summed = pd.concat([val.xs(k, level="region_id") for k in kraje]).groupby(level=0).sum()
        pd.testing.assert_series_equal(val.xs(n2, level="region_id").sort_index(), summed.sort_index(),
                                       check_names=False, check_dtype=False)
    assert d[d["level"] == "NUTS2"].groupby("region_id")["value"].sum().sum() == d[d["region_id"] == "SK"]["value"].sum()


@needs_raw
def test_second_ethnicity_mode():
    df, labels = sk.transform()
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["variable"] == "second_ethnicity")]
    assert set(d["layer"]) == {"culture"}
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 4, "NUTS3": 8, "LAU": 2866}
    assert ((d.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    sk0 = d[d["region_id"] == "SK"].set_index("category")["value"]
    # published total = persons with a second ethnicity recorded, not the population
    assert sk0.sum() == 306175 and sk0["rómska"] == 88985
    assert labels["second_ethnicity"]["rómska"] == "Romani"
    gaps = df[(df["variable"] == "second_ethnicity") & (df["level"] == "LAU")
              & (df["category"] == schema.NO_DATA_CATEGORY)]
    assert gaps["region_id"].str.startswith("SK_").sum() == 2927 - 2866
