"""Total population of Albania (Phase 0c F2) from INSTAT's prefecture workbook (1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_instat_albania as pa  # noqa: E402

CODES = {"diber": "AL011", "tirane": "AL022", "korce": "AL034"}


def test_levels_and_sums():
    values = {"Gjithsej/Total": 60, "Dibër": 10, "Tiranë": 30, "Korçë": 20}
    df = pa.build(2026, values, CODES)
    by = dict(zip(df["region_id"], zip(df["level"], df["population"])))
    assert by["AL"] == ("NUTS0", 60)
    assert by["AL022"] == ("NUTS3", 30) and by["AL02"] == ("NUTS2", 30)
    assert by["AL01"] == ("NUTS2", 10) and by["AL03"] == ("NUTS2", 20)
    assert set(df["year"]) == {2026} and set(df["source_id"]) == {pa.SOURCE_ID}


def test_prefectures_must_add_up():
    with pytest.raises(SystemExit):
        pa.build(2026, {"Gjithsej/Total": 61, "Dibër": 10, "Tiranë": 30, "Korçë": 20}, CODES)


def test_missing_prefecture_rejected():
    with pytest.raises(SystemExit):
        pa.build(2026, {"Gjithsej/Total": 40, "Dibër": 10, "Tiranë": 30}, CODES)


@pytest.mark.skipif(not pa.RAW.exists(), reason="raw INSTAT workbook not downloaded")
def test_real_file():
    import transform_instat_albania as al
    year, values = pa.read()
    df = pa.build(year, values, al.prefecture_codes())
    assert year >= 2026 and len(df) == 1 + 3 + 12
