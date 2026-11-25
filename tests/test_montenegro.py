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


def test_foreign_by_country_nested_into_citizenship():
    nan = None
    cg = pd.DataFrame([
        ["t", nan, nan, nan, nan, nan, nan, nan, nan],
        ["Opštine", "Ukupno", "u %", "Državljanstvo", nan, nan, nan, nan, nan],
        [nan, nan, nan, "Srbije", "%", "Ostalih država", "%", "Bez odgovora", "%"],
        ["Crna Gora", 7, 100, 4, 57, 2, 29, 1, 14],
    ])
    en = pd.DataFrame([
        ["t", nan, nan, nan, nan, nan, nan, nan, nan],
        ["Municipalities", "Total", "in %", "Citizenship of", nan, nan, nan, nan, nan],
        [nan, nan, nan, "Serbia", "%", "Other countries", "%", "No response", "%"],
        ["Montenegro", 7, 100, 4, 57, 2, 29, 1, 14],
    ])
    labels: dict = {"citizenship": {"Državljanstvo Crne Gore": "Citizenship of Montenegro",
                                    "Bez odgovora": "No response"}}
    ftotal, foreign = me.foreign_by_country(cg, en, labels)
    assert ftotal == 7
    assert foreign == {"Državljanstvo Srbije": 4, "Državljanstvo Ostalih država": 2,
                       "Državljanstvo strane države – bez odgovora": 1}
    cit = {"Državljanstvo Crne Gore": 90, me.FOREIGN: 7, "Bez odgovora": 3}
    total, vals = me.nest_foreign(100, cit, ftotal, foreign, labels)
    assert total == 100 and sum(vals.values()) == 100 and me.FOREIGN not in vals
    assert labels["citizenship_country"]["Državljanstvo Srbije"] == "Citizenship of Serbia"
    assert labels["citizenship_country"]["Bez odgovora"] == "No response"
    try:
        me.nest_foreign(100, {**cit, me.FOREIGN: 8}, ftotal, foreign, labels)
    except ValueError:
        pass
    else:
        raise AssertionError("mismatched Table 4 total must fail")
