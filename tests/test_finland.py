"""Tests for the Statistics Finland population structure transform (language, citizenship, birthplace, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statfi_finland as fi  # noqa: E402

needs_raw = pytest.mark.skipif(not all(any(fi.RAW.glob(f"{t}.*.json")) for t in ("11rm", "11rl", "11rh", "11rq",
                                                                               "11rx", "11re", "11rf")),
                               reason="Statistics Finland files missing")


def test_leaves_drop_subtotals():
    cats = {"SSS": "TOTAL", "F00": "CHRISTIANITY", "F01": "Adventism", "F09": "Lutheran", "B00": "BUDDHISM",
            "H00": "NOT MEMBERS"}
    assert fi.leaves(fi.RELIGION, cats) == ["F01", "F09", "B00", "H00"]
    assert fi.leaves(fi.LANG, {"SSS": "", "01": "", "fi": "", "02": "", "98": "", "X": ""}) == ["fi", "98", "X"]


@needs_raw
def test_merged_municipalities():
    assert {"507", "588"} <= fi.merged_municipalities()   # Pertunmaa merged into Mäntyharju


@needs_raw
def test_transform_levels_partitions_and_gaps():
    df = fi.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    levels = d.groupby(["variable", "level"])["region_id"].nunique().to_dict()
    assert levels[("registered_language", "NUTS3")] == 19 and levels[("registered_language", "NUTS0")] == 1
    assert levels[("religion", "NUTS0")] == 1 and ("religion", "LAU") not in levels
    assert levels[("citizenship_country", "LAU")] == levels[("country_of_birth", "LAU")] > 300
    assert ((d.groupby(["variable", "region_id"])["share"].sum() - 1).abs() < 1e-9).all()
    gaps = set(df[(df["category"] == schema.NO_DATA_CATEGORY) & (df["variable"] == "registered_language")]["region_id"])
    assert {"FI_507", "FI_588", "SE"} <= gaps and "FI1B" not in gaps   # merged communes, other countries; no NUTS2
    lang = d[(d["variable"] == "registered_language") & (d["region_id"] == "FI200")].set_index("category")["share"]
    assert lang.idxmax() == "Swedish"                    # Åland
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "FI")].set_index("category")["value"]
    assert rel.idxmax() == "Evangelical Lutheran Church of Finland" and "CHRISTIANITY" not in rel


@needs_raw
def test_derived_merged_municipality():
    import transform_boundaries_finland_mergers as mg
    fc, catalog = mg.build()
    assert catalog["region_id"].tolist() == ["FI_507M"]
    assert fc["features"][0]["properties"]["components"] == ["FI_507", "FI_588"]
    df = fi.transform()
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["region_id"] == "FI_507M")]
    assert set(d["boundary_version"]) == {"FIMERGE2026"}
    assert set(d["variable"]) == {"registered_language", "citizenship_country", "country_of_birth", "country_of_origin"}
    assert ((d.groupby("variable")["share"].sum() - 1).abs() < 1e-9).all()
