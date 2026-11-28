"""Georgia 2024 census, country of birth and citizenship (pipeline/transform_geostat_georgia_migration.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_geostat_georgia_migration as tm  # noqa: E402

pytestmark = pytest.mark.skipif(not list(tm.RAW.glob("*.xlsx")), reason="raw tables not downloaded")


@pytest.fixture(scope="module")
def result():
    return tm.transform()


def test_whole_country_and_occupied_territories(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"GE"} and set(d["level"]) == {"NUTS0"} and set(d["year"]) == {2024}
    assert set(d["boundary_version"]) == {"GEADM2024"}
    assert set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"]) == {"GE12", "GE48"}
    assert (d.groupby("variable")["share"].sum() - 1).abs().max() < 1e-9
    totals = d.groupby("variable")["value"].sum()
    assert totals["country_of_birth"] == totals["citizenship_country"]


def test_categories_as_published(result):
    df, labels = result
    birth = df[df["variable"] == "country_of_birth"].set_index("category")["value"]
    cit = df[df["variable"] == "citizenship_country"].set_index("category")["value"]
    en_birth = {v: k for k, v in labels["country_of_birth"].items()}
    en_cit = {v: k for k, v in labels["citizenship_country"].items()}
    # the "Foreign countries" subtotal is replaced by its breakdown
    assert "Foreign countries" not in en_birth and "Foreign countries" not in en_cit
    assert birth.idxmax() == en_birth["Georgia"] == "საქართველო"
    assert birth[en_birth["Russia"]] > birth[en_birth["India"]]
    assert {"Dual citizenship", "Stateless", "Not stated", "Other", "Belarus"} <= set(en_cit)
    assert cit[en_cit["Georgia"]] > cit[en_cit["Russia"]]


def test_country_polygon_catalog():
    cat = (schema.BOUNDARIES_DIR / "GEADM2024.regions.csv").read_text(encoding="utf-8").splitlines()
    assert [line.split(",")[2] for line in cat[1:]] == ["GE", "GE12", "GE48"]
