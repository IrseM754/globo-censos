"""Total population of Sark (Phase 0c F2): figure read from the 2022 Sark Census report."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_sark_census2022_population as sark  # noqa: E402


def test_report_sentence_across_lines():
    text = "Total population\n\nThe total resident population of Sark on 27 April 2022\nwas 562.\n\nThis figure:"
    assert sark.from_report(text) == (27, 2022, 562)
    assert sark.frame(2022, 562).to_dict("records") == [
        {"region_id": "GG-SRK", "level": "island", "boundary_version": "GGISL2021", "year": 2022,
         "population": 562, "source_id": "guernsey/sark_census2022"}]


def test_historical_table_is_not_taken():
    with pytest.raises(SystemExit):
        sark.from_report("Table 1: Total resident population of Sark as recorded by the official census 2022 562")
