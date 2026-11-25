"""Tests for the Estonia population-register ethnicity transform (Statistics Estonia RV0222U)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_stat_estonia_register as reg  # noqa: E402

pytestmark = pytest.mark.skipif(not (reg.RAW / f"{reg.TABLE}.et.json").is_file(),
                                reason="raw RV0222U extract missing")


@pytest.fixture(scope="module")
def result():
    return reg.transform()


def test_country_and_counties_partition_to_one(result):
    df, _, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 1, "county": 15}
    assert set(d.loc[d["level"] != "county", "region_id"]) == {"EE", "EE00"}
    sums = d.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()


def test_register_year_is_newer_than_census(result):
    df, _, _ = result
    assert df["year"].nunique() == 1 and int(df["year"].iloc[0]) > 2021


def test_other_group_split_into_listed_and_residual(result):
    df, labels, max_residual = result
    d = df[(df["region_id"] == "EE") & (df["category"] != schema.NO_DATA_CATEGORY)]
    cats = set(d["category"])
    assert reg.OTHER not in cats and reg.TOTAL not in cats
    assert reg.OTHER_RESIDUAL in cats and "ukrainlased" in cats and "Eestlased" in cats
    assert labels["ethnicity"]["Eestlased"] == "Estonians"
    assert max_residual > 0


def test_census_no_longer_writes_country_or_county_ethnicity():
    import transform_stat_estonia as census
    assert census.TABLES["RL21429"][4] == frozenset({"NUTS3", "LAU"})
