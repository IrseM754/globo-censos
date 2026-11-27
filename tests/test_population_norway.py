"""Total population of Norway, its counties and municipalities (Phase 0c F2) from SSB 07459."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_ssb_norway as pn  # noqa: E402

VALUES = {"0": ("The whole country", 30), "03": ("Oslo - Oslove", 20), "31": ("Østfold", 10),
          "0301": ("Oslo - Oslove", 20), "3114": ("Våler (Østfold)", 10)}
LAU = {"NO_0301": "Oslo", "NO_3114": "Våler (Viken)"}
COUNTIES = {"03": "NO081", "31": "NO082"}


def test_country_counties_and_municipalities():
    df = pn.build(2026, VALUES, LAU, COUNTIES)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["NO_0301", "LAU", 20], ["NO_3114", "LAU", 10],
        ["NO", "NUTS0", 30], ["NO08", "NUTS2", 30], ["NO081", "NUTS3", 20], ["NO082", "NUTS3", 10]]
    assert set(df["year"]) == {2026}


def test_name_forms():
    assert pn.same_name("Kárásjohka - Karasjok", "Kárášjohka/Karasjok")
    assert not pn.same_name("Oslo - Oslove", "Bergen")


def test_checks():
    with pytest.raises(SystemExit):   # municipalities do not add up
        pn.build(2026, {**VALUES, "3114": ("Våler (Østfold)", 11)}, LAU, COUNTIES)
    with pytest.raises(SystemExit):   # a municipality missing from the table
        pn.build(2026, VALUES, {**LAU, "NO_1101": "Eigersund"}, COUNTIES)
    with pytest.raises(SystemExit):   # name mismatch
        pn.build(2026, VALUES, {**LAU, "NO_0301": "Bergen"}, COUNTIES)
    with pytest.raises(SystemExit):   # two counties on one NUTS 3 unit
        pn.build(2026, VALUES, LAU, {"03": "NO081", "31": "NO081"})
