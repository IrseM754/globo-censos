"""Total population of Sweden's municipalities (Phase 0c F2) from SCB FolkmRegFlandKCKM 'TOTfod'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_scb_sweden as ps  # noqa: E402


def test_municipalities_only_with_lau_codes():
    df = ps.build(2025, {"00": 1000.0, "01": 1000.0, "0180": 600.0, "0114": 401.0}, 1000.0, {"SE_0180", "SE_0114"})
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["SE_0114", "LAU2024", 401], ["SE_0180", "LAU2024", 600]]
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {"sverige/scb"}


def test_municipalities_must_match_lau():
    with pytest.raises(SystemExit):
        ps.build(2025, {"0180": 600.0}, 600.0, {"SE_0180", "SE_0114"})


def test_nuts_levels():
    totals = {"00": 1000.0, "01": 700.0, "03": 300.0, "0180": 699.0, "0380": 301.0}
    links = {"SE_0180": "SE110", "SE_0380": "SE121"}
    df = ps.build(2025, totals, 1000.0, {"SE_0180", "SE_0380"}, links)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["SE", "NUTS0", 1000], ["SE11", "NUTS2", 700], ["SE110", "NUTS3", 700], ["SE12", "NUTS2", 300],
        ["SE121", "NUTS3", 300]]
    with pytest.raises(SystemExit):   # two counties in one NUTS 3 region
        ps.build(2025, totals, 1000.0, {"SE_0180", "SE_0380"}, {"SE_0180": "SE110", "SE_0380": "SE110"})
    with pytest.raises(SystemExit):   # a county spanning two NUTS 3 regions
        ps.county_nuts3({"SE_0180": "SE110", "SE_0181": "SE121"})
