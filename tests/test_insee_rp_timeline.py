"""Older years for the timeline (QUESTIONS.md Q84): France, INSEE censuses RP 2008, 2013 and 2018."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_insee_rp_timeline as fr  # noqa: E402


@pytest.fixture(scope="module")
def data():
    if not fr.have_raw():
        pytest.skip("run download_insee_rp_timeline.py")
    return fr.transform()


def test_france_timeline(data):
    df, labels = data
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert sorted(d["year"].unique()) == [2008, 2013, 2018]
    assert (d["source_id"] == "france/insee_rp_timeline").all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    nat = d[(d["region_id"] == "FR") & (d["variable"] == "citizenship_country")].groupby("year")["value"].sum().round()
    assert nat[2008] == 63961859 and nat[2013] == 65564756 and nat[2018] == 66732538
    # metropolitan departments only: the overseas departments are in the France total, not on their own
    n3 = d[(d["level"] == "NUTS3") & (d["variable"] == "country_of_birth")]
    assert n3.groupby("year")["region_id"].nunique().eq(96).all() and not n3["region_id"].str.startswith("FRY").any()
    assert set(d.loc[d["variable"] == "citizenship", "level"]) == {"LAU"}
    lau = d[d["level"] == "LAU"].groupby("year")["region_id"].nunique()
    assert lau[2008] < lau[2013] < lau[2018] <= 34946          # communes merged since each census stay 'no data'
    paris = d[(d["region_id"] == "FR_75056") & (d["year"] == 2018)].set_index("category")["value"].round()
    assert paris["Étrangers"] == 310145
    assert labels["citizenship_country"]["Algériens"] == "Algeria"
    assert labels["country_of_birth"]["Non immigrés"] == "Non-immigrant"
