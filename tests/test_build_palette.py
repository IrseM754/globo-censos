"""Tests for pipeline/build_palette.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_palette as bp  # noqa: E402

CFG = {
    "lightness_spread": 0.3,
    "residual": ["no data", "Unknown"],
    "families": {"eu": {"color": "#3f6fb5", "label": "Europe"}},
    "modes": {"culture__cob": {"sources": ["s/a"], "rules": [["Home", "#d9c9a3"], ["Spain|France", "eu"]]}},
}
CATS = {"s/a": {"cob": [{"original": c} for c in ("Home", "Spain", "France", "Unknown")]}}


def test_rules_families_and_residual():
    out, errors = bp.build(CFG, CATS)
    assert errors == []
    m = out["modes"]["culture__cob"]
    assert m["colors"]["Home"] == "#d9c9a3"
    assert m["residual"] == ["Unknown"]
    assert m["family"] == {"France": "eu", "Spain": "eu"}
    assert m["colors"]["France"] != m["colors"]["Spain"]


def test_unmatched_category_is_an_error():
    cats = {"s/a": {"cob": [{"original": "Narnia"}]}}
    _, errors = bp.build(CFG, cats)
    assert errors and "Narnia" in errors[0]


def test_shade_clamps_lightness():
    assert bp.shade("#ffffff", 0.5) == bp.shade("#ffffff", 0.9)


def test_repository_palette_builds_without_errors():
    import yaml
    cfg = yaml.safe_load(bp.PALETTE_FILE.read_text(encoding="utf-8"))
    cats = yaml.safe_load(bp.CATEGORIES_FILE.read_text(encoding="utf-8"))
    _, errors = bp.build(cfg, cats)
    assert errors == []
