"""Tests for the Sweden SCB transform (country of birth by region, citizenship of Sweden, 31 December)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_scb_sweden as scb  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((scb.RAW / f"{t}.json").is_file() for t in ("FolkmRegFlandKCKM", "UtlmedbRCKM", "FolkmMedblandHVD")),
    reason="raw SCB files missing")


@pytest.fixture(scope="module")
def result():
    return scb.transform()


def test_levels_and_partitions(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d["year"].nunique() == 1
    per = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()
    assert per == {("citizenship_country", "NUTS0"): 1, ("country_of_birth", "NUTS0"): 1,
                   ("country_of_birth", "NUTS2"): 8, ("country_of_birth", "NUTS3"): 21,
                   ("country_of_birth", "LAU"): 290, ("foreign_swedish_background", "NUTS0"): 1,
                   ("foreign_swedish_background", "NUTS2"): 8, ("foreign_swedish_background", "NUTS3"): 21,
                   ("foreign_swedish_background", "LAU"): 290}
    sums = d.groupby(["level", "region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert set(labels["country_of_birth"]) == set(d.loc[d["variable"] == "country_of_birth", "category"])


def test_natives(result):
    df, _ = result
    se = df[df["region_id"] == "SE"]
    assert "Sweden" in set(se.loc[se["variable"] == "country_of_birth", "category"])
    assert "Swedish citizenship" in set(se.loc[se["variable"] == "citizenship_country", "category"])
    assert "other countries" in set(se.loc[se["variable"] == "country_of_birth", "category"])


def test_ckm_tolerance():
    scb.check_total("ok", 10000, 10050)
    with pytest.raises(ValueError):
        scb.check_total("too far", 10000, 10200)
