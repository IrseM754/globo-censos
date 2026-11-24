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
    assert c("BLR", "BY", "Europe") == "drawn"  # Belstat 2019 oblasts (Europe level ADM1)
    assert c("UKR", "UA", "Europe") == "drawn"  # Ukrstat 2001 oblasts (Europe level ADM1)
    assert c("MDA", "MD", "Europe") == "drawn"  # BNS 2014 raioane (Europe level ADM1)
    assert c("GRL", "GL", "North America") == "drawn"  # Statistics Greenland municipalities (Europe level ADM1)
    assert c("GEO", "GE", "Asia") == "drawn"  # Geostat 2014 regions (Europe level ADM1)
    assert c("ARM", "AM", "Asia") == "drawn"  # Armstat 2022 marzes (Europe level ADM1)
    # CLAUDE.md: Vatican, Azerbaijan, Kazakhstan are outside; Russia/Turkey wait for R5.
    for adm0, iso2, cont in [("VAT", "VA", "Europe"), ("AZE", "AZ", "Asia"), ("KAZ", "KZ", "Asia"),
                             ("RUS", "RU", "Europe"), ("TUR", "TR", "Asia")]:
        assert c(adm0, iso2, cont) == "not_covered", adm0


def test_turkey_only_thrace_and_istanbul_without_figures():
    import pandas as pd

    from build_dev_geojson import apply_nuts_partial, nuts_partial

    def feat(rid):
        return {"properties": {"region_id": rid, "country": rid[:2]}}

    feats = [feat(r) for r in ("TR", "TR21", "TR211", "TR212", "TR213", "TR100", "TR310", "TR42", "EL301")]
    data = pd.DataFrame({"region_id": ["TR211", "TR100", "EL301"], "category": ["x", "y", "z"]})
    kept, data = apply_nuts_partial(feats, data, nuts_partial())
    assert [f["properties"]["region_id"] for f in kept] == ["TR21", "TR211", "TR212", "TR213", "TR100", "EL301"]
    assert list(data["region_id"]) == ["TR211", "EL301"]  # Istanbul: never province-wide figures
