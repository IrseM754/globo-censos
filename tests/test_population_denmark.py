"""Total population of Denmark's municipalities (Phase 0c F2) from DST FOLK1B 'Total'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_dst_denmark as pd_  # noqa: E402
import transform_dst_denmark as dk  # noqa: E402

Q = dk.EXPECTED_QUARTER


def test_municipalities_only():
    df = pd_.build(Q, {"000": 30.0, "081": 30.0, "101": 20.0, "851": 10.0}, {"DK_101", "DK_851"})
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["DK_101", "LAU2024", 20], ["DK_851", "LAU2024", 10]]
    assert set(df["year"]) == {int(Q[:4])} and set(df["source_id"]) == {"danmark/dst_folk1b"}


def test_sum_and_quarter_checks():
    with pytest.raises(SystemExit):
        pd_.build(Q, {"000": 31.0, "101": 20.0, "851": 10.0}, {"DK_101", "DK_851"})
    with pytest.raises(SystemExit):
        pd_.build("2020K1", {"000": 30.0, "101": 20.0, "851": 10.0}, {"DK_101", "DK_851"})


def test_nuts_levels():
    totals = {"000": 30.0, "081": 10.0, "084": 20.0, "101": 20.0, "851": 10.0}
    links = {"DK_101": "DK011", "DK_851": "DK050"}
    df = pd_.build(Q, totals, {"DK_101", "DK_851"}, links)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["DK", "NUTS0", 30], ["DK01", "NUTS2", 20], ["DK011", "NUTS3", 20], ["DK05", "NUTS2", 10],
        ["DK050", "NUTS3", 10]]
    with pytest.raises(SystemExit):   # NUTS 2 sums differ from the published regions
        pd_.build(Q, {**totals, "081": 11.0}, {"DK_101", "DK_851"}, links)
