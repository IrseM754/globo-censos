"""Total population of Austria's municipalities (Phase 0c F2) from Statistik Austria 'Bevölkerung zusammen'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_statistik_austria as pa  # noqa: E402

LAU = {"AT_90001", "AT_10101"}
DERIVED = {"AT_62280"}


def test_lau_and_derived_unit():
    df = pa.build(2026, {"AT": 30.0, "AT1": 30.0, "90001": 20.0, "10101": 6.0, "62280": 4.0}, LAU, DERIVED)
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["AT_62280", "ATMERGE2026", 4], ["AT_10101", "LAU2024", 6], ["AT_90001", "LAU2024", 20]]
    assert set(df["year"]) == {2026}


def test_checks():
    with pytest.raises(SystemExit):   # does not add up
        pa.build(2026, {"AT": 31.0, "90001": 20.0, "10101": 6.0, "62280": 4.0}, LAU, DERIVED)
    with pytest.raises(SystemExit):   # unknown code
        pa.build(2026, {"AT": 5.0, "99999": 5.0}, LAU, DERIVED)


def test_nuts_levels_published_and_checked():
    totals = {"AT": 30.0, "AT1": 30.0, "AT13": 20.0, "AT130": 20.0, "AT22": 10.0, "AT224": 10.0,
              "90001": 20.0, "10101": 6.0, "62280": 4.0}
    links = {"AT_90001": "AT130", "AT_10101": "AT224", "AT_62280": "AT224"}
    ids = {"AT", "AT1", "AT13", "AT130", "AT22", "AT224"}
    df = pa.build(2026, totals, LAU, DERIVED, links, ids)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["AT", "NUTS0", 30], ["AT13", "NUTS2", 20], ["AT130", "NUTS3", 20], ["AT22", "NUTS2", 10],
        ["AT224", "NUTS3", 10]]
    with pytest.raises(SystemExit):   # published NUTS 3 differs from its municipalities
        pa.build(2026, {**totals, "AT224": 11.0}, LAU, DERIVED, links, ids)
    with pytest.raises(SystemExit):   # code not in NUTS 2024
        pa.build(2026, totals, LAU, DERIVED, links, ids - {"AT224"})
