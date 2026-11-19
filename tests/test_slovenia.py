"""Tests for the Slovenian Census 2002 transform (SURS regional tables -> NUTS2024 NUTS3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_surs_slovenia as si  # noqa: E402

needs_raw = pytest.mark.skipif(not (si.RAW / "0558601S.json").exists(), reason="raw SURS files missing")


def test_cell_reads_value_and_status():
    d = {"id": ["A", "B"], "size": [2, 2],
         "dimension": {"A": {"category": {"index": {"x": 0, "y": 1}}},
                       "B": {"category": {"index": {"p": 0, "q": 1}}}},
         "value": [1, 2, None, 4], "status": {"2": "z"}}
    assert si.cell(d, {"A": "y", "B": "q"}) == (4, None)
    assert si.cell(d, {"A": "y", "B": "p"}) == (None, "z")
    assert si.cell(d, {"A": "x"}) == (1, None)  # missing dimension -> first category


@needs_raw
def test_region_map_exact_regions():
    mapping, exact = si.region_map()
    assert len(mapping) == 12 and len(set(mapping.values())) == 12
    exact_ids = {mapping[c] for c in exact}
    # Regions changed in 2015 (Litija, Šmartno pri Litiji -> Zasavska; Radeče -> Posavska) are not exact.
    assert not exact_ids & {"SI034", "SI035", "SI036", "SI041"}
    assert len(exact_ids) == 8


@needs_raw
def test_transform_partitions_and_modes():
    df, labels, report = si.transform()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Religion and languages only in exact regions; ethnicity may use every 2002 region.
    exact = set(report["exact_regions"]) | {"SI"}
    for var in ("religion", "mother_tongue", "language_at_home"):
        assert set(data.loc[data["variable"] == var, "region_id"]) <= exact
    assert "SI041" in set(data.loc[data["variable"] == "ethnicity", "region_id"])
    assert labels["religion"]["Katoliška"] == "Catholic"
    assert "Didi not want to reply" not in labels["religion"].values()
