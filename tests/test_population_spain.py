"""Total population of Spain's municipalities (Phase 0c F2) from the INE annual census 'Total' row."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_ine_spain as ps  # noqa: E402

LAU = {"ES_28079", "ES_28005", "ES_08019"}
TOTALS = {"00": 60.0, "28": 30.0, "08": 30.0, "28079": 25.0, "28005": 5.0, "08019": 30.0}


def test_municipalities():
    df = ps.build(2026, TOTALS, LAU)
    assert df[["region_id", "level", "boundary_version", "population"]].values.tolist() == [
        ["ES_08019", "LAU", "LAU2024", 30], ["ES_28005", "LAU", "LAU2024", 5], ["ES_28079", "LAU", "LAU2024", 25]]
    assert set(df["year"]) == {2026} and set(df["source_id"]) == {"espana/ine_censo_anual"}


def test_checks():
    with pytest.raises(SystemExit):   # province does not add up
        ps.build(2026, {**TOTALS, "28": 31.0}, LAU)
    with pytest.raises(SystemExit):   # Spain does not add up
        ps.build(2026, {**TOTALS, "00": 61.0}, LAU)
    with pytest.raises(SystemExit):   # municipality missing from LAU
        ps.build(2026, TOTALS, LAU | {"ES_41091"})


NUTS3 = {"ES_28079": "ES300", "ES_28005": "ES300", "ES_08019": "ES511"}


def test_nuts_levels():
    df = ps.build(2026, TOTALS, LAU, NUTS3)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["ES", "NUTS0", 60], ["ES30", "NUTS2", 30], ["ES300", "NUTS3", 30], ["ES51", "NUTS2", 30],
        ["ES511", "NUTS3", 30]]
    assert len(df[df["level"] == "LAU"]) == 3


def test_nuts_checks():
    with pytest.raises(SystemExit):   # a NUTS 3 region across two provinces
        ps.build(2026, TOTALS, LAU, {**NUTS3, "ES_08019": "ES300"})
    with pytest.raises(SystemExit):   # municipality without NUTS 3
        ps.build(2026, TOTALS, LAU, {k: v for k, v in NUTS3.items() if k != "ES_08019"})
