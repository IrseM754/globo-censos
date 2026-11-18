"""Tests for the Montenegrin census transform helpers."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import transform_monstat_montenegro as me  # noqa: E402


def test_num_dash_and_nbsp():
    assert me.num("-") == 0
    assert me.num("-\xa0") == 0
    assert me.num(17) == 17


def test_rows_table_skips_of_which_subrows():
    cg = pd.DataFrame([["Ukupno", 10], ["Regionalna pripadnost", 4], ["    od toga Bokelji", 3],
                       ["Ostalo", 6], [None, None]])
    en = pd.DataFrame([["Total", 10], ["Regional affiliation ", 4], ["  of which Bokelji ", 3],
                       ["Other ", 6], [None, None]])
    labels: dict = {}
    total, vals = me.rows_table(cg, en, "ethnicity", labels)
    assert total == 10 and vals == {"Regionalna pripadnost": 4, "Ostalo": 6}
    assert labels["ethnicity"]["Regionalna pripadnost"] == "Regional affiliation"


def test_columns_table_prefixes_group_label():
    nan = None
    cg = pd.DataFrame([
        ["t", nan, nan, nan, nan, nan, nan, nan, nan],
        ["Opštine", "Ukupno", "u %", "Hrišćanstvo", nan, nan, nan, "Islamska", "u %"],
        [nan, nan, nan, "Pravoslavna", "u %", "Katolička", "u %", nan, nan],
        ["Crna Gora", 10, 100, 6, 60, 1, 10, 3, 30],
    ])
    en = pd.DataFrame([
        ["t", nan, nan, nan, nan, nan, nan, nan, nan],
        ["Municipalities", "Total", "in %", "Christianity", nan, nan, nan, "Islam", "in %"],
        [nan, nan, nan, "Ortodox ", "in %", "Catholics ", "in %", nan, nan],
        ["Montenegro", 10, 100, 6, 60, 1, 10, 3, 30],
    ])
    labels: dict = {}
    total, vals = me.columns_table(cg, en, "religion", labels, sub_row=2)
    assert total == 10
    assert vals == {"Hrišćanstvo, Pravoslavna": 6, "Hrišćanstvo, Katolička": 1, "Islamska": 3}
    assert labels["religion"]["Hrišćanstvo, Pravoslavna"] == "Christianity, Orthodox"
