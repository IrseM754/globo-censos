"""San Marino resident population by citizenship (Ufficio Nazionale di Statistica) and its outline (geoBoundaries
SMR ADM0)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statistica_sanmarino as ts  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "san_marino_statistica_register.csv"
CATALOG = schema.BOUNDARIES_DIR / "SMADM2017.regions.csv"


def test_helpers():
    assert ts.clean("Sammarinesi&#x00a0;&#x00a0; ") == "Sammarinesi"
    assert ts.clean("Popolazione\xa0con\xa0Residenza\xa0\nanagrafica") == ts.RESIDENT_BLOCK
    assert ts.col_index("A") == 1 and ts.col_index("Z") == 26 and ts.col_index("AA") == 27


@pytest.mark.skipif(not ts.RAW.is_file(), reason="run pipeline/download_statistica_sanmarino.py")
def test_transform_raw():
    df, year = ts.transform()
    assert year >= 2025
    assert list(df["category"]) == ts.GROUPS
    assert abs(df["share"].sum() - 1) < 1e-9


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_statistica_sanmarino.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"]) == {"SM"}
    assert set(zip(df["layer"], df["variable"])) == {("culture", "citizenship_country")}
    assert set(df["category"]) == set(ts.GROUPS)
    assert df["year"].nunique() == 1
    assert abs(df["share"].sum() - 1) < 1e-9
