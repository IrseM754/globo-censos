"""Tests for the Latvia (CSP population register, JSON-stat) transform helpers."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_csp_latvia as lv  # noqa: E402


def _js(ids, sizes, cats, values):
    dims = {d: {"label": d, "category": {"index": {c: i for i, c in enumerate(cs)},
                                         "label": {c: c for c in cs}}}
            for d, cs in zip(ids, cats)}
    return {"id": ids, "size": sizes, "dimension": dims, "value": values}


def test_cells_with_fixed_dimensions():
    js = _js(["SEX", "CITIZEN", "AREA", "TIME"], [1, 3, 2, 1],
             [["T"], ["TOTAL", "A", "B"], ["LV", "LV0001000"], ["2026"]], [10, 4, 7, 3, 3, 1])
    assert lv.cells(js, "CITIZEN") == {"LV": {"TOTAL": 10, "A": 7, "B": 3},
                                       "LV0001000": {"TOTAL": 4, "A": 3, "B": 1}}
    assert lv.year_of(js) == 2026


def test_choose_partition_falls_back_when_suppressed():
    vals = {"TOTAL": 100, "LV": 90, "EU27_2020_X_LV": 4, "NEU27_2020": 6, "UK": None, "CIS": 3, "OTH": 2}
    assert lv.choose_partition(vals, [lv.FINE_BIRTH, lv.COARSE_BIRTH]) == lv.COARSE_BIRTH
    vals["UK"] = 1
    assert lv.choose_partition(vals, [lv.FINE_BIRTH, lv.COARSE_BIRTH]) == lv.FINE_BIRTH
    assert lv.choose_partition({"TOTAL": None}, [lv.FINE_BIRTH]) is None


def test_regions_maps_nuts3_and_lau_and_skips_others():
    areas = {"LV": "Latvija", "LV00A": "Rīgas statistiskais reģions", "LV006": "Rīgas (pirms 2024)",
             "LV0001000": "Rīga", "LV0038000": "Madonas novads (līdz 01.07.2025.)",
             "LV0038001": "Madonas novads (no 01.07.2025.)", "LVRIG58": "..Atgāzene"}
    out = lv.regions(areas, {"LV00A"}, {"LV_0001000": "Rīga", "LV_0038000": "Madonas novads"})
    assert out == {"LV00A": ("LV00A", "NUTS3", "NUTS2024"),
                   "LV0001000": ("LV_0001000", "LAU", "LAU2024"),
                   "LV0038000": ("LV_0038000", "LAU", "LAU2024")}
    # The merged Madona (from 1 Jul 2025) goes to the derived boundary when its catalog is given (Q17 = 1A).
    out = lv.regions(areas, set(), {}, {"LV_0038001": "Madonas novads (no 01.07.2025.)"})
    assert out == {"LV0038001": ("LV_0038001", "LAU", "LVMERGE2025")}


def test_regions_rejects_name_mismatch():
    with pytest.raises(ValueError):
        lv.regions({"LV0001000": "Daugavpils"}, set(), {"LV_0001000": "Rīga"})
