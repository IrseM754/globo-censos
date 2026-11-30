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


import transform_bfs_switzerland_timeline as ch  # noqa: E402
import transform_ine_spain_ecp_timeline as es  # noqa: E402


@pytest.mark.skipif(not (ch.RAW / "2011").is_dir(), reason="run download_bfs_switzerland_timeline.py")
def test_switzerland():
    d = _check(ch.transform(), [2011, 2016, 2021], "switzerland/")
    lau = d[d["level"] == "LAU"]
    counts = lau.groupby(["variable", "year"])["region_id"].nunique()
    assert counts.nunique() == 1 and counts.iloc[0] > 2000            # FSO recalculates every year on today's communes


@pytest.mark.skipif(not (es.RAW / "2011").is_dir(), reason="run download_ine_spain_ecp_timeline.py")
def test_spain():
    df, labels = es.transform()
    d = _check(df, [2006, 2011, 2016, 2021], "espana/")
    es3 = d[(d["level"] == "NUTS3") & d["region_id"].str.startswith("ES")]
    assert es3.groupby(["variable", "year"])["region_id"].nunique().eq(49).all()   # as the base source: island provinces split in NUTS3 stay "no data"
    assert "UE28 sin España" in labels["country_of_birth"]           # older years publish EU-28 groups
