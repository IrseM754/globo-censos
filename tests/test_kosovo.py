"""Tests for the Kosovo Census 2024 transform (KAS ASKdata PxWeb JSON-stat) and municipality boundaries."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_kosovo_municipalities as xkb  # noqa: E402
import transform_kas_kosovo as xk  # noqa: E402

needs_raw = pytest.mark.skipif(not (xk.RAW / "census2024_05.en.json").exists(), reason="raw KAS files missing")


def test_cells_row_major_with_labels():
    js = {"id": ["A", "B"], "size": [2, 2],
          "dimension": {"A": {"label": "Year", "category": {"index": {"0": 0, "1": 1}, "label": {"0": "2024", "1": "2011"}}},
                        "B": {"label": "Cat", "category": {"index": {"x": 0, "y": 1}, "label": {"x": "Total", "y": "Y"}}}},
          "value": [10, None, 7, 8]}
    c = xk.cells(js)
    assert c[1] == ({"Year": (0, "2024"), "Cat": (1, "Y")}, None)
    assert c[2][0]["Year"] == (1, "2011") and c[2][1] == 7


@needs_raw
def test_transform_partitions_and_bases():
    df, labels, totals = xk.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    country = data[data["region_id"].isin(["XK", "XK00"])]
    sums = country.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all() and len(sums) == 10
    # Everything but mother tongue on the enumerated basis; mother tongue on the estimated one.
    assert totals["census2024_22"] == xk.estimated_total() > totals["census2024_05"]
    assert labels["ethnicity"]["Shqiptar"] == "Albanian"
    assert "Kosovë" not in labels["place_of_birth"]  # parent item is not part of the partition


@needs_raw
def test_municipalities_and_nuts3_add_up_to_country():
    df, _, _ = xk.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    muni = data[data["level"] == "municipality"]
    nuts3 = data[data["region_id"].str.startswith("XK00") & (data["level"] == "NUTS3")]
    assert muni["region_id"].nunique() == 38 and set(muni["boundary_version"]) == {"XKMUN2017"}
    assert nuts3["region_id"].nunique() == 7
    for part in (muni, nuts3):
        s = part.groupby(["region_id", "variable"])["share"].sum()
        assert ((s - 1).abs() < 1e-9).all()
        by_cat = part.groupby(["variable", "category"])["value"].sum()
        xk_cat = data[data["region_id"] == "XK"].set_index(["variable", "category"])["value"]
        assert by_cat.sort_index().equals(xk_cat.sort_index())


def test_fold_drops_diacritics_and_final_vowel():
    assert xkb.fold("Pejë") == xkb.fold("Peja") == "pej"
    assert xkb.fold("Graçanicë") == xkb.fold("Gracanica")


def test_match_names_one_to_one_with_aliases():
    kas = [("19", "Prishtinë", "Prishtinë"), ("03", "Gllogoc", "Gllogoc"), ("17", "Pejë", "Pejë")]
    osm = ["Municipality of Pristina", "Municipality of Drenas", "Municipality of Peja"]
    assert xkb.match_names(osm, kas) == {osm[0]: "19", osm[1]: "03", osm[2]: "17"}
    with pytest.raises(ValueError):
        xkb.match_names(["Municipality of Pristina", "Municipality of Peja", "Municipality of Peja"], kas)
