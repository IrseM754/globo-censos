"""Total population of Liechtenstein and its municipalities (Phase 0c F2) from table 2.1.5 'Total'."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_li_statistik as pl  # noqa: E402

LAU = {"Vaduz": "LI_LI000001", "Planken": "LI_LI000002"}


def test_country_and_municipalities():
    df = pl.build(2025, pd.Series([30.0, 20.0, 10.0], index=["Total", "Vaduz", "Planken"]), LAU)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["LI_LI000001", "LAU", 20], ["LI_LI000002", "LAU", 10],
        ["LI", "NUTS0", 30], ["LI00", "NUTS2", 30], ["LI000", "NUTS3", 30]]
    assert set(df["year"]) == {2025}


def test_checks():
    with pytest.raises(SystemExit):   # municipalities do not add up
        pl.build(2025, pd.Series([31.0, 20.0, 10.0], index=["Total", "Vaduz", "Planken"]), LAU)
    with pytest.raises(SystemExit):   # a municipality missing from LAU 2024
        pl.build(2025, pd.Series([30.0, 30.0], index=["Total", "Vaduz"]), LAU)
