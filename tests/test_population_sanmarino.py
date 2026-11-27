"""Total population of San Marino (Phase 0c F2): latest monthly column of the register workbook."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_statistica_sanmarino_population as sm  # noqa: E402


def _cells(other_total: float = 8.0) -> dict[int, dict[int, object]]:
    # yearly 2025 in column 4; months Nov-Dic 2025 (5-6) and Gen-Feb 2026 (7-8)
    return {
        3: {4: 2025.0},
        4: {5: 2025.0, 7: 2026.0},
        5: {5: "Nov", 6: "Dic", 7: "Gen", 8: "Feb"},
        6: {1: "Popolazione con Residenza anagrafica", 2: "Sammarinesi", 3: "M", 8: 50.0},
        7: {3: "Totale", 4: 99.0, 8: 100.0},
        8: {2: "Italiani", 3: "Totale", 8: 20.0},
        9: {2: "Altri", 3: "Totale", 8: 8.0},
        10: {2: "Totale", 3: "Totale", 4: 120.0, 8: 120.0 + other_total},
        11: {1: "Popolazione Soggiornante", 2: "Totale", 3: "Totale", 8: 999.0},
    }


def test_latest_month_resident_total():
    df, month = sm.parse(_cells())
    assert month == 2
    assert df.to_dict("records") == [{"region_id": "SM", "level": "country", "boundary_version": "SMADM2017",
                                      "year": 2026, "population": 128,
                                      "source_id": "san_marino/statistica_population"}]


def test_total_must_equal_the_groups():
    with pytest.raises(SystemExit):
        sm.parse(_cells(other_total=9.0))
