"""Tests for the Spain INE annual census transform (nationality and country of birth by municipality, 1 January)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ine_spain_censo_anual as ca  # noqa: E402


def _toy() -> pd.DataFrame:
    rows = []
    for prov, mun, cats in [("", "", {"Total": 10, "Española": 7, "Italia": 3}),
                            ("01 A", "", {"Total": 10, "Española": 7, "Italia": 3}),
                            ("01 A", "01001 X", {"Total": 4, "Española": 4, "Italia": 0}),
                            ("01 A", "01002 Y", {"Total": 6, "Española": 3, "Italia": 3})]:
        rows += [dict(nation="Total Nacional", province=prov, municipality=mun, sex="Total", category=c,
                      year="2026", value=float(v)) for c, v in cats.items()]
    return pd.DataFrame(rows)


def test_municipal_leaves_checks_totals():
    munis = ca.municipal_leaves(_toy(), "citizenship_country")
    assert list(munis.index) == ["01001", "01002"]
    assert munis.loc["01002", "Italia"] == 3
    bad = _toy()
    bad.loc[(bad["municipality"] == "01002 Y") & (bad["category"] == "Italia"), "value"] = 2.0
    with pytest.raises(ValueError):
        ca.municipal_leaves(bad, "citizenship_country")


@pytest.mark.skipif(not all(any(ca.RAW.glob(f"{t}_total_*.csv.gz")) for t in ca.TABLES.values()),
                    reason="raw INE annual census extracts missing (download_ine_spain_censo_anual.py)")
def test_transform():
    df, labels = ca.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["level"]) == {"LAU"} and d["year"].nunique() == 1
    assert d.groupby("variable")["region_id"].nunique().to_dict() == {"citizenship_country": 8132,
                                                                     "country_of_birth": 8132}
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    madrid = d[(d["region_id"] == "ES_28079")]
    assert "Española" in set(madrid.loc[madrid["variable"] == "citizenship_country", "category"])
    assert "España" in set(madrid.loc[madrid["variable"] == "country_of_birth", "category"])
    assert labels["citizenship_country"]["Otros países de Sudamérica"] == "Other South American countries"
