"""Total population of Latvia's municipalities (Phase 0c F2) from CSP IRV031 'TOTAL'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_csp_latvia as pl  # noqa: E402

TARGETS = {"LV0001000": ("LV_0001000", "LAU", "LAU2024"), "LV0038001": ("LV_0038001", "LAU", "LVMERGE2025"),
           "LV00A": ("LV00A", "NUTS3", "NUTS2024")}


def test_units_only():
    df = pl.build(2026, {"LV": 30, "LV0001000": 20, "LV0038001": 10, "LV00A": 25}, TARGETS)
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["LV_0001000", "LAU2024", 20], ["LV_0038001", "LVMERGE2025", 10]]
    assert set(df["year"]) == {2026}


def test_checks():
    with pytest.raises(SystemExit):   # does not add up
        pl.build(2026, {"LV": 31, "LV0001000": 20, "LV0038001": 10}, TARGETS)
    with pytest.raises(SystemExit):   # a unit without figures makes the sum fall short
        pl.build(2026, {"LV": 30, "LV0001000": 20, "LV0038001": None}, TARGETS)
    df = pl.build(2026, {"LV": 20, "LV0001000": 20, "LV0038001": None}, TARGETS)
    assert df["region_id"].tolist() == ["LV_0001000"]
