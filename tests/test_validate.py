import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import validate as v  # noqa: E402


def row(region="01001", cat="A", value=60, share=0.6, sid="us/acs", **kw):
    d = dict(region_id=region, level="county", boundary_version="TIGER2020", year=2022,
             layer="culture", variable="ethnic_origin", category=cat, value=value,
             share=share, source_id=sid)
    d.update(kw)
    return d


@pytest.fixture
def raw(tmp_path):
    p = tmp_path / "us" / "acs"
    p.mkdir(parents=True)
    (p / "SOURCE.md").write_text("x")
    return tmp_path


def good():
    return pd.DataFrame([row(cat="A"), row(cat="B", value=40, share=0.4)])


def test_valid(raw):
    cat = {("TIGER2020", "county"): {"01001"}}
    assert v.validate(good(), cat, raw) == []


def test_sum_not_one(raw):
    df = good()
    df.loc[1, "share"] = 0.2
    assert any("sum to" in e for e in v.validate(df, None, raw))


def test_duplicates(raw):
    df = pd.concat([good(), good().iloc[:1]])
    assert any("duplicate" in e for e in v.validate(df, None, raw))


def test_missing_source(raw):
    df = good()
    df["source_id"] = "us/other"
    assert any("SOURCE.md" in e for e in v.validate(df, None, raw))


def test_unknown_region_and_missing_region(raw):
    cat = {("TIGER2020", "county"): {"01001", "01003"}}
    errs = v.validate(good(), cat, raw)
    assert any("neither data nor a 'no data' mark" in e for e in errs)
    df = good()
    df["region_id"] = "99999"
    assert any("invalid region_id" in e for e in v.validate(df, cat, raw))


def test_explicit_no_data_covers_region(raw):
    cat = {("TIGER2020", "county"): {"01001", "01003"}}
    nd = row(region="01003", cat=schema.NO_DATA_CATEGORY, value=None, share=None)
    df = pd.concat([good(), pd.DataFrame([nd])])
    assert v.validate(df, cat, raw) == []


def test_no_data_must_be_empty(raw):
    nd = row(cat=schema.NO_DATA_CATEGORY, value=5, share=0.1, region="01003")
    df = pd.concat([good(), pd.DataFrame([nd])])
    assert any("never estimated" in e for e in v.validate(df, None, raw))


def test_categories_listed():
    entry_a = dict(original="A", en="A", status="ok")
    entry_b = dict(original="B", en="B", status="ok")
    cfg = {"us/acs": {"ethnic_origin": [entry_a]}}
    errs = v.validate_categories(good(), cfg)
    assert len(errs) == 1 and "'B'" in errs[0]
    cfg["us/acs"]["ethnic_origin"].append(entry_b)
    assert v.validate_categories(good(), cfg) == []


def test_bad_layer_and_missing_columns(raw):
    df = good()
    df["layer"] = "wealth"
    assert any("invalid layers" in e for e in v.validate(df, None, raw))
    assert any("Missing" in e for e in v.validate(good().drop(columns=["share"]), None, raw))


def test_regions_may_have_different_years_but_one_each(raw):
    """Newest release per region (Q58): 01001 from 2025, 01003 from 2022 is fine; one region in two years is not."""
    cat = {("TIGER2020", "county"): {"01001", "01003"}}
    newer = pd.DataFrame([row(region="01003", cat="A", year=2025, share=0.5, value=5),
                          row(region="01003", cat="B", year=2025, share=0.5, value=5)])
    assert v.validate(pd.concat([good(), newer]), cat, raw) == []
    both = pd.concat([good(), good().assign(year=2025)])
    assert any("more than one year" in e for e in v.validate(both, cat, raw))


def test_timeline_sources_check_every_year(raw):
    (raw / "us" / "acs_timeline").mkdir()
    (raw / "us" / "acs_timeline" / "SOURCE.md").write_text("x")
    cat = {("TIGER2020", "county"): {"01001"}}
    rows = [row(cat="A", value=1, share=1.0, sid="us/acs_timeline", year=y) for y in (2011, 2016)]
    assert v.validate(pd.DataFrame(rows), cat, raw) == []          # several years per region are allowed
    cat = {("TIGER2020", "county"): {"01001", "01003"}}
    rows.append(row(region="01003", cat="A", value=1, share=1.0, sid="us/acs_timeline", year=2016))
    errs = v.validate(pd.DataFrame(rows), cat, raw)
    assert len(errs) == 1 and "2011" in errs[0]                   # 01003 missing in 2011 only
