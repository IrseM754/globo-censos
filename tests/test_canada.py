"""Tests for the Statistics Canada Census Profile 2021 transform (census divisions)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statcan_profile2021 as ca  # noqa: E402

needs_raw = pytest.mark.skipif(not ca.ZIP.exists(), reason="Census Profile zip missing")


def test_block_items_leaves_by_indent():
    chars = pd.DataFrame({"cid": [1, 2, 3, 4, 5, 6], "CHARACTERISTIC_NAME": [
        "Total - Religion", "  Buddhist", "  Christian", "    Catholic", "    Anglican", "Total - Next"]})
    assert ca.block_items(chars, 1) == [(2, "Buddhist", True), (3, "Christian", False),
                                        (4, "Catholic", True), (5, "Anglican", True)]


@needs_raw
def test_transform_ethnic_origin():
    df = ca.transform()
    eo = df[df["variable"] == "ethnic_origin"]
    assert eo["region_id"].nunique() == 293
    assert not (eo["category"] == schema.NO_DATA_CATEGORY).any()
    sums = eo.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert eo["category"].nunique() == 250 and "Québécois" in set(eo["category"])
    # Nunavut's Baffin region: Inuit is the largest published origin.
    baffin = eo[eo["region_id"] == "6204"].set_index("category")["share"]
    assert baffin.idxmax() == "Inuit, n.o.s."
