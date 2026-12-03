"""Spain, Padrón municipal at 1 January 2000 (INE) for the first step of the timeline (QUESTIONS.md Q125)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_spain_padron2000_timeline as es  # noqa: E402
import validate  # noqa: E402


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


@pytest.mark.skipif(not es.have_raw(), reason="run download_ine_spain_padron2000_timeline.py")
def test_spain_padron2000():
    df, labels = es.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2000} and (d["source_id"] == "espana/ine_padron2000_timeline").all()
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth"}
    counts = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size()
    assert counts.xs("NUTS0", level="level").eq(1).all()
    assert counts.xs("NUTS2", level="level").eq(19).all()
    assert counts.xs("NUTS3", level="level").eq(49).all()                   # island provinces stay 'no data'
    # published population of Spain at 1 Jan 2000: 40 499 791 in the series (the tables differ by a few persons)
    total = d[d["region_id"] == "ES"].groupby("variable")["value"].sum()
    assert (total - 40499791).abs().max() <= es.TOLERANCE
    assert _value(d, "ES", "citizenship_country", "Españoles") == 39575911
    assert _value(d, "ES", "citizenship_country", "Marruecos") == 173158
    assert _value(d, "ES", "country_of_birth", "NACIDOS EN ESPAÑA") == 39027333
    assert _value(d, "ES300", "citizenship_country", "Españoles") == 5039673      # Madrid: one row, community = province
    assert _value(d, "ES30", "citizenship_country", "Españoles") == 5039673
    assert _value(d, "ES611", "citizenship_country", "Españoles") == 499272       # Almería
    assert not {c for c in d["category"] if c.startswith("UE(") or c in ("EUROPA", "TOTAL EXTRANJEROS")}
    assert labels["citizenship_country"]["Españoles"] == "Spanish"
    assert labels["country_of_birth"]["NACIDOS EN ESPAÑA"] == "Spain"
    assert labels["country_of_birth"]["Cabo Verde"] == "Cape Verde"
