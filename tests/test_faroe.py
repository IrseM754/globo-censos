"""Faroe Islands census 2011 by place of usual residence (Hagstova Føroya) and the OSM sýslur geometry."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_faroe_regions as tb  # noqa: E402
import transform_hagstova_faroe as tf  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "faroe_hagstova_census2011.csv"
CATALOG = schema.BOUNDARIES_DIR / "FOSYS2026.regions.csv"


def _dataset(values: list[float | None]) -> dict:
    cats = ["SUM (country of birth)", "Faroe Islands", "Denmark"]
    places = ["SUM (place of usual residence)", "N-streymoy", "S-streymoy"]
    return {"label": "x", "id": ["country of birth", "place of usual residence"], "size": [3, 3],
            "dimension": {"country of birth": {"category": {"index": {f"c{i}": i for i in range(3)},
                                                            "label": {f"c{i}": c for i, c in enumerate(cats)}}},
                          "place of usual residence": {"category": {"index": [f"p{i}" for i in range(3)],
                                                                    "label": {f"p{i}": p for i, p in enumerate(places)}}}},
            "value": values}


def test_cells_reads_category_major_order_and_suppression():
    total, data = tf.cells(_dataset([30, 10, 20, 25, 9, 16, None, 1, None]))
    assert total == "SUM (country of birth)"
    assert data["N-streymoy"] == {"SUM (country of birth)": 10, "Faroe Islands": 9, "Denmark": 1}
    assert data["S-streymoy"]["Denmark"] is None


def test_units_cover_the_geometry():
    assert set(tf.UNITS.values()) == {code for code, _, _ in tb.UNITS.values()}
    assert [p for p, rid in tf.UNITS.items() if rid == "FO-ST"] == ["N-streymoy", "S-streymoy"]


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_hagstova_faroe.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    country, df = df[df["level"] == "NUTS0"], df[df["level"] != "NUTS0"]
    # the Faroe Islands as a whole: the published whole-country row of each table
    assert set(country["region_id"]) == {"FO"} and set(country["boundary_version"]) == {"FOADM2026"}
    assert set(country["variable"]) == set(df["variable"])
    whole = country[country["variable"] != "religion"].groupby("variable")["value"].sum()
    assert whole.eq(48346).all()
    assert ((country.groupby("variable")["share"].sum() - 1).abs() < 1e-9).all()
    assert set(df["region_id"]) == set(cat["region_id"])
    assert set(zip(df["layer"], df["variable"])) == {("culture", "country_of_birth"),
                                                     ("culture", "citizenship_country"),
                                                     ("language", "first_language"),
                                                     ("religion", "religion")}
    shares = df.groupby(["region_id", "variable"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
    rel = df[df["variable"] == "religion"]
    # Q51 = A: MT321 (aged 15+) over the sum of its published categories; national sum of the regional cells
    assert rel["value"].sum() < 37965 + 200 and set(rel["category"]) >= {"Christianity", "No religous belief"}
    assert not ({"Total number of persons", "Responses"} & set(rel["category"]))
    pops = df[df["variable"] != "religion"].groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (pops.nunique(axis=1) == 1).all()          # the three tables describe the same populations
    assert pops["country_of_birth"].sum() == 48346    # census 2011 population of the Faroe Islands
