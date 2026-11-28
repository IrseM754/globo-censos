"""Italy, ISTAT RCS population by citizenship and country of birth (pipeline/transform_istat_rcs.py)."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_istat_rcs as rcs  # noqa: E402

OUT = schema.PROCESSED_DIR / "italia_istat_rcs.parquet"


def wide(rows: dict) -> pd.DataFrame:
    return pd.DataFrame.from_dict(rows, orient="index", columns=[100, 999])


GOOD = {"IT": [10, 2], "01": [10, 2], "1": [10, 2], "001": [10, 2], "001001": [4, 1], "001002": [6, 1]}


def test_check_sums_accepts_consistent_territories():
    rcs.check_sums("x", wide(GOOD))


def test_check_sums_rejects_province_not_equal_to_its_municipalities():
    bad = dict(GOOD, **{"001": [11, 2]})
    with pytest.raises(ValueError):
        rcs.check_sums("x", wide(bad))


def test_check_sums_rejects_regions_not_adding_up_to_italy():
    bad = dict(GOOD, **{"01": [9, 2]})
    with pytest.raises(ValueError):
        rcs.check_sums("x", wide(bad))


@pytest.mark.skipif(not OUT.exists(), reason="processed file not built")
def test_processed_italy_levels_and_shares():
    df = pd.read_parquet(OUT)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable in ("citizenship_country", "country_of_birth"):
        v = d[d["variable"] == variable]
        n = v.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
        assert n["NUTS0"] == 1 and n["NUTS2"] == 21 and n["NUTS3"] == 107 and n["LAU"] > 7800
        tot = v.groupby("level")["value"].sum()
        assert tot["NUTS0"] == tot["NUTS2"] == tot["NUTS3"]          # provinces and regions add up to Italy
        assert tot["LAU"] < tot["NUTS0"]                             # merged municipalities left out, not reallocated
        assert v.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
        assert v.loc[v["region_id"] == "IT"].set_index("category").at["Italia", "share"] > 0.8
    # Communes merged after the LAU 2024 reference date: no data, never reassigned.
    assert (df.loc[df["region_id"] == "IT_013199", "category"] == schema.NO_DATA_CATEGORY).all()


@pytest.mark.skipif(not OUT.exists(), reason="processed file not built")
def test_english_labels_cover_every_category():
    labels = json.loads((schema.PROCESSED_DIR / "italia_istat_rcs.labels_en.json").read_text(encoding="utf-8"))
    df = pd.read_parquet(OUT)
    for variable, lab in labels.items():
        cats = set(df.loc[(df["variable"] == variable) & (df["category"] != schema.NO_DATA_CATEGORY), "category"])
        assert cats == set(lab)
    assert labels["citizenship_country"]["Apolide"] == "Stateless"
    assert labels["country_of_birth"]["Italia"] == "Italy"
