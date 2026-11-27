"""Total population of the Netherlands' municipalities (Phase 0c F2) from CBS 85644NED 'Totaal'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_cbs_netherlands as pn  # noqa: E402

LAU = {"NL_GM0363", "NL_GM0014"}


def test_municipalities():
    df = pn.build(2026, {"NL01": 30.0, "GM0363": 20.0, "GM0014": 10.0}, LAU)
    assert df[["region_id", "level", "boundary_version", "population"]].values.tolist() == [
        ["NL_GM0014", "LAU", "LAU2024", 10], ["NL_GM0363", "LAU", "LAU2024", 20]]
    assert set(df["year"]) == {2026} and set(df["source_id"]) == {"nederland/cbs_statline"}


def test_checks():
    with pytest.raises(SystemExit):   # does not add up
        pn.build(2026, {"NL01": 31.0, "GM0363": 20.0, "GM0014": 10.0}, LAU)
    with pytest.raises(SystemExit):   # unknown municipality
        pn.build(2026, {"NL01": 30.0, "GM0363": 20.0, "GM9999": 10.0}, LAU)


def test_nuts_levels():
    links = {"NL_GM0363": "NL329", "NL_GM0014": "NL111"}
    df = pn.build(2026, {"NL01": 30.0, "GM0363": 20.0, "GM0014": 10.0}, LAU, links)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["NL", "NUTS0", 30], ["NL11", "NUTS2", 10], ["NL111", "NUTS3", 10], ["NL32", "NUTS2", 20],
        ["NL329", "NUTS3", 20]]
    with pytest.raises(SystemExit):   # municipality without NUTS 3
        pn.build(2026, {"NL01": 30.0, "GM0363": 20.0, "GM0014": 10.0}, LAU, {"NL_GM0363": "NL329"})
