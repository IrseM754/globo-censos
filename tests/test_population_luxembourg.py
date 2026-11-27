"""Total population of Luxembourg (Phase 0c F2) from STATEC DF_B1113 'TOTAL POPULATION'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_statec_luxembourg as pl  # noqa: E402


def test_same_total_on_every_nuts_level():
    df = pl.build(2026, 100.0)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["LU", "NUTS0", 100], ["LU00", "NUTS2", 100], ["LU000", "NUTS3", 100]]
    assert set(df["year"]) == {2026}


def test_needs_a_total():
    with pytest.raises(SystemExit):
        pl.build(2026, float("nan"))
