"""Armenia 2022 census (Armstat) by marz and the first-level geometry (Government of Armenia via OCHA COD-AB)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import download_armstat_armenia as da  # noqa: E402
import transform_armstat_armenia as ta  # noqa: E402
import transform_boundaries_armenia_marzes as tb  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "armenia_armstat_census2022.csv"
CATALOG = schema.BOUNDARIES_DIR / "AMADM2023.regions.csv"

T51 = [
    ("Աղյուսակ 5.1", None, None),
    ("Ազգային կազմը", "Ընդամենը", "Տ ա ր ի ք ը"),
    (None, None, "0 - 9"),
    ("Լոռու մարզ", 100, 10),
    ("Հայ", 90, 9),
    ("Այլ", 10, 1),
    ("Ք ա ղ ա ք", 40, 4),
    ("Հայ", 40, 4),
]
T55 = [
    ("Ազգային կազմը", "Ընդամենը", "Կ ր ո ն ա կ ա ն", None, None, "Չունեն կրոնական դավանանք",
     "Հրաժարվել են պատասխանել"),
    (None, "Բնակչություն", "Ունեն կրոնական դավանանք", "Հայ առաքելական", "Ավետարանա-կան", None, None),
    ("Լոռու մարզ", 100, 90, 85, 5, 7, 3),
    ("Հայ", 95, 88, 84, 4, 5, 2),
]


def test_ethnicity():
    unit, total, items = ta.ethnicity(T51)
    assert unit == "Լոռու մարզ" and total == 100
    assert items == [("Հայ", 90.0), ("Այլ", 10.0)]  # stops at the urban block
    with pytest.raises(ValueError):
        ta.ethnicity(T51[:5])  # categories do not add up


def test_religion():
    unit, total, items = ta.religion(T55)
    assert total == 100
    # line-break hyphen removed; subtotal column left out; no belief and refused appended
    assert items == [("Հայ առաքելական", 85.0), ("Ավետարանական", 5.0), (ta.NO_BELIEF, 7.0), (ta.REFUSED, 3.0)]
    bad = [T55[0], T55[1], ("Լոռու մարզ", 100, 91, 85, 5, 6, 3)]
    with pytest.raises(ValueError):
        ta.religion(bad)  # groups do not add up to the "has a religious belief" subtotal


def test_units():
    assert set(da.MARZ_PAGES.values()) == set(tb.UNITS.values()) and len(tb.UNITS) == 11


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_armstat_armenia.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    # The national tables -> "AM" on the whole-country polygon AMADM2024 (Countries level), as published.
    am = df[df["region_id"] == tb.COUNTRY_ID]
    assert set(am["level"]) == {"NUTS0"} and set(am["boundary_version"]) == {tb.COUNTRY_VERSION}
    assert am.groupby("variable")["value"].sum().eq(2932731).all() and am["variable"].nunique() == 4
    assert am.set_index(["variable", "category"]).loc[("ethnicity", "Եզդի"), "value"] == 31079
    assert not am["category"].isin([ta.BIRTH_RA, ta.BIRTH_ABROAD]).any()
    df = df[df["region_id"] != tb.COUNTRY_ID]
    assert set(df["region_id"]) == set(cat["region_id"])
    assert set(zip(df["layer"], df["variable"])) == {("culture", "ethnicity"), ("religion", "religion"),
                                                     ("culture", "place_of_birth"), ("culture", "citizenship_country")}
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(zip(nd["region_id"], nd["variable"])) == {("AM02", "citizenship_country")}   # Aragatsotn: no table
    df = df[df["category"] != schema.NO_DATA_CATEGORY]
    totals = df.groupby(["region_id", "variable"])["value"].sum().unstack()
    # every mode adds up to the same permanent population of each unit, and to Armenia's 2 932 731
    assert (totals["ethnicity"] == totals["religion"]).all()
    assert (totals["ethnicity"] == totals["place_of_birth"]).all()
    cit = totals["citizenship_country"].dropna()
    assert (cit == totals.loc[cit.index, "ethnicity"]).all() and len(cit) == 10
    assert totals["ethnicity"].sum() == 2932731
    assert (df.groupby(["region_id", "variable"])["share"].sum() - 1).abs().max() < 1e-9
    # the published subtotals never appear as categories
    assert not df["category"].isin([ta.BIRTH_RA, ta.BIRTH_ABROAD]).any()


T63 = [
    ("Աղյուսակ 6.3 Բնակչությունն ըստ ծննդավայրի", None),
    ("Լոռու մարզ", 100),
    (ta.BIRTH_RA, 80),
    *[(f"marz {i}", 70 if i == 0 else 1) for i in range(11)],
    ("Ծննդավայրը` Լեռնային Ղարաբաղի հանրապետություն", 5),
    (ta.BIRTH_ABROAD, 15),
    ("Ռուսաստան", 10),
    ("Այլ", 3),
]
T62 = [
    ("Լոռու մարզի բնակչությունն ըստ քաղաքացիության երկրի", 100),
    ("Հայաստան", 95),
    ("Ռուսաստան", 4),
    ("Ծննդյան օրվանից տվյալ բնակավայրում անընդհատ բնակվող բնակչություն", 50),
    ("Հայաստան", 50),
]


def test_birthplace():
    unit, total, items = ta.birthplace(T63)
    assert unit == "Լոռու մարզ" and total == 100
    assert [r for r, *_ in items].count("ra") == 11 and items[11][0] == "karabakh"
    # the listed countries add up to 13 of the published 15: the difference is the "Not published" residual
    assert items[-1] == ("abroad", ta.NOT_PUBLISHED_ABROAD, 2)
    with pytest.raises(ValueError):
        ta.birthplace(T63[:3] + T63[4:])   # a marz missing: unexpected layout


def test_citizenship():
    unit, total, items = ta.citizenship(T62)
    assert total == 100
    # stops at the next block; 1 person short of the total -> "Not published"
    assert items == [("Հայաստան", 95), ("Ռուսաստան", 4), (ta.NOT_PUBLISHED_CITIZENSHIP, 1)]
