"""2021 Isle of Man Census (whole island, one unit) and its outline (geoBoundaries IMN ADM0)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_isle_of_man_census2021 as tim  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "isle_of_man_census2021.csv"
CATALOG = schema.BOUNDARIES_DIR / "IMADM2021.regions.csv"
VARIABLES = {"country_of_birth", "citizenship_country", "ethnicity", "language_at_home", "religion"}


def test_row_regex_keeps_footnote_labels():
    m = tim.ROW.match("Northern Europe7 241 0.3%")
    assert m and m.group(1) == "Northern Europe7" and m.group(2) == "241"
    m = tim.ROW.match("Other 1035 1.2%")
    assert m and m.group(2) == "1035"


def test_by_region_checks_totals():
    lines = ["European", "Isle of Man 10 50%", "Total 10 50%", "African", "Total 0 0%", "Americas", "Total 0 0%",
             "Asian", "Total 0 0%", "Oceanian", "Total 0 0%"]
    assert tim.by_region(lines, "t") == {"Isle of Man": 10}
    with pytest.raises(ValueError):
        tim.by_region(["European", "Isle of Man 10 50%", "Total 11 50%"], "t")


@pytest.mark.skipif(not tim.RAW.is_file(), reason="save the census report by hand (see its SOURCE.md)")
def test_transform_raw():
    df = tim.transform()
    totals = df.groupby("variable")["value"].sum()
    for v in VARIABLES - {"religion"}:
        assert totals[v] == tim.POPULATION
    assert totals["religion"] == 74487   # voluntary question: those who answered
    eth = set(df[df["variable"] == "ethnicity"]["category"])
    assert "White: Other Ethnic Group" in eth and "White" not in eth   # headings are subtotals, left out


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_isle_of_man_census2021.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"]) == {"IM"}
    assert set(df["variable"]) == VARIABLES
    for _, g in df.groupby("variable"):
        assert abs(g["share"].sum() - 1) < 1e-9
    assert (df["value"] > 0).all()
