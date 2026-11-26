"""Tests for the Estonia population-register transform (Statistics Estonia RV0222U, RV066, RV068, RV069U)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_stat_estonia_register as reg  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((reg.RAW / f"{t}.et.json").is_file() for t in [reg.TABLE, *reg.TABLES]),
    reason="raw register extracts missing")


@pytest.fixture(scope="module")
def result():
    return reg.transform()


def data_rows(df, variable):
    return df[(df["variable"] == variable) & (df["category"] != schema.NO_DATA_CATEGORY)]


def test_levels_per_variable(result):
    df, _, _, _ = result
    regions = {v: data_rows(df, v).groupby("level")["region_id"].nunique().to_dict()
               for v in ("ethnicity", "citizenship_country", "citizenship", "country_of_birth")}
    assert regions["ethnicity"] == {"NUTS0": 1, "NUTS2": 1, "county": 15}
    assert regions["citizenship_country"] == {"NUTS0": 1, "NUTS2": 1}
    # 79 municipalities published, one of them (Toila) with every cell empty -> 'no data'
    assert regions["citizenship"] == {"NUTS0": 1, "NUTS2": 1, "NUTS3": 5, "county": 15, "LAU": 78}
    assert regions["country_of_birth"] == {"NUTS0": 1, "NUTS2": 1, "county": 15}


def test_partitions_sum_to_one_and_year_is_newer(result):
    df, _, _, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert df["year"].nunique() == 1 and int(df["year"].iloc[0]) > 2021


def test_other_group_split_into_listed_and_residual(result):
    df, labels, max_residual, _ = result
    d = data_rows(df, "ethnicity")
    cats = set(d.loc[d["region_id"] == "EE", "category"])
    assert reg.OTHER not in cats and reg.TOTAL not in cats
    assert reg.OTHER_RESIDUAL in cats and "ukrainlased" in cats and "Eestlased" in cats
    assert labels["ethnicity"]["Eestlased"] == "Estonians"
    assert max_residual > 0


def test_citizenship_country_uses_countries_not_groups(result):
    df, labels, _, _ = result
    d = data_rows(df, "citizenship_country")
    ee = d[d["region_id"] == "EE"]
    en = {labels["citizenship_country"][c] for c in ee["category"]}
    assert {"Estonian citizenship", "Russian Federation", "Ukraine", "Finland", "Citizenship undetermined"} <= en
    assert not en & {"Citizenship total", "Foreign citizenship", "Country in Asia",
                     "Citizenship of a European Union country (excl. Estonia)"}
    assert ee["share"].sum() == pytest.approx(1)


def test_group_residuals_and_municipalities(result):
    df, labels, _, info = result
    cob = data_rows(df, "country_of_birth")
    assert "Non-EU country (not listed separately)" in set(cob["category"])
    assert "EU country (excl. Estonia) (not listed separately)" in set(cob["category"])
    assert not set(cob["category"]) & {"EL-i riik (v.a Eesti)", "Välisriik (v.a EL-i riigid)", "Kokku"}
    cit = data_rows(df, "citizenship")
    assert labels["citizenship"]["Eesti"] == "Estonia"
    assert "Non-EU country (not listed separately)" in set(cit["category"])
    # Tallinn (EHAK 0784) and Tartu city are municipalities on LAU 2024
    assert "EE_0784" in set(cit.loc[cit["level"] == "LAU", "region_id"])
    assert info["RV068"]["empty"] == ["Toila rural municipality"]
    toila = df[(df["variable"] == "citizenship") & (df["region_id"] == "EE_0803")]
    assert list(toila["category"]) == [schema.NO_DATA_CATEGORY]


def test_census_no_longer_writes_register_variables():
    import transform_stat_estonia as census
    assert census.TABLES["RL21429"][4] == frozenset({"NUTS3", "LAU"})
    assert "RL21422" not in census.TABLES and "RL21423" not in census.TABLES
