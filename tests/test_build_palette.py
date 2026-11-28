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


def test_search_rules_use_english_name_nested_rules_and_national_key():
    cfg = {
        "residual": ["no data"],
        "families": {"w": {"color": "#c8372d", "label": "West Slavic"},
                     "s": {"color": "#a03070", "label": "South Slavic"}},
        "modes": {"culture__ethnicity__national": {
            "sources": ["s/a"], "match": "search", "residual": [["Not declared"]],
            "rules": [[[r"\bPol(e|es|ish)\b", "w"]], ["Serb", "s"]]}},
    }
    cats = {"s/a": {"ethnicity": [
        {"original": "polska", "en": "Polish"},
        {"original": "Srbi", "en": "Serbs"},
        {"original": "nie wskazano", "en": "Not declared"},
    ]}}
    out, errors = bp.build(cfg, cats)
    assert errors == []
    m = out["modes"]["culture__ethnicity__national"]
    assert m["family"] == {"polska": "w", "Srbi": "s"}
    assert m["residual"] == ["nie wskazano"]


def test_rules_ignore_census_language_when_english_exists():
    # "slovenská" (Slovak, in Slovak) must not hit a South Slavic "Sloven" stem.
    cfg = {"families": {"w": {"color": "#c8372d", "label": "W"}, "s": {"color": "#a03070", "label": "S"}},
           "modes": {"culture__ethnicity": {"sources": ["s/a"], "match": "search",
                                            "rules": [["Sloven", "s"], ["Slovak", "w"]]}}}
    cats = {"s/a": {"ethnicity": [{"original": "slovenská", "en": "Slovak"}]}}
    out, errors = bp.build(cfg, cats)
    assert errors == [] and out["modes"]["culture__ethnicity"]["family"] == {"slovenská": "w"}


def test_home_category_keeps_a_colour_for_where_it_is_abroad():
    cfg = {
        "lightness_spread": 0.3,
        "families": {"home": {"color": "#d9c9a3", "label": "Home"}, "eu": {"color": "#3f6fb5", "label": "Europe"}},
        "modes": {"culture__cob": {"sources": ["s/a"], "rules": [["Estonia|Home", "home"], ["Estonia|Spain|France", "eu"]]}},
    }
    cats = {"s/a": {"cob": [{"original": c} for c in ("Home", "Estonia", "Spain", "France")]}}
    out, errors = bp.build(cfg, cats)
    assert errors == []
    m = out["modes"]["culture__cob"]
    assert m["family"]["Estonia"] == "home"
    assert m["abroad_family"] == {"Estonia": "eu"}   # "Home" matches no later family: no abroad colour
    assert m["abroad_colors"]["Estonia"] not in (m["colors"]["Spain"], m["colors"]["France"])
    # Modes without home categories carry no abroad keys
    assert "abroad_colors" not in bp.build(CFG, CATS)[0]["modes"]["culture__cob"]
