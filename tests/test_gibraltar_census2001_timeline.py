"""Census of Gibraltar 2001 (timeline): parsing of Tables 3 and 4 a-c and the processed output."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import transform_gibraltar_census2001_timeline as g  # noqa: E402

LINES = """Place of Birth
Gibraltar 10 10 1 1 - - - - - - - - 11 11 22
U.K. 1 1 5 5 - - - - - - - - 6 6 12
Morocco - - - - 3 1 - - - - - - 3 1 4
Spain 2 3 - - - - 1 1 - - - - 3 4 7
Other EU - - - - - - - - 2 2 - - 2 2 4
Other - - - - - - - - - - 1 1 1 1 2
TOTAL 13 14 6 6 3 1 1 1 2 2 1 1 26 25 51""".splitlines()


def test_place_of_birth_checks_and_nationality_totals():
    birth, by_nat = g.place_of_birth(LINES)
    assert birth == {"Gibraltar": 22, "U.K.": 12, "Morocco": 4, "Spain": 7, "Other EU": 4, "Other": 2}
    assert by_nat == [27, 12, 4, 2, 4, 2]


def test_place_of_birth_rejects_bad_row():
    bad = list(LINES)
    bad[1] = "Gibraltar 10 10 1 1 - - - - - - - - 11 11 23"
    with pytest.raises(ValueError):
        g.place_of_birth(bad)


@pytest.mark.skipif(not g.have_raw(), reason="run pipeline/download_gibraltar_census2001_timeline.py")
def test_real_report():
    df, labels = g.transform()
    for variable, part in df.groupby("variable"):
        assert part["value"].sum() == 27495, variable
        assert abs(part["share"].sum() - 1) < 1e-9
    assert set(df["year"]) == {2001} and set(df["region_id"]) == {"GI"}
    nat = df[df["variable"] == "citizenship_country"].set_index("category")["value"]
    assert nat["Gibraltarian"] == 22882
    assert labels["religion"]["Moslem"] == "Muslim"
