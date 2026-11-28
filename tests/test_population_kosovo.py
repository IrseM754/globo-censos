"""Total population of Kosovo and its municipalities (Phase 0c F2): parsing of KAS tab03."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_kas_population as xk  # noqa: E402

UNITS = {"XK_01": "Deçan", "XK_02": "Gjakovë", "XK_03": "Zveqan"}


def _ds(decan: int = 100, labels: tuple[str, ...] = ("Deçan", "Gjakovë", "Zveçan", "Total")) -> dict:
    one = lambda label: {"category": {"index": {"0": 0}, "label": {"0": label}}}  # noqa: E731
    return {"id": ["Viti", "Komuna", "Variabla"], "size": [1, len(labels), 1],
            "dimension": {"Viti": one("2025"),
                          "Variabla": one("Kosovo's total population estimated  (31 December of the chosen year)"),
                          "Komuna": {"category": {"index": {str(i): i for i in range(len(labels))},
                                                  "label": {str(i): t for i, t in enumerate(labels)}}}},
            "value": [decan, 200, 50, 352]}


def test_parse_positions_aliases_and_country_rows():
    df = xk.parse(_ds(), UNITS)
    got = {(r.boundary_version, r.region_id): r.population for r in df.itertuples()}
    assert got == {("NUTS2024", "XK"): 352, ("NUTS2024", "XK00"): 352, ("XKMUN2017", "XK_01"): 100,
                   ("XKMUN2017", "XK_02"): 200, ("XKMUN2017", "XK_03"): 50}
    assert set(df["year"]) == {2025}


def test_municipalities_must_add_up_within_tolerance():
    xk.parse(_ds(decan=105), UNITS)            # 5 persons off: rounding of the estimates
    with pytest.raises(SystemExit):
        xk.parse(_ds(decan=200), UNITS)


def test_name_out_of_order_fails():
    with pytest.raises(SystemExit):
        xk.parse(_ds(labels=("Gjakovë", "Deçan", "Zveçan", "Total")), UNITS)


def test_nuts3_are_sums_of_whole_municipalities():
    df = xk.parse(_ds(), UNITS)
    n3 = xk.nuts3_rows(df, {"XK_01": "XK003", "XK_02": "XK007", "XK_03": "XK003"})
    got = {r.region_id: r.population for r in n3.itertuples()}
    assert got == {"XK003": 150, "XK007": 200}
    assert set(n3["level"]) == {"NUTS3"} and set(n3["boundary_version"]) == {"NUTS2024"}
    assert set(n3["year"]) == {2025}
    with pytest.raises(SystemExit):
        xk.nuts3_rows(df, {"XK_01": "XK003"})


def test_real_correspondence_covers_every_municipality():
    corr = xk.correspondence()
    assert set(corr) == set(xk.catalog())
    assert set(corr.values()) == {f"XK00{i}" for i in range(1, 8)}
