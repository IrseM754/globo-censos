"""Total population of Czechia, its NUTS regions and municipalities (Phase 0c F2) from ČSÚ DataStat OBY02A."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_czso_czechia as pc  # noqa: E402

ROWS = pd.DataFrame([("CZ", "Česko", 30), ("CZ01", "Praha", 20), ("CZ010", "Hlavní město Praha", 20),
                     ("CZ02", "Střední Čechy", 10), ("CZ020", "Středočeský kraj", 10),
                     ("CZ0201", "Benešov", 10), ("1000", "ORP", 10),
                     ("554782", "Praha", 20), ("535273", "Veltrusy (okr. Mělník)", 10)],
                    columns=["code", "name", "population"])
LAU = {"CZ_554782": "Praha", "CZ_535273": "Veltrusy"}
NUTS = {"CZ": "NUTS0", "CZ01": "NUTS2", "CZ02": "NUTS2", "CZ010": "NUTS3", "CZ020": "NUTS3"}


def test_country_regions_and_municipalities():
    df = pc.build(2026, ROWS, LAU, NUTS)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["CZ_535273", "LAU", 10], ["CZ_554782", "LAU", 20],
        ["CZ", "NUTS0", 30], ["CZ01", "NUTS2", 20], ["CZ010", "NUTS3", 20],
        ["CZ02", "NUTS2", 10], ["CZ020", "NUTS3", 10]]
    assert set(df["year"]) == {2026}


def test_checks():
    with pytest.raises(SystemExit):   # municipalities do not add up
        pc.build(2026, ROWS.replace({"population": {10: 11}}).assign(
            population=lambda d: d["population"].where(d["code"] != "CZ", 30)), LAU, NUTS)
    with pytest.raises(SystemExit):   # a municipality missing from the table
        pc.build(2026, ROWS, {**LAU, "CZ_500011": "Želechovice nad Dřevnicí"}, NUTS)
    with pytest.raises(SystemExit):   # name mismatch
        pc.build(2026, ROWS, {**LAU, "CZ_554782": "Brno"}, NUTS)
    with pytest.raises(SystemExit):   # a NUTS 2024 unit missing from the table
        pc.build(2026, ROWS, LAU, {**NUTS, "CZ03": "NUTS2"})
