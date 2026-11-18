"""Tests for the Croatian census transform helpers and published-English category labels."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_categories  # noqa: E402
import transform_dzs_croatia as hr  # noqa: E402


def test_split_label_bilingual_and_footnote():
    assert hr.split_label("Hrvati   \nCroats") == ("Hrvati", "Croats")
    assert hr.split_label("Ostali kršćani1)\nOther Christians1)") == ("Ostali kršćani", "Other Christians")
    assert hr.split_label("Total") == ("Total", "Total")


def test_num_dash_is_zero():
    assert hr.num("-") == 0
    assert hr.num(None) == 0
    assert hr.num(17) == 17


def test_norm_county_name():
    assert hr.norm("Zagrebačka županija") == hr.norm("Zagrebačka")
    assert hr.norm("Grad Zagreb") == "grad zagreb"


def test_update_uses_published_english_labels():
    df = pd.DataFrame({
        "source_id": ["hrvatska/dzs_census2021"] * 2,
        "variable": ["ethnicity"] * 2,
        "category": ["Hrvati", "Srbi"],
    })
    cfg: dict = {}
    added = build_categories.update(cfg, df, {"ethnicity": {"Hrvati": "Croats"}})
    entries = {e["original"]: e for e in cfg["hrvatska/dzs_census2021"]["ethnicity"]}
    assert added == 2
    assert entries["Hrvati"] == {"original": "Hrvati", "en": "Croats", "status": "ok"}
    assert entries["Srbi"]["status"] == "needs_review" and entries["Srbi"]["en"] == ""
