"""Total population of Gibraltar (Phase 0c F2): census 2022 count, cross-checked with the key indicators page."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_gibraltar_population as gi  # noqa: E402


def test_report_sentence_across_lines():
    text = ("On Census Day, 14 November 2022 the usually-resident population of Gibraltar was recorded as 37,936,\n"
            "an increase of 5,742")
    assert gi.from_report(text) == (2022, 37936)
    assert gi.frame(2022, 37936).to_dict("records") == [
        {"region_id": "GI", "level": "country", "boundary_version": "GIADM2021", "year": 2022,
         "population": 37936, "source_id": "gibraltar/census2022"}]


def test_key_indicators_row():
    raw = ('<tr><th scope="row">Population</th>\n<td>37,936</td></tr><tr><th scope="row">Currency</th>'
           "<td>Pound Sterling</td></tr>")
    assert gi.from_page(gi.page_text(raw)) == 37936


def test_missing_sentence_fails():
    with pytest.raises(SystemExit):
        gi.from_report("The population of Gibraltar was 37,936")
