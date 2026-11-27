"""Total population of Brcko District (Phase 0c F2): BHAS demography bulletin, estimate table 2005-<year>."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_bhas_brcko_population as brc  # noqa: E402


def bulletin(female: str = "40.482", age_total: str = "79.949") -> str:
    return f"""DEMOGRAFIJA
u Brcko distriktu BiH
2021 - 2025. godina
   PROCJENA BROJA STANOVNIKA 2005-2025.GODINA NA OSNOVU REZULTATA POPISA ........ 8
PROCJENA BROJA STANOVNIKA 2005-2025.GODINA NA OSNOVU REZULTATA POPISA

STANOVNISTVA, DOMACINSTAVA I STANOVA U BIH 2013.GODINE
                 Godina                    Ukupno         Musko   Zensko
                 2005                      83.930         41.785  42.145
                 2024                      80.371         39.666  40.705
                 2025                      79.949         39.467  {female}
PROCJENA BROJA DOMACINSTAVA U BRCKO DISTRIKTU ZA 2021-2025.GODINU
           2025                        79.949                     25.790
STANOVNISTVO PO SKUPINAMA, STAROSTI I SPOLU
                           Procjena na dan 31.12.2025.godine
     {age_total}  39.467  40.482
"""


def test_newest_year_total():
    year, total, first = brc.parse(bulletin())
    assert (year, total, first) == (2025, 79949, 2021)
    assert brc.frame(year, total).to_dict("records") == [
        {"region_id": "BA03", "level": "NUTS2", "boundary_version": "NUTS2024", "year": 2025,
         "population": 79949, "source_id": "bih/bhas_brcko_population"}]


def test_sexes_must_sum_to_total():
    with pytest.raises(SystemExit):
        brc.parse(bulletin(female="40.483"))


def test_age_table_must_repeat_total():
    with pytest.raises(SystemExit):
        brc.parse(bulletin(age_total="79.950"))


def test_candidates_newest_first():
    c = brc.candidates(dt.date(2026, 11, 27))
    assert c[0] == (2026, "https://bhas.gov.ba/data/Publikacije/Bilteni/2027/BRC_07_2026_Y4_1_BS.pdf")
    assert (2025, "https://bhas.gov.ba/data/Publikacije/Bilteni/2026/BRC_07_2025_Y4_1_BS.pdf") in c[:4]
