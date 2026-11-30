"""Scottish Government pupil census, September 2025 (Scotland, pupils only) -> common format (QUESTIONS.md Q83)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import transform_sg_pupil_census as t  # noqa: E402


@pytest.mark.skipif(not t.RAW.is_file(), reason="run pipeline/download_sg_pupil_census.py")
def test_transform():
    df = t.transform()
    nd = df[df["category"] == t.schema.NO_DATA_CATEGORY]
    assert {"E09000025", "W06000015", "TLN"} <= set(nd["region_id"])
    df = df[df["category"] != t.schema.NO_DATA_CATEGORY]
    assert set(df["variable"]) == {"ethnicity_pupils"} and set(df["year"]) == {2025}
    sums = df.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()                         # partitions of the published pupil totals
    lad = df[df["boundary_version"] == "UKLAD2023"]
    assert lad["region_id"].str.startswith("S12").all() and lad["region_id"].nunique() == 32
    assert set(df[df["boundary_version"] == "UKITL2021"]["region_id"]) == {"TLM"}
    assert set(df["category"]) <= set(t.GROUPS.values()) | {t.SUPPRESSED}
    scot = df[df["region_id"] == "TLM"].set_index("category")["value"]
    assert scot.sum() == 695923 and t.SUPPRESSED not in scot.index  # Table 5.2a, Scotland 2025
    glasgow = lad[lad["region_id"] == "S12000049"].set_index("category")["share"]
    assert glasgow.idxmax() == "White - British" and glasgow["Minority ethnic"] > 0.3
