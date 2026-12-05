"""Eurostat cens_01nscbirth (2001 census round), country of birth for AT, BG, EL, IT, RO and SK, timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_eurostat_cens01_birth_timeline as es  # noqa: E402
import validate  # noqa: E402

LABELS = {"XX": "Xland", "DE": "Germany", "RS_ME": "Serbia and Montenegro", "OTH": "Others", "EUR": "Europe"}


def test_partition():
    # the own code repeats NAT; subtotals (EUR) are left out; a small rest becomes the explicit residual
    values = {"TOTAL": 10000, "NAT": 9000, "XX": 9000, "DE": 600, "RS_ME": 300, "OTH": 95, "EUR": 9900, "FR": None}
    total, items = es.partition("XX", values, LABELS)
    assert total == 10000
    assert items == {"Xland": 9000, "Germany": 600, "Serbia and Montenegro": 300, "Others": 95, es.RESIDUAL: 5}
    with pytest.raises(ValueError, match="differ from the total"):
        es.partition("XX", {**values, "DE": 100}, LABELS)
    with pytest.raises(ValueError, match="not handled"):
        es.partition("XX", {**values, "EX_YU": 5}, LABELS)
    with pytest.raises(ValueError, match="own code"):
        es.partition("XX", {**values, "XX": 8000}, LABELS)


@pytest.mark.skipif(not es.have_raw(), reason="run download_eurostat_cens01_birth_timeline.py")
def test_eurostat_cens01_birth():
    df, labels = es.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert dict(d.groupby("region_id")["year"].first()) == es.YEARS
    totals = d.groupby("region_id")["value"].sum()
    assert totals["AT"] == 8032926 and totals["RO"] == 21680974 and totals["IT"] == 56995744
    at = d[d["region_id"] == "AT"].set_index("category")["value"]
    assert at["Austria"] == 7029527 and at["Serbia and Montenegro"] == 143077 and at[es.RESIDUAL] == 494
    assert es.RESIDUAL not in set(d[d["region_id"] == "IT"]["category"])
    assert all(labels[es.VARIABLE].get(c) for c in set(d["category"]))
