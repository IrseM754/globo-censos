"""Tests for the Statistics Lithuania census 2021 (SDMX) transform."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_lsd_lithuania as lt  # noqa: E402

needs_raw = pytest.mark.skipif(
    not all((lt.RAW / f"{flow}.data.xml").exists() for flow in lt.TABLES), reason="LSD SDMX files missing")


def test_partition_confidential_residual():
    vals = {"TOT": (100.0, None), "A": (60.0, None), "B": (None, "konfidencialus"), "C": (None, "nebuvo"),
            "D": (30.0, None)}
    part, denom = lt.partition("f", "t", vals)
    assert part == [("A", 60.0), ("D", 30.0), (schema.NOT_PUBLISHED_CONFIDENTIAL, 10.0)] and denom == 100.0
    vals["A"] = (80.0, None)  # published categories above the total -> no data
    assert lt.partition("f", "t", vals) is None
    assert lt.partition("f", "t", {"TOT": (None, "konfidencialus")}) is None


def test_partition_noise_tolerance():
    part, denom = lt.partition("f", "t", {"TOT": (100.0, None), "A": (61.0, None), "B": (42.0, None)})
    assert denom == 103.0  # shares over the published categories
    with pytest.raises(ValueError):
        lt.partition("f", "t", {"TOT": (100.0, None), "A": (90.0, None), "B": (40.0, None)})
    with pytest.raises(ValueError):  # unknown missing-value flag
        lt.partition("f", "t", {"TOT": (100.0, None), "A": (None, "neraduomenu")})


def test_expand_municipality_names():
    assert lt.expand("Alytaus m. sav.") == "Alytaus miesto savivaldybė"
    assert lt.expand("Akmenės r. sav.") == "Akmenės rajono savivaldybė"
    assert lt.expand("Kazlų Rūdos sav.") == "Kazlų Rūdos savivaldybė"


@needs_raw
def test_transform_levels_and_partitions():
    df, labels, _ = lt.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    lvl = d.groupby(["variable", "level"])["region_id"].nunique().to_dict()
    for var in ("ethnicity", "mother_tongue", "religion"):
        assert lvl[(var, "LAU")] == 60 and lvl[(var, "NUTS3")] == 10
        assert lvl[(var, "NUTS2")] == 2 and lvl[(var, "NUTS0")] == 1
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    country = d[(d["region_id"] == "LT") & (d["variable"] == "ethnicity")]
    assert len(country) > 50  # extended nomenclature at country level
    assert labels["ethnicity"]["Romai"] == "Roma" and labels["ethnicity"]["Totoriai"] == "Tatars"
    assert not d.duplicated(["region_id", "layer", "variable", "year", "category"]).any()
    assert isinstance(df, pd.DataFrame)
