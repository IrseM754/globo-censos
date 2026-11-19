"""Tests for the CSP Latvia census 2011 language transform (country level, Q17.2 = A)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_csp_latvia_census2011 as lv  # noqa: E402

needs_raw = pytest.mark.skipif(not (lv.RAW / "TSG11-07.lv.json").exists(), reason="CSP 2011 extract missing")


@needs_raw
def test_country_partition_and_labels():
    df, labels = lv.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"LV", "LV00"}
    assert set(d["year"]) == {2011} and set(d["variable"]) == {"language_at_home"}
    assert ((d.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    lvd = d[d["region_id"] == "LV"].set_index("category")["share"]
    assert lvd.idxmax() == "Latviešu" and lvd["Krievu"] > 0.3
    assert labels["language_at_home"]["Krievu"] == "Russian"
