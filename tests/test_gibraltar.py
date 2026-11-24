"""Census of Gibraltar 2022 (whole territory, one unit) and its outline (geoBoundaries GIB ADM0)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_gibraltar_census2022 as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "gibraltar_census2022.csv"
CATALOG = schema.BOUNDARIES_DIR / "GIADM2021.regions.csv"


def test_to_int():
    assert tg.to_int("37,936") == 37936 and tg.to_int("-") == 0


@pytest.mark.skipif(not tg.RAW.is_file(), reason="run pipeline/download_gibraltar_census2022.py")
def test_transform_raw():
    df = tg.transform()
    totals = df.groupby("variable")["value"].sum()
    assert totals["citizenship_country"] == totals["country_of_birth"] == totals["religion"]
    assert totals["main_language"] < totals["religion"]   # population aged 14 and over
    assert list(df[df["variable"] == "citizenship_country"]["category"]) == tg.NATIONALITY_GROUPS


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_gibraltar_census2022.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"]) == {"GI"}
    assert set(df["variable"]) == {"citizenship_country", "country_of_birth", "religion", "main_language"}
    for _, g in df.groupby("variable"):
        assert abs(g["share"].sum() - 1) < 1e-9
    assert (df["value"] > 0).all()
