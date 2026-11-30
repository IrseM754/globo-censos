"""Portugal Census 2021 religion, Liechtenstein Census 2020 and Statistics Iceland religion: levels and partitions."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import schema  # noqa: E402


def published(df):
    return df[df["category"] != schema.NO_DATA_CATEGORY]


def check_partitions(d):
    sums = d.groupby(["level", "region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()


@pytest.mark.skipif(not (schema.RAW_DIR / "portugal" / "ine_census2021_religion" / "0012311.PT.json").is_file(),
                    reason="raw INE files not downloaded")
def test_portugal_religion():
    import transform_ine_portugal_religion as t
    df, labels = t.transform()
    d = published(df)
    per = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert per == {"LAU": 3092, "NUTS0": 1, "NUTS2": 9, "NUTS3": 26}
    assert set(d["year"]) == {2021} and set(d["layer"]) == {"religion"}
    assert len(labels["religion"]) == 11
    check_partitions(d)


@pytest.mark.skipif(not any((schema.RAW_DIR / "liechtenstein" / "statistik_census2020").glob("*.xlsx")),
                    reason="raw Liechtenstein workbook not downloaded")
def test_liechtenstein_census2020():
    import transform_li_census2020 as t
    df, labels = t.transform()
    d = published(df)
    per = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()
    for v in ("religion", "main_language", "language_at_home"):
        assert per[(v, "LAU")] == 11 and per[(v, "NUTS0")] == 1
    country = d[(d["region_id"] == "LI") & (d["variable"] == "religion")]
    assert country["value"].sum() == 39055
    check_partitions(d)


@pytest.mark.skipif(not (schema.RAW_DIR / "island" / "hagstofa_religion" / "MAN10001.json").is_file(),
                    reason="raw Statistics Iceland file not downloaded")
def test_iceland_religion():
    import transform_hagstofa_iceland_religion as t
    d = published(t.transform())
    assert set(d["region_id"]) == {"IS", "IS00"}
    assert "No religious organisation" in set(d["category"])
    check_partitions(d)
