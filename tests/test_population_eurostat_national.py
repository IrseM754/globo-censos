"""National population on 1 January from Eurostat demo_gind (Phase 0c F2), only where nothing newer is published."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_eurostat_national as pe  # noqa: E402

CATALOG = pd.DataFrame([("NUTS0", "CY"), ("NUTS2", "CY00"), ("NUTS3", "CY000"), ("NUTS0", "EL"), ("NUTS2", "EL30"),
                        ("NUTS2", "EL41"), ("NUTS0", "IT"), ("NUTS0", "TR")], columns=["level", "region_id"])
STAT = {"id": ["freq", "indic_de", "geo", "time"], "size": [1, 1, 4, 2],
        "dimension": {"geo": {"category": {"index": {"CY": 0, "EL": 1, "IT": 2, "EU27_2020": 3}}},
                      "time": {"category": {"index": {"2025": 0, "2026": 1}}}},
        "value": {"0": 98, "1": 100, "2": 1040, "3": 1030, "4": 590, "5": 589, "6": 4500, "7": 4510},
        "status": {"1": "p", "3": "ep"}}


def test_parse():
    assert pe.parse(STAT) == {"CY": (2026, 100, "p"), "EL": (2026, 1030, "ep"), "IT": (2026, 589, ""),
                              "EU27_2020": (2026, 4510, "")}


def test_build_whole_country_regions_and_national_wins():
    df, flags = pe.build(pe.parse(STAT), {"CY": 2025, "EL": 2025, "IT": 2025, "TR": 2025}, CATALOG,
                         {("NUTS2024", "IT")})
    assert df[["region_id", "level", "year", "population"]].values.tolist() == [
        ["CY", "NUTS0", 2026, 100], ["EL", "NUTS0", 2026, 1030], ["CY00", "NUTS2", 2026, 100],
        ["CY000", "NUTS3", 2026, 100]]   # EL has two NUTS 2: nothing below NUTS 0; IT is national; TR has no figure
    assert flags == {"CY": "p", "EL": "ep"} and set(df["source_id"]) == {"europa/eurostat_demo_gind"}


def test_not_older_or_equal():
    df, _ = pe.build(pe.parse(STAT), {"CY": 2026, "EL": 2026}, CATALOG, set())
    assert df["region_id"].tolist() == ["IT"]


def test_italy_matches_istat():
    """Consistency of the two official sources in the repository: demo_gind Italy 1 Jan = ISTAT POSAS total."""
    italy = pe.POPULATION_DIR / "italia_istat_posas.csv"
    if not pe.RAW_FILE.exists() or not italy.exists():
        pytest.skip("raw demo_gind or processed ISTAT file missing")
    year, pop, _ = pe.parse(json.loads(pe.RAW_FILE.read_text(encoding="utf-8")))["IT"]
    it = pd.read_csv(italy, dtype={"region_id": str})
    row = it[it["region_id"] == "IT"].iloc[0]
    if int(row["year"]) != year:
        pytest.skip(f"different years: ISTAT {row['year']}, Eurostat {year}")
    assert int(row["population"]) == pop
