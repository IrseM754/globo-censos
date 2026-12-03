"""Tests for the STATEC 2021 census by commune (pipeline/transform_statec_communes.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statec_communes as t  # noqa: E402

pytestmark = pytest.mark.skipif(not (t.RAW / "DF_B1625.csv").is_file() or not (t.RAW / "DF_B1626.csv").is_file(),
                                reason="raw STATEC census files missing (run download_statec_communes.py)")


@pytest.fixture(scope="module")
def result():
    return t.transform()


def published_total(fname: str, dim: str) -> float:
    d = pd.read_csv(t.RAW / fname, dtype=str, keep_default_na=False)
    row = d[(d["SEX"] == "_T") & (d["GEO"] == "_T") & (d[dim] == "_T")]
    assert len(row) == 1
    return float(row["OBS_VALUE"].iloc[0])


def test_commune_shares_sum_to_one(result):
    df, _ = result
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] == "LAU")]
    assert d["region_id"].str.startswith("LU_").all()
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert d.groupby("variable")["region_id"].nunique().min() >= 98


def test_national_total_matches_published(result):
    df, _ = result
    for variable, (fname, dim, _, _) in t.VARIABLES.items():
        total = published_total(fname, dim)
        nat = df[(df["region_id"] == "LU") & (df["variable"] == variable)]
        assert nat["value"].sum() == pytest.approx(total)
        lau = df[(df["level"] == "LAU") & (df["variable"] == variable) & df["region_id"].str.startswith("LU_")]
        assert lau["value"].sum() <= total


def test_merged_communes_no_data_unless_summed(result):
    df, _ = result
    merged = df[df["region_id"].isin(["LU_0711", "LU_1209"])]
    if not t.SUM_MERGED:
        assert (merged["category"] == schema.NO_DATA_CATEGORY).all()
        assert len(merged) == 2 * len(t.VARIABLES)


def test_labels_cover_categories(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable, g in d.groupby("variable"):
        assert set(g["category"]) <= set(labels[variable])
