"""Total population of Montenegro (Phase 0c F2) from MONSTAT's estimates workbook (31 December)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_monstat_montenegro as pm  # noqa: E402


def test_same_total_at_every_level():
    df = pm.build(2025, 600000)
    assert list(zip(df["region_id"], df["level"])) == [("ME", "NUTS0"), ("ME00", "NUTS2"), ("ME000", "NUTS3")]
    assert set(df["population"]) == {600000} and set(df["year"]) == {2025}
    assert set(df["source_id"]) == {pm.SOURCE_ID}


def test_implausible_total_rejected():
    with pytest.raises(SystemExit):
        pm.build(2025, 0)


@pytest.mark.skipif(not pm.RAW.exists(), reason="raw MONSTAT workbook not downloaded")
def test_real_file():
    year, total = pm.read()
    assert year >= 2025 and 500000 < total < 700000
