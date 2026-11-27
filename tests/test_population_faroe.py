"""Total population of the Faroe Islands and its regions (Phase 0c F2): parsing of Hagstova IB01035."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_hagstova_population as fo  # noqa: E402


def _ds(total: int = 28, mode: str = "Observed") -> dict:
    labels = {"9999": "Total Faroe Islands", **{c: lab for c, (_, lab) in fo.REGIONS.items()}}
    one = lambda code, label: {"category": {"index": {code: 0}, "label": {code: label}}}  # noqa: E731
    return {"id": ["value mode", "sex", "age", "region", "month"], "size": [1, 1, 1, 8, 1],
            "dimension": {"value mode": one("OBS", mode), "sex": one("TOTAL", "Total (sex)"),
                          "age": one("TOTAL", "Total (age)"), "month": one("2026M10", "2026M10"),
                          "region": {"category": {"index": {c: i for i, c in enumerate(labels)}, "label": labels}}},
            "value": [total, 1, 2, 3, 4, 5, 6, 7]}


def test_parse_country_and_regions_with_streymoy_summed():
    df = fo.parse(_ds())
    got = {(r.boundary_version, r.region_id): r.population for r in df.itertuples()}
    assert got[("FOADM2026", "FO")] == 28
    assert got[("FOSYS2026", "FO-ST")] == 3 + 4  # north (4300) + south (4700), in REGIONS order
    assert len(df) == 7 and set(df["year"]) == {2026}


def test_regions_must_add_up_to_the_total():
    with pytest.raises(SystemExit):
        fo.parse(_ds(total=29))


def test_only_the_observed_series_is_accepted():
    with pytest.raises(SystemExit):
        fo.parse(_ds(mode="Trend"))
