"""Total population of Croatia (Phase 0c F2) from DZS sheet 7.4.4 (counties, 31 December)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_dzs_croatia as pc  # noqa: E402

CODES = {"zagrebačka": "HR065", "grad zagreb": "HR050", "istarska": "HR036"}


def test_levels_and_sums():
    values = {"Republika Hrvatska": 60, "Zagrebačka": 10, "Grad Zagreb": 30, "Istarska": 20}
    df = pc.build(2025, values, CODES)
    by = dict(zip(df["region_id"], zip(df["level"], df["population"])))
    assert by["HR"] == ("NUTS0", 60)
    assert by["HR050"] == ("NUTS3", 30) and by["HR05"] == ("NUTS2", 30)
    assert by["HR03"] == ("NUTS2", 20) and by["HR06"] == ("NUTS2", 10)
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {pc.SOURCE_ID}


def test_counties_must_add_up():
    with pytest.raises(SystemExit):
        pc.build(2025, {"Republika Hrvatska": 61, "Zagrebačka": 10, "Grad Zagreb": 30, "Istarska": 20}, CODES)


def test_missing_county_rejected():
    with pytest.raises(SystemExit):
        pc.build(2025, {"Republika Hrvatska": 40, "Zagrebačka": 10, "Grad Zagreb": 30}, CODES)


@pytest.mark.skipif(not pc.RAW.exists(), reason="raw DZS workbook not downloaded")
def test_real_file():
    import transform_dzs_croatia as hr
    year, values = pc.read()
    df = pc.build(year, values, hr.county_codes())
    assert year >= 2025 and len(df) == 1 + 4 + 21
