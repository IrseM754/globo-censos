"""Armstat ILCS 2024, country of birth of the whole of Armenia (QUESTIONS.md Q70 = 1)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_armstat_ilcs2024 as t  # noqa: E402

OUT = schema.PROCESSED_DIR / "armenia_armstat_ilcs2024.csv"


def test_processed_table():
    d = pd.read_csv(OUT)
    assert set(d["region_id"]) == {"AM"} and set(d["level"]) == {"NUTS0"}
    assert set(d["boundary_version"]) == {"AMADM2024"} and set(d["year"]) == {2024}
    assert list(d["category"]) == t.CATEGORIES   # as published, Yerevan and the marzes instead of their heading
    assert d["value"].sum() == 3095429
    assert abs(d["share"].sum() - 1) < 1e-9


def test_country_polygon_catalog():
    lines = (schema.BOUNDARIES_DIR / "AMADM2024.regions.csv").read_text(encoding="utf-8").splitlines()
    assert lines[1:] == ["AMADM2024,NUTS0,AM,Republic of Armenia,Armenia,AM"]


@pytest.mark.skipif(not t.TXT.is_file(), reason="raw text not downloaded (not versioned)")
def test_parser_matches_processed():
    d = pd.read_csv(OUT)
    got = t.transform()
    assert list(got["category"]) == list(d["category"]) and list(got["value"]) == list(d["value"])


def test_parser_rejects_changed_layout():
    text = "\n".join([t.TITLE, "Total Population Framework   10   100.0", "Republic of Armenia", "of which:",
                      "Yerevan    5    50.0", "Source: ILCS, 2024 (x)"])
    with pytest.raises(ValueError):
        t.table5(text)
