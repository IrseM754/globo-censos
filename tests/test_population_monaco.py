"""Total population of Monaco (Phase 0c F2): figure read from the IMSEE census report and page."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_imsee_monaco_population as mc  # noqa: E402


def test_report_sentence_across_lines_and_thin_spaces():
    text = "Au 31 décembre 2025, la Principauté de\nMonaco compte 38 857 résidents, soit 434 personnes de plus"
    assert mc.from_report(text) == (2025, 38857)
    df = mc.frame(2025, 38857)
    assert df.to_dict("records") == [{"region_id": "MC", "level": "country", "boundary_version": "MCADM2017",
                                      "year": 2025, "population": 38857, "source_id": "monaco/imsee_population"}]


def test_page_headline():
    text = mc.page_text("<div><span>Population 2025</span> <b>38 857</b> habitants</div>")
    assert mc.from_page(text) == (2025, 38857)


def test_missing_sentence_fails():
    with pytest.raises(SystemExit):
        mc.from_report("La Principauté de Monaco compte 38 857 habitants")
