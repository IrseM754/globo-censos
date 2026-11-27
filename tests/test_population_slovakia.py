"""Total population of Slovakia, its NUTS regions and municipalities (Phase 0c F2) from STATdata om7003rr/om7101rr."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_susr_slovakia as ps  # noqa: E402

KRAJE = {f"SK0{i}": 10 for i in ("10", "21", "22", "23", "31", "32", "41", "42")}
TOTALS = {"SK0": 80, "SK01": 10, "SK02": 30, "SK03": 20, "SK04": 20, **KRAJE, "SK0101": 3, "URBN": 50}
VALUES = {"SK0": ("Slovenská republika", 30), "SK0101": ("Okres Bratislava I", 30),
          "SK0101528595": ("Bratislava - mestská časť Staré Mesto", 20),
          "SK0211503827": ("Jánovce, okes Galanta", 10)}
LAU = {"SK_528595": "Bratislava - mestská časť Staré Mesto", "SK_503827": "Jánovce (okres Galanta)"}


def test_nuts_levels_only():
    df = ps.build_nuts(2025, TOTALS)
    assert len(df) == 13 and set(df["source_id"]) == {"slovensko/susr_register"}
    assert df.loc[df["region_id"] == "SK", "population"].item() == 80
    assert "SK0101" not in set(df["region_id"]) and "URBN" not in set(df["region_id"])
    with pytest.raises(SystemExit):   # kraje do not add up
        ps.build_nuts(2025, {**TOTALS, "SK010": 11})


def test_municipalities():
    df = ps.build_munis(2025, VALUES, LAU)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["SK_503827", "LAU", 10], ["SK_528595", "LAU", 20]]
    with pytest.raises(SystemExit):   # does not add up
        ps.build_munis(2025, {**VALUES, "SK0": ("Slovenská republika", 31)}, LAU)
    with pytest.raises(SystemExit):   # a municipality missing from the table
        ps.build_munis(2025, VALUES, {**LAU, "SK_500011": "Banská Bystrica"})
    with pytest.raises(SystemExit):   # name mismatch
        ps.build_munis(2025, VALUES, {**LAU, "SK_503827": "Zálesie (okres Senec)"})
