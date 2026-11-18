"""Tests for the Estonia (Statistics Estonia JSON-stat) transform helpers."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_stat_estonia as ee  # noqa: E402


def _js(ids, sizes, cats, values, labels=None):
    dims = {}
    for d, cs in zip(ids, cats):
        lab = (labels or {}).get(d, {c: c for c in cs})
        dims[d] = {"label": d, "category": {"index": {c: i for i, c in enumerate(cs)}, "label": lab}}
    return {"id": ids, "size": sizes, "dimension": dims, "value": values}


def test_clean_drops_hierarchy_dots():
    assert ee.clean("..Anija  vald") == "Anija vald"
    assert ee.clean("....Kesklinn linnaosa") == "Kesklinn linnaosa"


def test_cells_row_major_with_fixed_dimensions():
    # Year (1) x Residence (2) x Sex (1) x Category (3)
    js = _js(["Aasta", "Elukoht", "Sugu", "Rahvus"], [1, 2, 1, 3],
             [["2021"], ["1", "EE001"], ["1"], ["1", "2", "3"]], [10, 7, 3, 4, 3, None])
    assert ee.cells(js) == {"1": {"1": 10, "2": 7, "3": 3}, "EE001": {"1": 4, "2": 3, "3": None}}


def test_regions_matches_code_and_name_and_recodes_by_name():
    lau = {"EE_0141": "Anija vald", "EE_0515": "Narva-Jõesuu linn"}
    residence = {"1": "Kogu Eesti", "EE001": "Põhja-Eesti", "00370000000000": "HARJU MAAKOND",
                 "00370141000001": "..Anija vald", "003701412928M5": "....Kehra linn",
                 "00450514000001": "..Narva-Jõesuu linn"}
    recoded = {}
    out = ee.regions(residence, lau, recoded)
    assert out == {"EE001": ("EE001", "NUTS3", "NUTS2024"),
                   "00370141000001": ("EE_0141", "LAU", "LAU2024"),
                   "00450514000001": ("EE_0515", "LAU", "LAU2024")}
    assert recoded == {"EE_0514": "EE_0515"}


def test_regions_rejects_name_mismatch():
    with pytest.raises(ValueError):
        ee.regions({"00370141000001": "..Harku vald"}, {"EE_0141": "Anija vald"})


def test_partition_suppressed_item_gives_none():
    assert ee.partition({"1": 10, "2": 10, "3": None}, "1", ["2", "3"], rounded=True) is None


def test_partition_share_over_sum_of_items():
    shares = ee.partition({"1": 100, "2": 60, "3": 41}, "1", ["2", "3"], rounded=False)
    assert shares == pytest.approx({"2": 60 / 101, "3": 41 / 101})


def test_partition_rejects_large_difference():
    with pytest.raises(ValueError):
        ee.partition({"1": 100, "2": 60, "3": 20}, "1", ["2", "3"], rounded=False)
