"""Cyprus 2021 census (CYSTAT) by district and the derived district geometry (CYDIST2021)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_cyprus_districts as tb  # noqa: E402
import transform_cystat_cyprus as tc  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "cyprus_cystat_census2021.csv"
CATALOG = schema.BOUNDARIES_DIR / "CYDIST2021.regions.csv"


def _dataset(values):
    """Tiny JSON-stat 2 dataset: SEX (Total, Males) x CAT (total, a, b) x DISTRICT (Total, Pafos)."""
    def dim(labels):
        return {"category": {"index": {str(i): i for i in range(len(labels))},
                             "label": {str(i): lab for i, lab in enumerate(labels)}}}
    return {"id": ["SEX", "CAT", "DISTRICT"], "size": [2, 3, 2],
            "dimension": {"SEX": dim(["Total", "Males"]), "CAT": dim(["TOTAL", "CYPRUS", "NOT STATED"]),
                          "DISTRICT": dim(["Total", "Pafos"])},
            "value": values}


def test_table_takes_the_totals_of_the_other_dimensions():
    vals = [10, 10, 7, 7, 3, 3] + [5, 5, 4, 4, 1, 1]
    districts, cats, cells = tc.table(_dataset(vals), "CAT")
    assert districts[1] == ("1", "Pafos") and cats[2] == ("2", "NOT STATED")
    assert cells["1", "1"] == 7 and cells["0", "0"] == 10


def test_labels():
    assert tc.is_subtotal("OTHER EUROPEAN UNION COUNTRIES - TOTAL") and tc.is_subtotal("TOTAL POPULATION")
    assert not tc.is_subtotal("Other Countries")
    assert tc.display("NOT STATED") == "Not stated" and tc.display("CYPRIOTS *") == "Cypriots"
    assert tc.display("China (including Hong Kong)") == "China (including Hong Kong)"


@pytest.mark.skipif(not tb.HIERARCHY.is_file(), reason="run pipeline/download_cystat_cyprus.py")
def test_hierarchy():
    h = tb.hierarchy()
    assert {k: v["name"] for k, v in h.items()} == {
        "1": "Lefkosia", "3": "Ammochostos", "4": "Larnaka", "5": "Lemesos", "6": "Pafos"}
    assert all(c[0] == d for d, v in h.items() for c in v["communities"])


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_cystat_cyprus.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    country, df = df[df["level"] == "NUTS0"], df[df["level"] != "NUTS0"]
    country = country[country["category"] != schema.NO_DATA_CATEGORY]
    # Cyprus as a whole: the published "Total" row of the district dimension
    assert set(country["region_id"]) == {"CY"}
    assert country.groupby("variable")["value"].sum().eq(923381).all()
    # religion: published for the whole country only (table 1891632E)
    assert set(country["variable"]) == {"country_of_birth", "citizenship_country", "main_language", "religion"}
    assert not country["category"].str.contains(r"\(\d\)$").any()
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    modes = {("culture", "country_of_birth"), ("culture", "citizenship_country"), ("language", "main_language")}
    assert set(zip(df["layer"], df["variable"])) == modes
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == {tb.NO_FIGURES_ID} and len(nd) == len(modes)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    totals = data.groupby(["region_id", "variable"])["value"].sum().unstack()
    # every mode adds up to the same enumerated population of the district, and to Cyprus's 923 381
    assert (totals.nunique(axis=1) == 1).all()
    assert totals["main_language"].sum() == 923381
    assert not data["category"].str.endswith(" - TOTAL").any()


def test_geometry_catalog():
    if not CATALOG.is_file():
        pytest.skip("run pipeline/transform_boundaries_cyprus_districts.py")
    cat = pd.read_csv(CATALOG, dtype=str)
    assert sorted(cat["region_id"]) == ["CY_D1", "CY_D3", "CY_D4", "CY_D5", "CY_D6", "CY_DX"]
    geo = json.loads((schema.BOUNDARIES_DIR / "CYDIST2021.geojson").read_text(encoding="utf-8"))
    assert sum(f["properties"]["components"] for f in geo["features"]) == 615  # every LAU 2024 community
