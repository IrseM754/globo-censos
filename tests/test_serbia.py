"""Tests for the Serbian census transform helpers (label splitting, name matching)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_rzs_serbia as rs  # noqa: E402


def test_split_label_newline_and_space():
    assert rs.split_label("  Срби\n  Serbs") == ("Срби", "Serbs")
    assert rs.split_label("Влашки Vlach language") == ("Влашки", "Vlach language")
    assert rs.split_label("Нису \nверници\n(атеисти)\nNot believers (atheists) ") == (
        "Нису верници (атеисти)", "Not believers (atheists)")
    assert rs.split_label("Хришћанска / Christian ") == ("Хришћанска", "Christian")


def test_split_label_fixes_latin_lookalikes_and_artefacts():
    # 'A' (Latin) in a Cyrillic word, as published in the ethnicity header
    assert rs.split_label("  Aлбанци\n  Albanians") == ("Албанци", "Albanians")
    assert rs.split_label("Остале \nвероисповести\nOtherreligions")[1] == "Other religions"
    assert rs.split_label("Остали језици\nOther langu-ages")[1] == "Other languages"


def test_norm_area_names():
    assert rs.norm("Београдска област \n(Град Београд)") == rs.norm("Београдска област")
    assert rs.norm("Севернобанатска \nобласт") == rs.norm("Севернобанатска област")
    assert rs.norm("Регион Шумадије и \nЗападне Србије") == rs.norm("Регион Шумадије и Западне Србије")


def test_num_dash_is_zero():
    assert rs.num("-") == 0
    assert rs.num(float("nan")) == 0
    assert rs.num(12.0) == 12


def test_region_codes_cover_serbia():
    codes = rs.region_codes()
    ids = {v[0] for v in codes.values()}
    assert "RS" in ids and "RS11" in ids and "RS110" in ids
    assert len(ids) == 1 + 4 + 25
