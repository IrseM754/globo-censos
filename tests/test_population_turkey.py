"""Total population of Turkey's European regions (Phase 0c F2) from the TurkStat ADNKS extract (DF_ADNKS_T4)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_tuik_turkey as pt  # noqa: E402
import schema  # noqa: E402

VALUES = {"_T": 1000, "TR100": 400, "TR211": 30, "TR212": 20, "TR213": 10}


def test_levels_and_sums():
    df = pt.build(2025, VALUES)
    by = dict(zip(df["region_id"], zip(df["level"], df["population"])))
    assert by["TR"] == ("NUTS0", 1000)
    assert by["TR10"] == ("NUTS2", 400) and by["TR100"] == ("NUTS3", 400)
    assert by["TR21"] == ("NUTS2", 60) and by["TR211"] == ("NUTS3", 30)
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {pt.SOURCE_ID}


def test_missing_province_rejected():
    with pytest.raises(SystemExit):
        pt.build(2025, {k: v for k, v in VALUES.items() if k != "TR212"})


@pytest.mark.skipif(not pt.RAW.exists(), reason="raw TurkStat extract not downloaded")
def test_adnks_year_is_31_december():
    """ADNKS year Y equals Eurostat's 1 January Y+1 (so the label '31 Dec Y' is right)."""
    ds = json.loads(pt.RAW.read_bytes().decode("utf-8-sig"))
    year, values = pt.totals(ds)
    eurostat = pd.read_csv(schema.PROCESSED_DIR / "population" / "europa_eurostat_demo_r_pjanaggr3.csv",
                           dtype={"region_id": str})
    e = eurostat[eurostat["region_id"].isin(["TR", "TR100", "TR211", "TR212", "TR213"])]
    e_year = int(e["year"].max())
    _, prev = pt.totals(ds, str(e_year - 1))
    pairs = {"TR": "_T", "TR100": "TR100", "TR211": "TR211", "TR212": "TR212", "TR213": "TR213"}
    for rid, pop in zip(e["region_id"], e["population"]):
        assert prev[pairs[rid]] == pop
    assert year >= 2025
