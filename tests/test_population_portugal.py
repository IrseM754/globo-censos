"""Total population of Portugal (Phase 0c F2) from INE indicator 0012903 (NUTS 2024, 31 December)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_ine_portugal as pp  # noqa: E402


def _values() -> dict[str, int]:
    nuts2 = {"11": 30, "15": 5, "19": 20, "1A": 25, "1B": 10, "1C": 5, "1D": 5, "20": 3, "30": 2}
    v = dict(nuts2)
    v["1"] = sum(x for k, x in nuts2.items() if k.startswith("1"))
    v["2"], v["3"] = 3, 2
    v["PT"] = sum(nuts2.values())
    return v


def test_levels_and_single_nuts3():
    df = pp.build(2025, _values())
    by = dict(zip(df["region_id"], df["population"]))
    assert by["PT"] == 105 and by["PT11"] == 30 and by["PT1A"] == 25
    assert by["PT1A0"] == 25 and by["PT200"] == 3 and by["PT300"] == 2 and by["PT150"] == 5
    assert "PT111" not in by and "PT1" not in by
    assert sorted(df["level"].unique()) == ["NUTS0", "NUTS2", "NUTS3"]
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {pp.SOURCE_ID}


def test_regions_must_add_up():
    v = _values()
    v["11"] += 1
    with pytest.raises(SystemExit):
        pp.build(2025, v)


def test_unexpected_place_rejected():
    v = _values()
    v["111"] = 1
    with pytest.raises(SystemExit):
        pp.build(2025, v)


@pytest.mark.skipif(not pp.RAW.exists(), reason="raw INE file not downloaded")
def test_real_file_adds_up():
    year, values = pp.read()
    df = pp.build(year, values)
    assert len(df) == 1 + 9 + 5
