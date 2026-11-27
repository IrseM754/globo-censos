"""Total population of Alderney (Phase 0c F2): newest row of the Alderney Electronic Census supplementary data."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_alderney_ecensus_population as ald  # noqa: E402

ROWS = [
    ("Total Alderney Population", None),
    ("Census_2001", 2294),
    (None, None, None, "Year ending"),
    ("Date", "Total Alderney Population", None, "Date", "Births"),
    (dt.datetime(2022, 3, 31), 2132, None, dt.datetime(2022, 3, 31), 17),
    (dt.datetime(2023, 3, 31), 2167, None, dt.datetime(2023, 3, 31), 10),
]


def test_newest_dated_row_not_census_rows():
    day, total = ald.latest(ROWS)
    assert (day, total) == (dt.date(2023, 3, 31), 2167)
    assert ald.frame(day, total).to_dict("records") == [
        {"region_id": "GG-ALD", "level": "island", "boundary_version": "GGISL2021", "year": 2023,
         "population": 2167, "source_id": "guernsey/alderney_ecensus_population"}]


def test_headline_with_nbsp_and_curly_apostrophe():
    raw = "<p>At the end of March&nbsp;2023, Alderney’s population was 2,167.</p>"
    assert ald.headline(ald.page_text(raw)) == (3, 2023, 2167)


def test_missing_header_stops():
    with pytest.raises(SystemExit):
        ald.latest([("Census_2001", 2294)])
