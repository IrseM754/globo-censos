"""Total population of Georgia's regions and self-governed units (Phase 0c F2): parsing of the Geostat workbook."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_geostat_georgia_population as ge  # noqa: E402

UNITS = {"Batumi": ("GE1511", "GE15"), "Keda": ("GE1523", "GE15"), "Tkibuli": ("GE2636", "GE26")}


def _data(batumi: float = 0.3) -> list[tuple[str, object]]:
    return [("Georgia", 2.5), ("C. Tbilisi Municipality", 1.6), ("Abkhazia A.R.", "-"), ("Ajara Municipality", "-"),
            ("Adjara A.R.", 0.4), ("C. Batumi Municipality", batumi), ("Keda Municipality", 0.1),
            ("Imereti", 0.5), ("C. Kutaisi*", None), ("Tqibuli Municipality", 0.5),
            ("- Occupied territories", None)]


def test_parse_regions_units_and_spellings():
    df = ge.parse(2026, _data(), UNITS)
    got = {(r.boundary_version, r.region_id): r.population for r in df.itertuples()}
    assert got == {("GEADM2019", "GE11"): 1600, ("GEADM2019", "GE15"): 400, ("GEADM2019", "GE26"): 500,
                   ("GEMUN2019", "GE1511"): 300, ("GEMUN2019", "GE1523"): 100, ("GEMUN2019", "GE2636"): 500, ("GEADM2024", "GE"): 2500}   # GE = published national figure
    assert set(df["year"]) == {2026}


def test_units_must_add_up_to_their_region():
    with pytest.raises(SystemExit):
        ge.parse(2026, _data(batumi=0.301), UNITS)


def test_unit_missing_from_the_table_fails():
    with pytest.raises(SystemExit):
        ge.parse(2026, _data(), {**UNITS, "Khulo": ("GE1535", "GE15")})
