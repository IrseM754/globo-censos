"""Scotland's Census 2022 (NRS) transform: 32 council areas + Scotland, leaf categories, exact partitions."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_nrs_scotland as nrs  # noqa: E402

pytestmark = pytest.mark.skipif(not nrs.RAW.exists(), reason="NRS raw tables not present")


@pytest.fixture(scope="module")
def df():
    return nrs.transform()


def test_every_council_area_and_scotland_have_data(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable in ("ethnicity", "country_of_birth", "religion", "passports_held", "main_language"):
        v = d[d["variable"] == variable]
        assert v[v["level"] == "local_authority"]["region_id"].nunique() == 32
        assert set(v[v["level"] == "ITL1"]["region_id"]) == {"TLM"}
        assert set(v[v["level"] == "nation"]["region_id"]) == {"S92000003"}
        assert v["region_id"].str.match(r"^(S12\d{6}|TLM|S92000003)$").all()


def test_partitions_add_up_to_one(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()


def test_no_subtotals_and_no_out_of_universe_category(df):
    cats = set(df["category"])
    assert not any(c.endswith(": Total") for c in cats)
    assert "All People" not in cats and "Total" not in cats
    assert not any(c.startswith("Not applicable") for c in cats)


def test_rest_of_uk_is_no_data(df):
    other = df[~df["region_id"].str.match(r"^(S12\d{6}|TLM|S92000003)$")]
    assert len(other) and (other["category"] == schema.NO_DATA_CATEGORY).all()


def test_scotland_values_as_published(df):
    # Published cell of UV205 (Scotland, "No religion"), read straight from the raw file.
    header, rows = nrs.read_table(nrs.RAW / "UV205_religion_ca2019.csv")
    total = dict(rows)["Total"]
    published = total[header.index("No religion")]
    got = df[(df["region_id"] == "TLM") & (df["variable"] == "religion") & (df["category"] == "No religion")]
    assert got["value"].iloc[0] == published
