"""Faroe Islands population register (pipeline/transform_hagstova_register.py) on the downloaded raw extracts."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import transform_hagstova_register as th  # noqa: E402

pytestmark = pytest.mark.skipif(not (th.RAW / "IB01051.json").is_file(), reason="raw register extracts not downloaded")


@pytest.fixture(scope="module")
def df():
    return th.transform()


def test_one_whole_faroe_region(df):
    assert set(df["region_id"]) == {"FO"} and set(df["level"]) == {"NUTS0"}
    assert set(df["boundary_version"]) == {"FOADM2026"} and set(df["year"]) == {2026}
    assert set(df["variable"]) == {"country_of_birth", "citizenship_country"}
    assert (df.groupby("variable")["share"].sum() - 1).abs().max() < 1e-9
    assert (df["value"] > 0).all()


def test_categories_as_published(df):
    birth = df[df["variable"] == "country_of_birth"].set_index("category")["share"]
    cit = df[df["variable"] == "citizenship_country"].set_index("category")["share"]
    assert birth.idxmax() == "Faroe Islands" and cit.idxmax() == "Denmark"   # Faroese hold Danish citizenship
    assert "Total (birthplace)" not in birth.index and "Unknown citizenship" in cit.index
    totals = df.groupby("variable")["value"].sum()
    assert totals["country_of_birth"] == totals["citizenship_country"]
