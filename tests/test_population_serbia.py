"""Total population of Serbia (Phase 0c F2) from SORS table 18010403 (31 December estimates)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_rzs_serbia as ps  # noqa: E402

END = {"RS": 60, "RS1": 40, "RS2": 20, "RS11": 25, "RS110": 25, "RS12": 15, "RS121": 10, "RS122": 5,
       "RS21": 20, "RS211": 20}


def rec(ind: str, code: str, v: int) -> dict:
    return {"Indicator": f"{ind} [number] ", "Territory - NSTJ": code.ljust(5), "Age": "Total", "Period": "202500",
            "Gender": "Total", "Vrednost": str(v)}


def test_values_and_build():
    recs = [rec(ps.END, c, v) for c, v in END.items()] + [rec(ps.START, "RS", 61)]
    end = ps.values(recs, ps.END)
    assert end == END and ps.values(recs, ps.START) == {"RS": 61}
    df = ps.build(2025, end)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["RS", "NUTS0", 60], ["RS11", "NUTS2", 25], ["RS12", "NUTS2", 15], ["RS21", "NUTS2", 20],
        ["RS110", "NUTS3", 25], ["RS121", "NUTS3", 10], ["RS122", "NUTS3", 5], ["RS211", "NUTS3", 20]]
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {"srbija/rzs_population"}


def test_checks():
    with pytest.raises(SystemExit):   # NUTS 3 do not add up to NUTS 2
        ps.build(2025, {**END, "RS122": 6})
    with pytest.raises(SystemExit):   # NUTS 2 do not add up to Serbia
        ps.build(2025, {**END, "RS": 61})
    with pytest.raises(SystemExit):   # a territory twice
        ps.values([rec(ps.END, "RS", 1), rec(ps.END, "RS", 2)], ps.END)


def test_january_matches_eurostat():
    """SORS 1 January = Eurostat demo_r_pjanaggr3 1 January, region by region (same NUTS 2024 codes)."""
    files = sorted(ps.RAW.glob("18010403_*.json"))
    eu = ps.schema.PROCESSED_DIR / "population" / "europa_eurostat_demo_r_pjanaggr3.csv"
    if len(files) != 1 or not eu.exists():
        pytest.skip("raw SORS or Eurostat file missing")
    year = int(files[0].stem.split("_")[1])
    start = ps.values(json.loads(files[0].read_text(encoding="utf-8"))["records"], ps.START)
    e = pd.read_csv(eu, dtype={"region_id": str})
    e = e[e["region_id"].str.startswith("RS") & (e["year"] == year)]
    if e.empty:
        pytest.skip(f"Eurostat has no Serbian regions for 1 Jan {year}")
    assert {r: start.get(r) for r in e["region_id"]} == dict(zip(e["region_id"], e["population"].astype(int)))
