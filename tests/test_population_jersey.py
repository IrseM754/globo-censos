"""Total population of Jersey (Phase 0c F2): figure read from the Statistics Jersey yearly report page."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_statsjersey_population as je  # noqa: E402

PAGE = ("<h2>Main points</h2><p>The population at the end of 2025 is provisionally estimated to be "
        "<strong>104,490</strong>, essentially the same as the end of 2024.</p>"
        "<script>var x = 'The population at the end of 2025 was 1';</script>"
        "<li>The population at the end of 2025 was 104,490, similar to the end of 2024</li>")


def test_parse_estimate_and_main_point():
    assert je.parse(PAGE) == (2025, 104490)
    assert je.frame(2025, 104490).to_dict("records") == [
        {"region_id": "JE", "level": "country", "boundary_version": "JENE511", "year": 2025, "population": 104490,
         "source_id": "jersey/statsjersey_population"}]


def test_disagreeing_main_point_fails():
    with pytest.raises(SystemExit):
        je.parse(PAGE.replace("was 104,490", "was 104,500"))


def test_missing_sentence_fails():
    with pytest.raises(SystemExit):
        je.parse("<p>Jersey has about 104,490 residents.</p>")
