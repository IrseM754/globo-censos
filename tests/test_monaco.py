"""Monaco residents by nationality (IMSEE, census 2025) and its outline (geoBoundaries MCO ADM0)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_imsee_monaco as tm  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "monaco_imsee_census2025.csv"
CATALOG = schema.BOUNDARIES_DIR / "MCADM2017.regions.csv"


def test_labels():
    assert tm.EN_LABELS["Monégasque"] == "Monegasque"
    assert len(set(tm.EN_LABELS)) == len(tm.EN_LABELS)
    assert tm.TITLE.search("Nombre de résidents selon la nationalité en 2025").group(1) == "2025"


@pytest.mark.skipif(not tm.RAW.is_file(), reason="run pipeline/download_imsee_monaco.py")
def test_transform_raw():
    df, labels, year, n_suppressed = tm.transform()
    assert year >= 2025 and n_suppressed > 0
    assert "Monégasque" in set(df["category"]) and tm.SUPPRESSED not in set(df["category"])
    assert set(labels[tm.VARIABLE]) == set(df["category"])


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_imsee_monaco.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"]) == {"MC"}
    assert set(zip(df["layer"], df["variable"])) == {("culture", "citizenship_country")}
    assert abs(df["share"].sum() - 1) < 1e-9
    assert (df["value"] > 0).all()
