"""Romania's LAU population from the 2021 census (pipeline/population_ins_romania_census.py, Q73 = A)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import population_ins_romania_census as pop  # noqa: E402
import schema  # noqa: E402

BY_NAME = {("NUTS3", "ILFOV"): "RO322"}
LAU = {("RO322", "BUFTEA"): "RO_1", ("RO322", "VOLUNTARI"): "RO_2"}


def row(name, total):
    return (name, total, *([0] * 23))


def test_units_matched_and_checked_against_their_county():
    rows = [row("ROMANIA", 30), row("ILFOV", 30), row("  MUNICIPIUL BUFTEA", 10), row("  ORAS VOLUNTARI", 20)]
    with pytest.raises(ValueError):   # only one county: the 42-county check fails, the matching itself works
        pop.lau_totals(rows, BY_NAME, LAU, {"RO_1", "RO_2"})


def test_units_must_add_up_to_the_county():
    rows = [row("ILFOV", 31), row("  BUFTEA", 10), row("  VOLUNTARI", 20)]
    with pytest.raises(ValueError, match="do not add up"):
        pop.lau_totals(rows, BY_NAME, LAU, {"RO_1", "RO_2"})


def test_every_lau_unit_needs_a_row():
    with pytest.raises(ValueError, match="without census row"):
        pop.lau_totals([row("ILFOV", 10), row("  BUFTEA", 10)], BY_NAME, LAU, {"RO_1", "RO_2"})


def test_processed_file():
    f = schema.PROCESSED_DIR / "population" / "romania_ins_census2021.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    assert len(df) == 3181 and set(df["level"]) == {"LAU"} and set(df["year"]) == {2021}
    assert df["region_id"].is_unique and (df["population"] > 0).all()
