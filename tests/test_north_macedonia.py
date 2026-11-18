"""Tests for the North Macedonia (MakStat JSON-stat) transform helpers."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_makstat_north_macedonia as mk  # noqa: E402


def _js(ids, sizes, cats, values):
    dims = {d: {"label": d, "category": {"index": {c: i for i, c in enumerate(cs)},
                                         "label": {c: c for c in cs}}}
            for d, cs in zip(ids, cats)}
    return {"id": ids, "size": sizes, "dimension": dims, "value": values}


def test_cell_values_takes_first_municipality_row_major():
    munis = ["0000"] + [f"m{i}" for i in range(81)]
    # dims: municipality (82) x sex (1) x category (3); Republic row first
    values = [10, 7, 3] + [1, 1, 0] * 81
    js = _js(["Muni", "Sex", "Cat"], [82, 1, 3], [munis, ["0"], ["00", "01", "02"]], values)
    cat, vals = mk.cell_values(js)
    assert cat == "Cat" and vals == {"00": 10, "01": 7, "02": 3}


def test_cell_values_country_only_table():
    js = _js(["Lang", "Sex"], [3, 1], [["0", "1", "2"], ["0"]], [5, 4, 1])
    assert mk.muni_dim(js) is None
    assert mk.cell_values(js) == ("Lang", {"0": 5, "1": 4, "2": 1})


def test_cell_values_selects_municipality_item():
    munis = ["0000", "m1", "m2"] + [f"x{i}" for i in range(79)]
    values = [10, 7, 3, 6, 5, 1, 4, 2, 2] + [0, 0, 0] * 79
    js = _js(["Muni", "Sex", "Cat"], [82, 1, 3], [munis, ["0"], ["00", "01", "02"]], values)
    assert mk.cell_values(js, 2) == ("Cat", {"00": 4, "01": 2, "02": 2})


def test_nuts3_partitions_sums_municipalities_and_skips_aggregates():
    names = ["Република Северна Македонија", "Град Скопје", "A", "B"] + [f"x{i}" for i in range(78)]
    values = [10, 7, 3, 9, 9, 0, 6, 5, 1, 4, 2, 2] + [0, 0, 0] * 78
    js = _js(["Muni", "Sex", "Cat"], [82, 1, 3], [names, ["0"], ["00", "01", "02"]], values)
    mapping = {"A": "R1", "B": "R2", **{f"x{i}": "R2" for i in range(78)}}
    out = mk.nuts3_partitions(js, ["00", "01", "02"], {"00": 10, "01": 7, "02": 3}, mapping)
    assert out == {"R1": {"00": 6, "01": 5, "02": 1}, "R2": {"00": 4, "01": 2, "02": 2}}
