"""Total population of Armenia's marzes (Phase 0c F2): parsing of the Armstat quarterly table."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_armstat_population as am  # noqa: E402

UNITS = {"Yerevan": "AM01", "Aragatsotn": "AM02", "Gegharkunik": "AM05"}
LISTING = ('<a href="./?nid=82&amp;id=2812">Number of  Permanent Population of the Republic of Armenia as of 1 January'
           ' in 2026</a> <a href="./?nid=82&amp;id=2848">Number of Permanent Population of RA as of 1 October in 2026'
           '</a> <a href="./?nid=82&amp;id=2700">Permanent Population Figures as of 1 July in 2025</a>')


def _data(yerevan: float = 1151.4) -> list[tuple[str, object]]:
    return [("The Republic of Armenia", 1506.0), ("c.Yerevan", yerevan), ("Aragatsotn", 136.9),
            ("including:", None), ("t.Ashtarak", 17.9), ("Gegharqunik", 217.7), ("t.Gavar", 18.9)]


def test_newest_release_is_the_latest_quarter():
    url, title = am.newest_release(LISTING)
    assert url.endswith("id=2848") and title.endswith("1 October in 2026")


def test_parse_marzes_in_persons_without_towns():
    df = am.parse(2026, _data(), UNITS)
    assert dict(zip(df["region_id"], df["population"])) == {"AM01": 1151400, "AM02": 136900, "AM05": 217700, "AM": 1506000}  # AM = national figure


def test_units_must_add_up_to_the_national_figure():
    with pytest.raises(SystemExit):
        am.parse(2026, _data(yerevan=1152.4), UNITS)
