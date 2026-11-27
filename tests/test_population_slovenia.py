"""Total population of Slovenia and its municipalities (Phase 0c F2) from SURS 05C4004S."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_surs_slovenia as ps  # noqa: E402

VALUES = {"0": ("SLOVENIJA", 30), "001": ("Ajdovščina", 20), "213": ("Ankaran/Ancarano", 10)}
LAU = {"SI_001": "Ajdovščina", "SI_213": "Ankaran"}


def test_country_and_municipalities():
    df = ps.build(2026, VALUES, LAU)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["SI_001", "LAU", 20], ["SI_213", "LAU", 10], ["SI", "NUTS0", 30]]
    assert set(df["year"]) == {2026}


def test_checks():
    with pytest.raises(SystemExit):   # does not add up
        ps.build(2026, {**VALUES, "0": ("SLOVENIJA", 31)}, LAU)
    with pytest.raises(SystemExit):   # a municipality missing from the table
        ps.build(2026, VALUES, {**LAU, "SI_002": "Beltinci"})
    with pytest.raises(SystemExit):   # name mismatch
        ps.build(2026, VALUES, {**LAU, "SI_001": "Bled"})
