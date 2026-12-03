"""UK nation level (QUESTIONS.md Q122): re-coded ITL1 nations, published England total, 'no data' gaps."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import uk_nation  # noqa: E402


def _row(rid, level, bv, cat, value, share, variable="religion"):
    return dict(region_id=rid, level=level, boundary_version=bv, year=2021, layer="religion", variable=variable,
                category=cat, value=value, share=share, source_id="uk/test")


def _source() -> pd.DataFrame:
    rows = [_row("TLC", "ITL1", "UKITL2021", "Christian", 6, 0.6), _row("TLC", "ITL1", "UKITL2021", "Muslim", 4, 0.4),
            _row("TLL", "ITL1", "UKITL2021", "Christian", 3, 1.0),
            _row("TLM", "ITL1", "UKITL2021", schema.NO_DATA_CATEGORY, None, None),
            _row("TLN", "ITL1", "UKITL2021", schema.NO_DATA_CATEGORY, None, None),
            _row("W06000001", "local_authority", "UKLAD2023", "Christian", 1, 1.0)]
    return schema.coerce(pd.DataFrame(rows))


def test_nation_rows_recode_whole_nations_and_leave_england_without_published_total():
    out = uk_nation.nation_rows(_source())
    assert set(out["level"]) == {"nation"} and set(out["boundary_version"]) == {"UKCTRY2023"}
    assert set(out["region_id"]) == set(uk_nation.NATIONS)
    wales = out[out["region_id"] == uk_nation.WALES]
    assert list(wales["category"]) == ["Christian"] and wales["value"].iloc[0] == 3
    # England is never summed from its regions (TLC here): without a published total it is 'no data'
    eng = out[out["region_id"] == uk_nation.ENGLAND]
    assert list(eng["category"]) == [schema.NO_DATA_CATEGORY] and eng["value"].isna().all()
    assert set(out[out["region_id"] == uk_nation.SCOTLAND]["category"]) == {schema.NO_DATA_CATEGORY}


def test_nation_rows_use_the_published_england_total():
    eng = pd.DataFrame(uk_nation.england_rows(100, {"Christian": 70, "Muslim": 30, "Sikh": 0}, "religion",
                                              "religion", 2021, "uk/test"), columns=schema.COLUMNS)
    out = uk_nation.nation_rows(_source(), eng)
    e = out[out["region_id"] == uk_nation.ENGLAND].set_index("category")
    assert dict(e["value"]) == {"Christian": 70, "Muslim": 30}  # zeros not written
    assert e["share"].sum() == pytest.approx(1)
    assert not out.duplicated(["region_id", "layer", "variable", "year", "category"]).any()


def test_england_rows_must_be_at_the_nation_level():
    bad = pd.DataFrame([_row("TLC", "ITL1", "UKITL2021", "Christian", 1, 1.0)])
    with pytest.raises(ValueError):
        uk_nation.nation_rows(_source(), bad)


@pytest.mark.skipif(not (schema.PROCESSED_DIR / "uk_ons_census2021_ew.parquet").exists(), reason="no processed data")
def test_processed_england_2021_is_the_published_country_row():
    df = pd.read_parquet(schema.PROCESSED_DIR / "uk_ons_census2021_ew.parquet")
    n = df[(df["level"] == "nation") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(n["region_id"]) == {uk_nation.ENGLAND, uk_nation.WALES}
    assert (n.groupby("variable")["region_id"].nunique() == 2).all()
