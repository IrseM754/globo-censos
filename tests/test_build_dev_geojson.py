"""Tests for pipeline/build_dev_geojson.py (merging national sources per mode)."""
from __future__ import annotations

import json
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


def test_encode_mode_stores_names_and_sources_once():
    a = json.dumps({"year": 2021, "source_id": "s1", "cats": [["X", 0.75, 3], ["Y", 0.25, 1]]})
    b = json.dumps({"year": 2021, "source_id": "s1", "cats": [["Y", 1.0, 5]]})
    c = json.dumps({"year": 2011, "source_id": "s2", "nodata": True})
    enc = bd.encode_mode([a, None, b, c])
    assert enc["names"] == ["X", "Y"]
    assert enc["sources"] == ["s1", "s2"]
    assert enc["rows"] == [[2021, 0, 0, [0, 0.75, 3, 1, 0.25, 1]], None, [2021, 0, 0, [1, 1.0, 5]], [2011, 1, 1, []]]


def test_write_mode_files_moves_breakdowns_out_of_features(tmp_path):
    feats = [{"properties": {"region_id": "A", "culture__x": json.dumps({"year": 1, "source_id": "s", "cats": []})}},
             {"properties": {"region_id": "B"}}]
    (tmp_path / "stale.json").write_text("{}", encoding="utf-8")
    keys = bd.write_mode_files(feats, tmp_path)
    assert keys == ["culture__x"]
    assert all("culture__x" not in f["properties"] for f in feats)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["culture__x.json"]
    rows = json.loads((tmp_path / "culture__x.json").read_text(encoding="utf-8"))["rows"]
    assert rows == [[1, 0, 0, []], None]


def test_bosnia_entities_fill_the_nuts3_level():
    extra, rules = bd.fill_down("europe", "NUTS3")
    assert rules == [("NUTS2", {"BA", "ES53", "ES70"})]
    assert set(extra["region_id"].astype(str)) <= {"BA01", "BA02", "BA03", "ES53", "ES70"}
    assert {"BA01", "BA02", "BA03"} <= set(extra["region_id"].astype(str))
    # Spain's island communities replace their island NUTS 3 units (register published by province only)
    assert bd.replaced_prefixes(rules) == {"ES53", "ES70"}
    assert bd.fill_down("europe", "NUTS2")[0].empty
