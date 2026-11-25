"""Tests for the Albanian Census 2023 transform (INSTAT PX-Web JSON-stat, prefectures)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_instat_albania as al  # noqa: E402

needs_raw = pytest.mark.skipif(not (al.RAW / "CENS_12.en.json").exists(), reason="raw INSTAT files missing")


def test_fold_removes_diacritics_and_spaces():
    assert al.fold("Korçë ") == al.fold("Korcë") == "korce"
    assert al.fold("Tiranë") == "tirane"


def test_cell_status_and_value():
    ds = {"dimension": {"id": ["A", "B"], "size": [2, 2],
                        "A": {"category": {"index": {"x": 0, "y": 1}}},
                        "B": {"category": {"index": {"1": 0, "2": 1}}}},
          "value": [1, 2, 3, None], "status": {"3": ".."}}
    assert al.cell(ds, {"A": "y", "B": "1"}) == (3, None)
    assert al.cell(ds, {"A": "y", "B": "2"}) == (None, "..")


@needs_raw
def test_transform_partitions_and_national_consistency():
    df, labels, skipped = al.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert not skipped
    assert set(data["region_id"]) == {"AL"} | set(al.prefecture_codes().values())
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all() and len(sums) == 13 * len(al.TABLES)
    # The 12 prefectures add up to the national table, category by category.
    pref = data[data["level"] == "NUTS3"].groupby(["variable", "category"])["value"].sum()
    nat = data[data["level"] == "NUTS0"].set_index(["variable", "category"])["value"]
    assert (pref.reindex(nat.index).fillna(0) == nat).all()
    assert labels["ethnicity"]["Shqiptare"] == "Albanian"


@needs_raw
def test_country_of_birth_and_citizenship():
    df, labels, _ = al.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable in ("country_of_birth", "citizenship_country"):
        d = data[data["variable"] == variable]
        assert set(d["level"]) == {"NUTS0", "NUTS3"} and d["region_id"].nunique() == 13
        assert labels[variable]["Shqipëri"] == "Albania"
        # Albania-born / Albanian citizens are the large majority everywhere.
        native = d[d["category"] == "Shqipëri"].set_index("region_id")["share"]
        assert len(native) == 13 and (native > 0.9).all()
    assert labels["citizenship_country"]["Pa shtetësi"] == "Stateless"
