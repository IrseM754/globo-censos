"""Tests for the Slovakia population-register transform (STATdata om7003rr / om7001rr, NUTS 0, 2 and 3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_susr_slovakia_register as reg  # noqa: E402

pytestmark = pytest.mark.skipif(
    not all((reg.RAW / f"{c}_{lang}.zip").is_file() for c in reg.CUBES for lang in ("EN", "SK")),
    reason="raw STATdata zips missing")


def test_level_of():
    assert reg.level_of("SK0") == "NUTS0"
    assert reg.level_of("SK01") == "NUTS2"
    assert reg.level_of("SK042") == "NUTS3"
    for code in ("SK0101", "SK042B", "SK_CAP", "SK0422_0425", "URBN", "RURN"):
        assert reg.level_of(code) is None
    assert reg.region_id("SK0") == "SK" and reg.region_id("SK010") == "SK010"


@pytest.fixture(scope="module")
def result():
    return reg.transform()


def test_regions_and_partitions(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth"}
    assert set(d.loc[d["level"] == "NUTS0", "region_id"]) == {"SK"}
    assert len(set(d.loc[d["level"] == "NUTS2", "region_id"])) == 4
    assert len(set(d.loc[d["level"] == "NUTS3", "region_id"])) == 8
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    assert df["year"].nunique() == 1 and int(df["year"].iloc[0]) >= 2025
    assert not df.duplicated(["region_id", "level", "layer", "variable", "year", "category"]).any()
    # the kraje add up to the country, category by category
    for var in ("citizenship_country", "country_of_birth"):
        v = d[d["variable"] == var]
        kraje = v[v["level"] == "NUTS3"].groupby("category")["value"].sum()
        country = v[v["level"] == "NUTS0"].set_index("category")["value"]
        assert (kraje.reindex(country.index).fillna(0) == country).all()


def test_labels(result):
    df, labels = result
    sk = df[(df["region_id"] == "SK") & (df["category"] == "Slovenská republika")]
    assert len(sk) == 2 and (sk["share"] > 0.9).all()
    # Q56 = B: short Eurostat names by ISO code instead of STATdata's long official names
    assert labels["citizenship_country"]["Slovenská republika"] == "Slovakia"
    assert labels["citizenship_country"]["Nemecká spolková republika"] == "Germany"
    assert labels["country_of_birth"]["Nezistené"] == "Unknown"
