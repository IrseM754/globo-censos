"""Tests for the NSI Bulgaria census 2021 transform (ethnocultural characteristics)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_nsi_bulgaria as bg  # noqa: E402

needs_raw = pytest.mark.skipif(not all(p.exists() for p in bg.BOOK.values()), reason="NSI workbooks missing")


def test_clean_and_number():
    assert bg.clean("Непоказана1") == "Непоказана"
    assert bg.clean(" Total ") == "Total"
    assert bg.number("-") == 0 and bg.number(12.0) == 12
    with pytest.raises(ValueError):
        bg.number("x")


def test_rows_for_checks_partition():
    rows = bg.rows_for(("BG", "NUTS0", "NUTS2024"), "culture", "ethnicity", ["Общо", "A", "B"], [10, 7, 3])
    assert [r["share"] for r in rows] == [0.7, 0.3]
    with pytest.raises(ValueError):
        bg.rows_for(("BG", "NUTS0", "NUTS2024"), "culture", "ethnicity", ["Общо", "A", "B"], [10, 7, 2])


@needs_raw
def test_transform_levels_and_partitions():
    df, labels = bg.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "mother_tongue", "religion"):
        v = d[d["variable"] == var]
        n = v.groupby("level")["region_id"].nunique().to_dict()
        assert n == {"NUTS0": 1, "NUTS2": 6, "NUTS3": 28, "LAU": 265}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    eth = d[d["variable"] == "ethnicity"]
    assert {"Помашка", "Каракачанска"} <= set(eth.loc[eth["region_id"] == "BG", "category"])
    assert "Помашка" not in set(eth.loc[eth["region_id"] == "BG425", "category"])  # districts: main groups
    kar = eth[eth["region_id"] == "BG425"].set_index("category")["share"]
    assert kar.idxmax() == "Турска"  # Kardzhali: Bulgarian group not the largest (NSI press release)
    assert labels["religion"]["Нямам"] == "No religion"
