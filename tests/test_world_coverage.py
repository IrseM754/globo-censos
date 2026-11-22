"""World background classes of the single Mercator map (Phase 0b, R4; config/world_coverage.yaml)."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from build_dev_geojson import WORLD_COVERAGE, coverage_class, drawn_iso2  # noqa: E402

CFG = yaml.safe_load(WORLD_COVERAGE.read_text(encoding="utf-8"))
DRAWN = drawn_iso2(CFG)


def test_drawn_countries_come_from_nuts_and_north_america():
    for iso2 in ("US", "CA", "GB", "GR", "DE", "UA", "TR", "XK"):
        assert iso2 in DRAWN, iso2
    assert "EL" not in DRAWN and "UK" not in DRAWN  # Eurostat codes mapped to ISO


def test_classes():
    c = lambda adm0, iso2, cont: coverage_class(adm0, iso2, cont, CFG, DRAWN)  # noqa: E731
    assert c("DEU", "DE", "Europe") == "drawn"
    assert c("USA", "US", "North America") == "drawn"
    assert c("MEX", "MX", "North America") == "not_covered"
    assert c("BLR", "BY", "Europe") == "no_data"
    assert c("GRL", "GL", "North America") == "no_data"
    assert c("GEO", "GE", "Asia") == "no_data"
    assert c("ARM", "AM", "Asia") == "no_data"
    # CLAUDE.md: Vatican, Azerbaijan, Kazakhstan are outside; Russia/Turkey wait for R5.
    for adm0, iso2, cont in [("VAT", "VA", "Europe"), ("AZE", "AZ", "Asia"), ("KAZ", "KZ", "Asia"),
                             ("RUS", "RU", "Europe"), ("TUR", "TR", "Asia")]:
        assert c(adm0, iso2, cont) == "not_covered", adm0
