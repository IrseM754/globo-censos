"""Tests for the Kosovo Census 2024 transform (KAS ASKdata PxWeb JSON-stat, country level)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_kas_kosovo as xk  # noqa: E402

needs_raw = pytest.mark.skipif(not (xk.RAW / "census2024_05.en.json").exists(), reason="raw KAS files missing")


def test_cells_row_major_with_labels():
    js = {"id": ["A", "B"], "size": [2, 2],
          "dimension": {"A": {"label": "Year", "category": {"index": {"0": 0, "1": 1}, "label": {"0": "2024", "1": "2011"}}},
                        "B": {"label": "Cat", "category": {"index": {"x": 0, "y": 1}, "label": {"x": "Total", "y": "Y"}}}},
          "value": [10, None, 7, 8]}
    c = xk.cells(js)
    assert c[1] == ({"Year": (0, "2024"), "Cat": (1, "Y")}, None)
    assert c[2][0]["Year"] == (1, "2011") and c[2][1] == 7


@needs_raw
def test_transform_partitions_and_bases():
    df, labels, totals = xk.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(data["region_id"]) == {"XK", "XK00"}
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all() and len(sums) == 10
    # Everything but mother tongue on the enumerated basis; mother tongue on the estimated one.
    assert totals["census2024_22"] == xk.estimated_total() > totals["census2024_05"]
    nuts3 = df[df["region_id"].str.startswith("XK00") & (df["level"] == "NUTS3")]
    assert (nuts3["category"] == schema.NO_DATA_CATEGORY).all() and nuts3["region_id"].nunique() == 7
    assert labels["ethnicity"]["Shqiptar"] == "Albanian"
    assert "Kosovë" not in labels["place_of_birth"]  # parent item is not part of the partition
