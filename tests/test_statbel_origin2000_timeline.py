"""Belgium, Statbel population by origin and place of birth at 1 January 2000 (timeline start, QUESTIONS.md Q125)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statbel_origin2000_timeline as be  # noqa: E402
import validate  # noqa: E402

pytestmark = pytest.mark.skipif(not be.have_raw(), reason="run download_statbel_origin2000_timeline.py")


def test_belgium_2000():
    df, labels = be.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2000} and (d["source_id"] == "belgique/statbel_origin2000_timeline").all()
    assert set(d["variable"]) == {"citizenship", "country_of_birth"}
    regions = d.groupby("level")["region_id"].nunique()
    assert regions["NUTS0"] == 1 and regions["NUTS2"] == 11        # ten provinces and the Brussels-Capital Region
    assert regions["LAU"] == 563                                   # 581 LAU 2024 communes minus merged / renumbered
    lau = set(d[d["level"] == "LAU"]["region_id"])
    assert "BE_11002" in lau and not {"BE_44083", "BE_12041", "BE_58001"} & lau    # Deinze, Puurs-Sint-Amands, La Louvière
    totals = d.groupby(["variable", "level"])["value"].sum()
    for variable in ("citizenship", "country_of_birth"):
        assert totals[(variable, "NUTS0")] == totals[(variable, "NUTS2")] == 10239085   # population, 1 Jan 2000
    be_ = d[d["region_id"] == "BE"].set_index(["variable", "category"])["value"]
    assert be_[("citizenship", "Non-belge")] == 897110
    assert be_[("citizenship", "Belge d'origine belge")] == 8421599
    assert be_[("country_of_birth", "Né hors Belgique")] == 1057400
    bru = d[d["region_id"] == "BE10"].set_index(["variable", "category"])["value"]
    assert bru[("citizenship", "Non-belge")] == 273613
    assert all(c in labels[v] for v, c in zip(d["variable"], d["category"]))
