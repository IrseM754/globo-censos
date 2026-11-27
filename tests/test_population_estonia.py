"""Total population of Estonia's counties and municipalities (Phase 0c F2) from RV068 'Total'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_stat_estonia as pe  # noqa: E402


def sample():
    place_en = {"1": "Whole country", "5": "County unknown", "37": "Harju county", "39": "Hiiu county",
                "6": "Northern Estonia", "784": "Tallinn", "803": "Toila rural municipality"}
    geo = {"harju county": ("EE_0037", "county", "EHAK2017"), "hiiu county": ("EE_0039", "county", "EHAK2017"),
           "northern estonia": ("EE001", "NUTS3", "NUTS2024"), "tallinn": ("EE_0784", "LAU", "LAU2024"),
           "toila rural municipality": ("EE_0803", "LAU", "LAU2024")}
    pops = {"1": 110, "5": 10, "37": 90, "39": 10, "6": 90, "784": 100}
    return place_en, geo, pops


def test_counties_municipalities_and_nuts():
    place_en, geo, pops = sample()
    df = pe.build(2026, pops, place_en, geo)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["EE", "NUTS0", 110], ["EE00", "NUTS2", 110], ["EE001", "NUTS3", 90]]
    assert df[df["boundary_version"] != "NUTS2024"].to_dict("records") == [
        {"region_id": "EE_0037", "level": "county", "boundary_version": "EHAK2017", "year": 2026,
         "population": 90, "source_id": "estonia/stat_register"},
        {"region_id": "EE_0039", "level": "county", "boundary_version": "EHAK2017", "year": 2026,
         "population": 10, "source_id": "estonia/stat_register"},
        {"region_id": "EE_0784", "level": "LAU", "boundary_version": "LAU2024", "year": 2026,
         "population": 100, "source_id": "estonia/stat_register"}]  # empty Toila skipped


def test_check_needs_fifteen_counties():
    place_en, geo, pops = sample()
    with pytest.raises(SystemExit):
        pe.check(pe.build(2026, pops, place_en, geo), pops, place_en)
