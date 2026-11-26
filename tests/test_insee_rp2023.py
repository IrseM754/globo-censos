"""France, INSEE census RP 2023 (pipeline/transform_insee_rp2023.py), on the processed file."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402

OUT = schema.PROCESSED_DIR / "france_insee_rp2023.parquet"
pytestmark = pytest.mark.skipif(not OUT.exists(), reason="run pipeline/transform_insee_rp2023.py first")


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    d = pd.read_parquet(OUT)
    return d[d["category"] != schema.NO_DATA_CATEGORY]


def test_levels_and_regions(df):
    n = df.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size()
    for v in ("citizenship_country", "country_of_birth"):
        assert n[(v, "NUTS0")] == 1 and n[(v, "NUTS3")] == 100 and n[(v, "NUTS2")] == 26   # Mayotte missing
    for v in ("citizenship_country_detailed", "country_of_birth_detailed"):
        assert n[(v, "NUTS3")] == 52
    assert n[("citizenship", "LAU")] > 34000
    assert set(df["year"]) == {2023}


def test_shares_add_up(df):
    s = df.groupby(["variable", "level", "region_id"])["share"].sum()
    assert (s - 1).abs().max() < 1e-9


def test_french_categories_kept_apart(df):
    fr = df[(df["region_id"] == "FR") & (df["variable"] == "citizenship_country")].set_index("category")["share"]
    assert {"Français de naissance", "Français par acquisition"} <= set(fr.index)
    assert len(fr) == 13
    assert fr["Français de naissance"] > 0.8


def test_birth_has_non_immigrants_and_twelve_groups(df):
    b = df[(df["region_id"] == "FR") & (df["variable"] == "country_of_birth")].set_index("category")["share"]
    assert len(b) == 12 and b.idxmax() == "Non immigré"
    # Seine-Saint-Denis (FR106) has a far higher immigrant share than Haute-Loire (FRK13)
    imm = 1 - df[(df["variable"] == "country_of_birth") & (df["category"] == "Non immigré")].set_index("region_id")["share"]
    assert imm["FR106"] > 3 * imm["FRK13"]


def test_paris_commune(df):
    p = df[(df["region_id"] == "FR_75056") & (df["variable"] == "citizenship")].set_index("category")["share"]
    assert set(p.index) == {"Français", "Etranger"} and 0.05 < p["Etranger"] < 0.4
