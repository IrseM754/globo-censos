"""Tests for the ASARB 2020 U.S. Religion Census transform."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_asarb_usrc as usrc  # noqa: E402

NAN = float("nan")


def _groups(rows):
    return pd.DataFrame(rows, columns=["StateCode", "Group Name", "Adherents"])


def _summary(rows):
    return pd.DataFrame(rows, columns=["State Code", "Adherents"])


def test_state_partition_skips_empty_and_zero_groups():
    g = _groups([["01", "Catholic Church", 60], ["01", "Alliance of Baptists", NAN],
                 ["01", "Advent Christian Church", 0], ["01", "United Methodist Church", 40],
                 ["Totals", None, 100]])
    s = _summary([["01", 100], ["Totals", 100]])
    out = usrc.level_rows("state", g, s)
    al = out[out["region_id"] == "01"].set_index("category")
    assert set(al.index) == {"Catholic Church", "United Methodist Church"}
    assert al.loc["Catholic Church", "share"] == pytest.approx(0.6)
    # Every other catalog state is an explicit gap.
    others = out[out["region_id"] != "01"]
    assert (others["category"] == schema.NO_DATA_CATEGORY).all()
    assert others["region_id"].nunique() == 55


def test_partition_must_match_published_total():
    g = _groups([["01", "Catholic Church", 60]])
    s = _summary([["01", 100]])
    with pytest.raises(ValueError):
        usrc.level_rows("state", g, s)


def test_zero_total_region_is_no_data():
    g = _groups([["02", "Catholic Church", 5]])
    s = _summary([["01", 0], ["02", 5]])
    out = usrc.level_rows("state", g, s)
    assert out.loc[out["region_id"] == "01", "category"].tolist() == [schema.NO_DATA_CATEGORY]
