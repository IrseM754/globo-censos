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
