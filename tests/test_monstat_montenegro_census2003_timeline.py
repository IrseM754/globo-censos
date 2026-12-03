"""Montenegro 2003 census (MONSTAT books 1 and 3) for the timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_monstat_montenegro_census2003_timeline as t  # noqa: E402


def test_latin():
    assert t.latin("Њемачки") == "Njemački" and t.latin("Остали језици") == "Ostali jezici"
    assert t.latin("Исламска") == "Islamska" and t.latin("Мађарски") == "Mađarski"


def test_check_header():
    text = "TITLE\n  Ислам- Ал-  Друге\n  ска    бан-  вјеро-\n         ски   испо-\n               вјести\n"
    t.check_header(text, "TITLE", ["Исламска", "Албански", "Друге вјероисповјести"])
    with pytest.raises(ValueError):
        t.check_header(text, "TITLE", ["Католичка"])


def test_country_row_pattern():
    assert t.NUM.match("Republika Crna Gora   620145 267669 198414").group(2).split() == ["620145", "267669", "198414"]
    assert t.NUM.match("Republika Crna Gora   100.00   43.16").group(2).split() == ["100.00", "43.16"]
    assert t.NUM.match("                       Republika Crna Gora") is None


def test_lists():
    assert len(t.ETHNICITY) == 19 and len(t.RELIGION) == 10 and len(t.MOTHER_TONGUE) == 13
    assert set(t.EN_FALLBACK) <= set(t.RELIGION) | set(t.MOTHER_TONGUE)


@pytest.mark.skipif(not t.have_raw(), reason="run pipeline/download_monstat_montenegro_census2003_timeline.py")
def test_transform():
    df, labels = t.transform()
    assert (df["year"] == 2003).all() and (df["source_id"] == t.SOURCE_ID).all()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(data["region_id"]) == set(t.REGIONS)
    assert set(zip(data["layer"], data["variable"])) == {
        ("culture", "ethnicity"), ("religion", "religion"), ("language", "mother_tongue")}
    totals = data.groupby(["region_id", "variable"])["value"].sum()
    assert totals.nunique() == 1   # the three tables give the same population
    assert (data.groupby(["region_id", "variable"])["share"].sum() - 1).abs().max() < 1e-9
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert not set(nd["region_id"]) & set(t.REGIONS) and set(nd["level"]) <= set(t.REGIONS.values())
    assert set(labels) == {"ethnicity", "religion", "mother_tongue"}
    for variable, names in labels.items():
        assert set(data.loc[data["variable"] == variable, "category"]) <= set(names)
        assert all(names.values())
