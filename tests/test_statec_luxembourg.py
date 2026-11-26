"""Tests for the Luxembourg STATEC transform (population by nationality in detail on 1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statec_luxembourg as lu  # noqa: E402

pytestmark = pytest.mark.skipif(not (lu.DATA.is_file() and lu.CODELIST.is_file()), reason="raw STATEC files missing")


@pytest.fixture(scope="module")
def result():
    return lu.transform()


def test_partition_and_levels(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"LU", "LU00", "LU000"} and d["year"].nunique() == 1
    assert set(d["variable"]) == {"citizenship_country"}
    sums = d.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert d.groupby("region_id")["value"].sum().nunique() == 1
    assert set(labels["citizenship_country"]) == set(d["category"])


def test_categories(result):
    df, labels = result
    d = df[(df["region_id"] == "LU") & (df["category"] != schema.NO_DATA_CATEGORY)].set_index("category")["share"]
    assert d.idxmax() == "Luxembourg" and d.max() > 0.4
    # leaves only: no totals, continents or groups
    assert not {"POPULATION TOTALE", "Total étrangers", "EUROPE", "Autres pays de l'UE", "Amérique du Nord"} & set(d.index)
    assert {"Portugal", "France", "Allemagne", "Royaume-Uni", "États-Unis"} <= set(d.index)
    en = labels["citizenship_country"]
    assert en["États-Unis"] == "United States of America" and en["Allemagne"] == "Germany"
