"""Tests for pipeline/build_dev_geojson.py (merging national sources per mode)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_dev_geojson as bd  # noqa: E402


def _rows(source, region, cats):
    return [
        {"region_id": region, "level": "NUTS3", "boundary_version": "NUTS2024", "year": 2021,
         "layer": "culture", "variable": "ethnicity", "category": c, "value": v, "share": s,
         "source_id": source}
        for c, v, s in cats
    ]


def test_source_with_data_wins_over_no_data():
    df = pd.DataFrame(
        _rows("a/x", "HR031", [("Hrvati", 90, 0.9), ("Srbi", 10, 0.1)])
        + _rows("b/y", "HR031", [("no data", 0, 1.0)])
        + _rows("a/x", "SI031", [("no data", 0, 1.0)])
        + _rows("b/y", "SI031", [("no data", 0, 1.0)])
    )
    out = bd.merge_sources(df)
    hr = out[out["region_id"] == "HR031"]
    assert set(hr["source_id"]) == {"a/x"} and len(hr) == 2
    si = out[out["region_id"] == "SI031"]
    assert list(si["category"]) == ["no data"]


def test_two_sources_with_data_is_an_error():
    df = pd.DataFrame(_rows("a/x", "HR031", [("A", 1, 1.0)]) + _rows("b/y", "HR031", [("B", 1, 1.0)]))
    with pytest.raises(ValueError):
        bd.merge_sources(df)


def test_every_area_level_has_geometry_files():
    for area, cfg in bd.AREAS.items():
        for level, geoms in cfg["levels"].items():
            for file, _ in geoms:
                assert (bd.BOUNDARIES / file).exists() or file.startswith("LAU2024"), (area, level, file)


def test_mode_versions_one_version_per_mode():
    a = pd.DataFrame(_rows("x/a", "AT111", [("A", 1, 1.0)]))
    b = pd.DataFrame(_rows("x/b", "AT111", [("A", 1, 1.0)])).assign(
        boundary_version="NUTS2021", variable="country_of_birth")
    nd = pd.DataFrame(_rows("x/c", "PT191", [("no data", None, None)])).assign(boundary_version="NUTS2021")
    assert bd.mode_versions(pd.concat([a, b, nd])) == {
        "culture__ethnicity": "NUTS2024", "culture__country_of_birth": "NUTS2021"}
    clash = b.assign(variable="ethnicity")
    with pytest.raises(ValueError):
        bd.mode_versions(pd.concat([a, clash]))
