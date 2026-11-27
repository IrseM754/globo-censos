"""Total population of Switzerland and its communes (Phase 0c F2) from STATPOP 'Total'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_bfs_switzerland as pc  # noqa: E402

COMMUNES = {"0001": ("Aeugst am Albis", 10), "0002": ("Affoltern am Albis", 20), "0003": ("Bonstetten", 5),
            "0004": ("Neu", 7)}
LAU = {"CH_CH0001": "Aeugst am Albis", "CH_CH0002": "Affoltern am Albis", "CH_CH0003": "Bonstetten"}
DERIVED = [("CHMERGE2025_1", ["0003", "0004"], "Bonstetten + Neu")]


def test_lau_derived_and_country():
    df = pc.build(2025, 42, COMMUNES, LAU, {"0003", "0004"}, DERIVED)
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["CHMERGE2025_1", "CHMERGE2025", 12], ["CH_CH0001", "LAU2024", 10], ["CH_CH0002", "LAU2024", 20],
        ["CH", "NUTS2024", 42]]


def test_checks():
    with pytest.raises(SystemExit):   # communes do not add up
        pc.build(2025, 43, COMMUNES, LAU, {"0003", "0004"}, DERIVED)
    with pytest.raises(SystemExit):   # name mismatch with LAU 2024
        pc.build(2025, 42, COMMUNES, {**LAU, "CH_CH0001": "Other"}, {"0003", "0004"}, DERIVED)
    with pytest.raises(SystemExit):   # derived unit name not as in the table
        pc.build(2025, 42, COMMUNES, LAU, {"0003", "0004"}, [("CHMERGE2025_1", ["0003", "0004"], "X")])


def test_cantons_matched_by_name_checked_against_their_communes():
    communes = {"0001": ("A", 10), "0002": ("B", 5), "0371": ("C", 7)}
    cantons = [("Zürich", 15, ["0001", "0002"]), ("Bern / Berne", 7, ["0371"])]
    nuts3 = {"Zürich": "CH040", "Bern / Berne": "CH021"}
    lau_nuts = {"CH_CH0001": "CH040", "CH_CH0002": "CH040", "CH_CH0371": "CH021"}
    rows = {r[0]: r[3] for r in pc.canton_rows(22, cantons, nuts3, lau_nuts, communes, set())}
    assert rows == {"CH040": 15, "CH021": 7, "CH04": 15, "CH02": 7}
    with pytest.raises(SystemExit):   # a commune listed under Zürich lies in Bern's NUTS 3
        pc.canton_rows(22, cantons, nuts3, {**lau_nuts, "CH_CH0002": "CH021"}, communes, set())
