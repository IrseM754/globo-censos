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
