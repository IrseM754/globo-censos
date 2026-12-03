"""Moldova 2024 census (BNS, RPL 2024) and the first-level geometry (geoBoundaries MDA ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_bns_moldova_rpl2024 as tm  # noqa: E402
import transform_boundaries_moldova_raions as tb  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "moldova_bns_rpl2024.csv"
CATALOG = schema.BOUNDARIES_DIR / "MDRAI2020.regions.csv"


def test_cells():
    assert tm.num(12) == 12 and tm.num(12.0) == 12 and tm.num("-") == 0 and tm.num(" - ") == 0
    for bad in ("x", 1.5, None):
        with pytest.raises(ValueError):
            tm.num(bad)


def test_clean_labels():
    assert tm.clean("  Moldoveni") == "Moldoveni"
    assert tm.clean("Limba maternă declarată3") == "Limba maternă declarată"
    assert tm.clean("Staroveri (Ortodoxă Rusă de rit vechi)") == "Staroveri (Ortodoxă Rusă de rit vechi)"


def test_units():
    assert len(tb.BNS_NAMES) == 37 and tb.NOT_ENUMERATED <= set(tb.BNS_NAMES)
    assert set(tm.NAME_FIXES.values()) <= set(tb.BNS_NAMES.values())


def test_analytical_language_sum_not_used():
    for _, _, _, _, _, cats, _ in tm.SHEETS:
        assert all("sau" not in ro for _, ro, _ in cats)


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_bns_moldova_rpl2024.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    assert (df["year"] == 2024).all()
    modes = {("culture", "ethnicity"), ("language", "mother_tongue"),
             ("language", "language_usually_spoken"), ("religion", "religion")}
    assert set(zip(df["layer"], df["variable"])) == modes
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 2 * len(modes)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (data["value"] == data["value"].round()).all()
    totals = data.groupby("variable")["value"].sum()
    # national totals of the BNS sheets (usually resident population; language usually spoken: aged 3+)
    assert totals["ethnicity"] == totals["mother_tongue"] == totals["religion"] == 2409207
    assert totals["language_usually_spoken"] == 2332314
    assert "Moldovenească sau Română" not in set(data["category"])


COUNTRY = schema.PROCESSED_DIR / "moldova_bns_rpl2024_country.csv"


@pytest.mark.skipif(not COUNTRY.is_file(), reason="run pipeline/transform_bns_moldova_rpl2024.py")
def test_country_rows():
    """The published "Total" rows -> "MD" on MDADM2024 (Countries level); Bender and the Left Bank "no data"."""
    df = schema.coerce(schema.read_table(COUNTRY))
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{tb.COUNTRY_VERSION}.regions.csv", dtype=str)
    assert set(df["level"]) == {"NUTS0"} and set(df["boundary_version"]) == {tb.COUNTRY_VERSION}
    assert set(df["region_id"]) == set(cat["region_id"]) == {"MD"} | tb.NOT_ENUMERATED
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 8
    md = df[df["region_id"] == "MD"]
    totals = md.groupby("variable")["value"].sum()
    assert totals["ethnicity"] == totals["religion"] == 2409207 and totals["language_usually_spoken"] == 2332314
    raions = schema.coerce(schema.read_table(PROCESSED))
    raions = raions[raions["category"] != schema.NO_DATA_CATEGORY]
    m = md.set_index(["variable", "category"])["value"]
    assert m.equals(raions.groupby(["variable", "category"])["value"].sum().reindex(m.index))
