"""Jersey Census 2021 parish tables (extracted from the Statistics Jersey parish profiles)."""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from download_statsjersey_census2021 import OUT_DIR, PARISHES  # noqa: E402

CSV = OUT_DIR / "parish_tables.csv"


def load() -> list[dict[str, str]]:
    with CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_every_parish_both_tables_same_total():
    sums: dict[tuple[str, str], int] = defaultdict(int)
    for r in load():
        sums[(r["parish"], r["table"])] += int(r["value"])
    assert {p for p, _ in sums} == set(PARISHES)
    for parish in PARISHES:
        assert sums[(parish, "place_of_birth")] == sums[(parish, "ethnicity")] > 0


def test_island_total_matches_census():
    # 103,267 residents on 21 March 2021 (census report, chapter 1).
    total = sum(int(r["value"]) for r in load() if r["table"] == "place_of_birth")
    assert total == 103267


def test_no_duplicate_rows():
    keys = [(r["parish"], r["table"], r["group"], r["category"]) for r in load()]
    assert len(keys) == len(set(keys))
