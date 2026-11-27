"""Total population of Republika Srpska (Phase 0c F2): RZS RS mid-year estimate, sheet Tabela_1."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_rzs_rs_population as rs  # noqa: E402


def rows(female: int) -> list[tuple]:
    return [("2013-2025",), ("1. VI 2026. Број/No. 185/26",), (),
            ("1. ПРОЦЈЕНЕ СТАНОВНИШТВА,  ПРЕМА ПОЛУ - СРЕДИНОМ ГОДИНЕ, РЕПУБЛИКА СРПСКА",),
            ("    POPULATION ESTIMATES, BY SEX - MID-YEAR, REPUBLIKA SRPSKA",),
            ("Пол", 2023, 2024, 2025, 2021, 2022, "Sex "),
            ("УКУПНО", 1114819, 1110496, 1105469, 1, 1, "TOTAL"),
            ("Мушки", 548577, 546449, 543981, 1, 1, "Male "),
            ("Женски", 566242, 564047, female, 1, 1, "Female")]


def test_newest_year_total():
    year, total = rs.table1(rows(561488))
    assert (year, total) == (2025, 1105469)
    assert rs.frame(year, total).to_dict("records") == [
        {"region_id": "BA02", "level": "NUTS2", "boundary_version": "NUTS2024", "year": 2025,
         "population": 1105469, "source_id": "bih/rzs_rs_population"}]


def test_sexes_must_sum_to_total():
    with pytest.raises(SystemExit):
        rs.table1(rows(561489))


def test_newest_edition_folder():
    listing = '<a href="1996-2016/">x</a><a href="2013-2024/">x</a><a href="2013-2025/">x</a><a href="2013_2016/">'
    assert rs.newest_edition(listing) == ("2013-2025", 2025)
