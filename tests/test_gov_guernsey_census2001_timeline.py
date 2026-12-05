"""2001 Guernsey Census Report (timeline): parsing of Table 4 and the processed output."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import transform_gov_guernsey_census2001_timeline as g  # noqa: E402

FIGURES = ["10 5 15", "1 1", "2 2", "1 1 2", "3 3", "1 1", "2 2", "1 1", "1 1", "4 4",
           " ".join(["2"] * 14 + ["4", "32"])]


def lines(figures: list[str]) -> list[str]:
    return ["Page 87", "Count", *figures, *g.COUNTRIES, "COUNTRY", "Total", "1980", "1990 1991 1992"]


def test_parse_reads_total_column():
    items, total = g.parse(lines(FIGURES))
    assert total == 32 and items["Guernsey"] == 15 and items["Other"] == 4
    assert sum(items.values()) == total


def test_parse_rejects_row_that_does_not_add_up():
    bad = list(FIGURES)
    bad[0] = "10 5 16"
    with pytest.raises(ValueError):
        g.parse(lines(bad))


@pytest.mark.skipif(not g.have_raw(), reason="run pipeline/download_gov_guernsey_census2001_timeline.py")
def test_real_report():
    df, _ = g.transform()
    data = df[df["category"] != "no data"]
    assert data["value"].sum() == 59807
    assert data.set_index("category")["value"]["Guernsey"] == 38485
    assert set(df.loc[df["category"] == "no data", "region_id"]) == {"GG-ALD", "GG-SRK"}
