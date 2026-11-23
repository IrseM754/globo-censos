"""Georgia 2014 census (Geostat) and the first-level geometry (Geostat via OCHA COD-AB)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_georgia_regions as tb  # noqa: E402
import transform_geostat_georgia as tg  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "georgia_geostat_census2014.csv"
CATALOG = schema.BOUNDARIES_DIR / "GEADM2019.regions.csv"


def _dataset(values, status):
    """Tiny JSON-stat v1 dataset: 2 regions x Urban/Rural (Total only) x 3 categories."""
    return {"dimension": {"id": ["Regions", "Urban/Rural", "ethnicity"], "size": [2, 1, 3],
                          "Regions": {"category": {"index": {"0": 0, "1": 1}, "label": {"0": "GEORGIA", "1": "Guria"}}},
                          "Urban/Rural": {"category": {"index": {"0": 0}, "label": {"0": "Total"}}},
                          "ethnicity": {"category": {"index": {"0": 0, "1": 1, "2": 2},
                                                     "label": {"0": "Total", "1": " Georgians", "2": "Other"}}}},
            "value": values, "status": status}


def test_cube():
    regions, cats, cells = tg.cube(_dataset([10, 7, 3, 5, 5, None], {"5": "..."}), "Urban/Rural")
    assert regions == [("0", "GEORGIA"), ("1", "Guria")]
    assert cats[1] == ("1", "Georgians")  # labels are stripped
    assert cells[1, 2] == (None, "...") and cells[0, 0] == (10, "")
    with pytest.raises(ValueError):
        tg.cube(_dataset([10, 7, 3, 5, 5, None], {}), "Sex")


def test_units():
    assert len(tb.CENSUS_NAMES) == 11 and not tb.NOT_ENUMERATED & set(tb.CENSUS_NAMES)


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_geostat_georgia.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    assert set(df["region_id"]) == set(cat["region_id"])
    modes = {("culture", "ethnicity"), ("language", "mother_tongue"), ("religion", "religion")}
    assert set(zip(df["layer"], df["variable"])) == modes
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(nd["region_id"]) == tb.NOT_ENUMERATED and len(nd) == 2 * len(modes)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    totals = data.groupby(["region_id", "variable"])["value"].sum().unstack()
    # every mode adds up to the same permanent population of the region, and to Georgia's 3 713 804
    assert (totals.nunique(axis=1) == 1).all()
    assert totals["religion"].sum() == 3713804
    # suppressed cells only ever add up to a few persons per region
    hidden = data[data["category"] == tg.NOT_PUBLISHED]
    assert len(hidden) and hidden["value"].max() <= 10 * 13
