"""Liechtenstein, permanent population by citizenship (pipeline/transform_li_statistik.py) on the versioned raw workbook."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_li_statistik as tl  # noqa: E402

pytestmark = pytest.mark.skipif(not list(tl.RAW.glob("*.xlsx")), reason="raw workbook not downloaded")


@pytest.fixture(scope="module")
def result():
    return tl.transform()


def test_levels(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    n = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert n == {"NUTS0": 1, "NUTS2": 1, "NUTS3": 1, "LAU": 11}
    assert set(d["year"]) == {2025} and set(d["variable"]) == {"citizenship_country"}
    assert (d.groupby("region_id")["share"].sum() - 1).abs().max() < 1e-9


def test_municipalities_add_up_to_country(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    country = d[d["region_id"] == "LI"].set_index("category")["value"]
    munis = d[d["level"] == "LAU"].groupby("category")["value"].sum()
    assert (country - munis.reindex(country.index, fill_value=0)).abs().max() < 0.5


def test_categories_and_labels(result):
    df, labels = result
    li = df[(df["region_id"] == "LI") & (df["category"] != schema.NO_DATA_CATEGORY)].set_index("category")["share"]
    assert li.idxmax() == "Liechtenstein" and 0.5 < li["Liechtenstein"] < 0.8
    assert "EWR" not in li.index and "Asien" not in li.index   # groups with countries are not leaves
    assert labels["citizenship_country"]["Schweiz"] == "Switzerland"
    assert set(labels["citizenship_country"]) == set(li.index)
