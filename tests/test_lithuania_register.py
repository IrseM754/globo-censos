"""Tests for the Lithuania population-register transform (Statistics Lithuania S3R167, country level)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_lsd_lithuania_register as reg  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((reg.RAW / f"{flow}.data.xml").is_file() for flow in reg.TABLES), reason="raw S3R167 extracts missing")


def test_partition_confidential_residual():
    cells = {"T": (100.0, None), "A": (60.0, None), "B": (None, "konfidencialus"), "C": (None, "nebuvo"),
             "D": (30.0, None)}
    assert reg.partition("f", cells, "T") == [("A", 60.0), ("D", 30.0), (schema.NOT_PUBLISHED_CONFIDENTIAL, 10.0)]
    with pytest.raises(ValueError):  # categories short of the total without confidential cells
        reg.partition("f", {"T": (100.0, None), "A": (90.0, None)}, "T")


@pytest.fixture(scope="module")
def result():
    return reg.transform()


def test_country_only_and_partitions(result):
    df, _, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"LT"} and set(d["level"]) == {"NUTS0"}
    assert set(d["variable"]) == {"ethnicity", "citizenship_country", "country_of_birth"}
    sums = d.groupby("variable")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert df["year"].nunique() == 1 and int(df["year"].iloc[0]) > 2021
    assert not d.duplicated(["region_id", "layer", "variable", "year", "category"]).any()


def test_labels_and_categories(result):
    df, labels, report = result
    d = df[df["region_id"] == "LT"]
    cit = set(d.loc[d["variable"] == "citizenship_country", "category"])
    assert "Lietuva" in cit and "Gyventojai, turintys daugiau nei vieną pilietybę" in cit
    assert labels["ethnicity"]["Lenkai"] == "Poles"           # same English as the 2021 census
    assert labels["country_of_birth"]["Sakartvelas"] == "Georgia"  # published erratum corrected
    assert report["S3R167_M3010222"] > 0  # confidential countries of birth -> residual
