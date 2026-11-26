"""Moldova 2024 census, country of birth and citizenship (pipeline/transform_bns_moldova_migration.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_bns_moldova_migration as tm  # noqa: E402

pytestmark = pytest.mark.skipif(not list(tm.RAW.glob("*.xlsx")), reason="raw annex not downloaded")


@pytest.fixture(scope="module")
def result():
    return tm.transform()


def test_enumerated_territory_and_not_enumerated_units(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"MD"} and set(d["level"]) == {"NUTS0"} and set(d["year"]) == {2024}
    assert set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"]) == {"MD-BD", "MD-SN"}
    assert (d.groupby("variable")["share"].sum() - 1).abs().max() < 1e-9
    totals = d.groupby("variable")["value"].sum()
    assert totals["country_of_birth"] == totals["citizenship_country"]


def test_categories_as_published(result):
    df, labels = result
    birth = df[df["variable"] == "country_of_birth"].set_index("category")["value"]
    cit = df[df["variable"] == "citizenship_country"].set_index("category")["value"]
    assert "born in other countries" not in birth.index and "of another country" not in cit.index
    assert birth["Ucraina"] > birth["Rusia"] and labels["country_of_birth"]["Ucraina"] == "Ukraine"
    assert cit.idxmax() == "Republic of Moldova" and "Other countries" in cit.index
