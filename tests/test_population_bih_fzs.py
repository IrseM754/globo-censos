"""Total population of the Federation of BiH (Phase 0c F2): FZS first release 14.2.1, table 1."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_fzs_fbih_population as fzs  # noqa: E402

CANTONS = [258395.0, 38903.0, 427982.0, 348073.0, 21240.0, 242425.0, 210338.0, 92560.0, 422099.0, 76106.0]


def rows(total: float) -> list[list]:
    return [[], ["1. Procjena ...\n    Estimate of the total population ..., 2013 - 2025, as on June 30"],
            ["Teritorija / Area", "Godina /Year"], ["", "", "", 2021.0, 2022.0, 2023.0, 2024.0, 2025.0],
            ["", "", "Federacija BiH/Federation of BiH", 1.0, 1.0, 1.0, 1.0, total]] + \
        [["", "", f"Kanton {i}", 1.0, 1.0, 1.0, 1.0, v] for i, v in enumerate(CANTONS)]


def test_newest_year_and_canton_check():
    year, total, cantons = fzs.table1(rows(2138121.0))
    assert (year, total, len(cantons)) == (2025, 2138121, 10)
    assert fzs.frame(year, total).to_dict("records") == [
        {"region_id": "BA01", "level": "NUTS2", "boundary_version": "NUTS2024", "year": 2025,
         "population": 2138121, "source_id": "bih/fzs_population"}]


def test_cantons_must_sum_to_total():
    with pytest.raises(SystemExit):
        fzs.table1(rows(2138122.0))


def test_newest_xls_of_release_title():
    media = [{"date": "2025-08-29T08:17:00", "title": {"rendered": "14.2.1"}, "source_url": "u/2025/08/14.2.1.xls"},
             {"date": "2026-08-31T12:39:00", "title": {"rendered": "14.2.1"}, "source_url": "u/2026/08/14.2.1.pdf"},
             {"date": "2026-08-31T12:39:00", "title": {"rendered": "14.2.1"}, "source_url": "u/2026/08/14.2.1.xls"},
             {"date": "2026-09-01T00:00:00", "title": {"rendered": "14.2.10"}, "source_url": "u/2026/09/x.xls"}]
    assert fzs.newest_xls(media) == ("u/2026/08/14.2.1.xls", "2026-08-31")
