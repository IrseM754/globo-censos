"""Total population of Guernsey (Phase 0c F2): newest quarter of the Rolling Electronic Census spreadsheet."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_gov_guernsey_population as gg  # noqa: E402

ROWS = [
    (None, "Count_Census1821", "NoData", "Count_31.09.2016", "Count_30.09.2023", "Count_31.12.2023"),
    ("Total Guernsey", 20339, None, 62000, 64777, 64781),
    ("Births", 155, None, 120, 124, 102),
]


def test_latest_quarter_skips_bad_headers():
    assert gg.latest(ROWS) == ("Count_31.12.2023", dt.date(2023, 12, 31), 64781)
    assert gg.frame(dt.date(2023, 12, 31), 64781).to_dict("records") == [
        {"region_id": "GG-GSY", "level": "island", "boundary_version": "GGISL2021", "year": 2023,
         "population": 64781, "source_id": "guernsey/ecensus_population"}]


def test_missing_row_fails():
    with pytest.raises(SystemExit):
        gg.latest([ROWS[0], ROWS[2]])


def test_headline_and_link():
    text = gg.page_text("<p>The latest information indicates that the population was <b>64,781</b> on 31st December "
                        "2023 and ...</p>")
    assert gg.headline(text) == (dt.date(2023, 12, 31), 64781)
    page = ('<a href="https://www.gov.gg/CHttpHandler.ashx?id=183488&amp;p=0">Bulletin</a>'
            '<a href="https://www.gov.gg/CHttpHandler.ashx?id=183493&amp;p=0">Supplementary Data (Population Up To '
            'December 2023, Employment ...)</a>')
    assert gg.find_link(page)[0] == "https://www.gov.gg/CHttpHandler.ashx?id=183493&p=0"
