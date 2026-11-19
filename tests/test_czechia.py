"""Tests for the ČSÚ Czech census 2021 transform (nationality, mother tongue, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_czso_czechia as cz  # noqa: E402

needs_raw = pytest.mark.skipif(not all((cz.RAW / f).exists() for f, *_ in cz.VARIABLES),
                               reason="ČSÚ CSV files missing")


def test_residual_label_is_a_residual():
    assert cz.RESIDUAL_LANGUAGE.startswith("Not published (")   # never paints (palette/styling rule)


@needs_raw
def test_transform_levels_and_partitions():
    df = cz.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "mother_tongue", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 8, "NUTS3": 14,
                                                                       "LAU": 6254}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "CZ")].set_index("category")["value"]
    assert rel.sum() == 10524167 and rel["Církev římskokatolická"] == 741019
    mt = d[(d["variable"] == "mother_tongue") & (d["region_id"] == "CZ")].set_index("category")["value"]
    assert mt["Osoby se dvěma mateřskými jazyky"] == 259940 and cz.RESIDUAL_LANGUAGE not in mt.index
    military = {"CZ_503941", "CZ_545422", "CZ_555177", "CZ_592935"}   # military districts: not municipalities
    assert not military & set(d["region_id"])
