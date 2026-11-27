"""Total population of Iceland's NUTS regions (Phase 0c F2) from Hagstofa MAN04203 'Total'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_hagstofa_iceland as pi  # noqa: E402


def test_country_and_nuts3_sums():
    df = pi.build(2026, {"IS": 100, "0000": 50, "1000": 20, "6000": 30})
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["IS", "NUTS0", 100], ["IS00", "NUTS2", 100], ["IS001", "NUTS3", 70], ["IS002", "NUTS3", 30]]
    assert set(df["year"]) == {2026} and set(df["boundary_version"]) == {"NUTS2024"}


def test_municipalities_must_add_up():
    with pytest.raises(SystemExit):
        pi.build(2026, {"IS": 101, "0000": 50, "6000": 50})


def test_real_table_adds_up():
    year, pops = pi.read()
    df = pi.build(year, pops)
    assert year >= 2026 and len(df) == 4
