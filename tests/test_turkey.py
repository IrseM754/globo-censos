"""Turkey (Eastern Thrace) population by place of birth status (TurkStat ADNKS register)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_tuik_turkey as tt  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "turkey_tuik_adnks.csv"
CATS = ["Total", "Born in the province of residence", "Born in a different province", "Born abroad",
        "Birthplace unknown", "Born abroad (%)"]


def _dataset(cells: dict) -> dict:
    """JSON-stat like the TurkStat data browser: sparse string values; cells {(unit, cat index): value}."""
    def dim(codes, labels=None):
        return {"category": {"index": codes, "label": dict(zip(codes, labels or codes))}}
    units = ["_T", "TR100", "TR211", "TR212", "TR213"]
    cat_codes = ["_T", "1", "2", "3", "4", "7"]
    ds = {"id": ["REF_AREA", "IKAMET_YERI", "DOGUM_YERI_DURUM", "ADNKS_GOSTERGE", "TIME_PERIOD"],
          "size": [1, len(units), len(cat_codes), 2, 2],
          "dimension": {"REF_AREA": dim(["TR"]), "IKAMET_YERI": dim(units),
                        "DOGUM_YERI_DURUM": dim(cat_codes, CATS),
                        "ADNKS_GOSTERGE": dim(["NUFUS", "NUFUS_ORAN"], ["Population", "Population ratio (%)"]),
                        "TIME_PERIOD": dim(["2024", "2025"])},
          "value": {}}
    for (u, c), v in cells.items():
        i = ((units.index(u) * len(cat_codes) + c) * 2 + 0) * 2 + 1   # NUFUS, 2025
        ds["value"][str(i)] = str(v)
    return ds


def _cells(fix=None):
    cells = {}
    for u in ("TR211", "TR212", "TR213"):
        cells.update({(u, 0): 100, (u, 1): 60, (u, 2): 30, (u, 3): 10, (u, 4): 0, (u, 5): 10})
    cells.update(fix or {})
    return cells


def test_transform():
    df, year = tt.transform(_dataset(_cells()))
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert year == 2025 and set(d["region_id"]) == set(tt.THRACE)
    assert set(d["category"]) == {"Born in the province of residence", "Born in a different province", "Born abroad"}
    assert "TR100" in set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"])
    assert abs(d[d["region_id"] == "TR211"]["share"].sum() - 1) < 1e-9


def test_partition_must_add_up():
    with pytest.raises(ValueError, match="add up"):
        tt.transform(_dataset(_cells({("TR212", 3): 11})))


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_tuik_turkey.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"TR211", "TR212", "TR213"}
    assert set(zip(df["layer"], df["variable"], df["level"])) == {("culture", "place_of_birth", "NUTS3")}
    assert ((d.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
