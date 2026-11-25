"""Tests for the Slovenia population-register citizenship transform (SURS SiStat 05E1008S, country level)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_surs_slovenia_register as reg  # noqa: E402

pytestmark = pytest.mark.skipif(not (reg.RAW / f"{reg.TABLE}.sl.json").is_file(),
                                reason="raw 05E1008S extract missing")


@pytest.fixture(scope="module")
def result():
    return reg.transform()


def test_country_only_partition(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"SI"} and set(d["variable"]) == {"citizenship_country"}
    assert abs(d["share"].sum() - 1) < 1e-9
    assert df["year"].nunique() == 1 and int(df["year"].iloc[0]) > 2021
    assert not d.duplicated(["region_id", "variable", "year", "category"]).any()


def test_continents_are_not_categories(result):
    df, labels = result
    cats = set(df.loc[df["region_id"] == "SI", "category"])
    assert "Slovenija" in cats and "EVROPA" not in cats and "AZIJA" not in cats
    assert labels["citizenship_country"]["Slovenija"] == "Slovenia"
