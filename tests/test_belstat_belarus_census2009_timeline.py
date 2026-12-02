"""Belarus 2009 census (Belstat) as an older year of the timeline (QUESTIONS.md Q84), with 1999 nationality."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_belstat_belarus_census2009_timeline as by  # noqa: E402


@pytest.mark.skipif(not by.have_raw(), reason="run download_belstat_belarus_census2009_timeline.py")
def test_belarus_2009():
    df, labels = by.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d["source_id"].eq("belarus/belstat_census2009_timeline").all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    assert d.groupby(["variable", "year"])["region_id"].nunique().eq(7).all()
    assert sorted(d[d["variable"] == "ethnicity"]["year"].unique()) == [1999, 2009]
    assert set(d[d["year"] == 1999]["variable"]) == {"ethnicity"}
    tot = d.groupby(["variable", "year"])["value"].sum()
    assert tot[("ethnicity", 2009)] == tot[("mother_tongue", 2009)] == 9503807     # Republic, table 1.1
    assert tot[("ethnicity", 1999)] == 10045237                                     # Republic, table 1.2
    v = d.set_index(["region_id", "year", "variable", "category"])["value"]
    assert v[("BY-HR", 2009, "ethnicity", "Поляки")] == 230810
    assert v[("BY-HR", 1999, "ethnicity", "Поляки")] == 294090
    assert v[("BY-HM", 2009, "language_at_home", "русский")] == 1508669
    assert labels["ethnicity"]["Цыгане"] == "Roma"
