"""Tests for the Germany Microcensus 2025 transform (language at home, immigrants' country of birth)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_destatis_mz as mz  # noqa: E402

pytestmark = pytest.mark.skipif(not mz.WORKBOOK.is_file(), reason="raw Microcensus workbook missing")


@pytest.fixture(scope="module")
def result():
    return mz.transform()


def test_whole_country_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"DE"} and set(d["year"]) == {2025}
    assert set(d["variable"]) == {"language_at_home", "country_of_birth_migration_status"}
    sums = d.groupby("variable")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    for v in labels:
        assert set(labels[v]) == set(d.loc[d["variable"] == v, "category"])


def test_published_totals(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY].groupby("variable")["value"].sum()
    # whole population in main-residence households and immigrants with a migration background (thousands x 1000)
    assert abs(d["language_at_home"] - 82_739_000) < 50_000
    assert abs(d["country_of_birth_migration_status"] - 82_739_000) < 50_000   # whole population


def test_group_rests_are_not_negative_and_german_leads(result):
    df, _ = result
    d = df[(df["region_id"] == "DE")].set_index(["variable", "category"])["share"]
    assert (d.dropna() > 0).all()
    assert d["language_at_home"].idxmax() == "nur Deutsch"
    assert "Übriges Afrika" in d["country_of_birth_migration_status"].index
    assert d["country_of_birth_migration_status"].idxmax() == "ohne Migrationshintergrund"   # Germans first
    assert d["country_of_birth_migration_status"]["Polen"] < 0.05
