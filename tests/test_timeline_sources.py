"""Older years for the timeline (QUESTIONS.md Q84): Sweden (SCB) and Denmark (DST)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_dst_denmark_timeline as dk  # noqa: E402
import transform_scb_sweden_timeline as se  # noqa: E402


def _check(df, years, source_prefix):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert sorted(d["year"].unique()) == years
    assert d["source_id"].str.startswith(source_prefix).all() and d["source_id"].str.endswith("_timeline").all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    return d


@pytest.mark.skipif(not (se.RAW / "FolkmRegFlandK_2011.json").is_file(), reason="run download_scb_sweden_timeline.py")
def test_sweden():
    df, _ = se.transform()
    d = _check(df, [2006, 2011, 2016, 2021], "sverige/")
    lau = d[(d["level"] == "LAU") & (d["variable"] == "country_of_birth")]
    assert lau.groupby("year")["region_id"].nunique().eq(290).all()      # Knivsta exists in every year kept
    se_total = d[(d["region_id"] == "SE") & (d["variable"] == "country_of_birth")].groupby("year")["value"].sum()
    assert se_total[2006] < se_total[2021]


@pytest.mark.skipif(not (dk.RAW / "dst_folk1b_timeline" / "FOLK1B_2011.csv").is_file(),
                    reason="run download_dst_denmark_timeline.py")
def test_denmark():
    df, _ = dk.transform()
    d = _check(df, [2011, 2016, 2021], "danmark/")
    assert d[d["level"] == "LAU"].groupby(["variable", "year"])["region_id"].nunique().eq(99).all()   # the 98 municipalities and Christiansø (LAU 2024)
