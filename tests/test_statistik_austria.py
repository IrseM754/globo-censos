"""Austria, Statistik Austria population by citizenship and country of birth (transform_statistik_austria.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_statistik_austria as at  # noqa: E402

pytestmark = pytest.mark.skipif(not list(at.RAW.glob("*.ods")), reason="raw workbook not downloaded")


def _row(var: str) -> pd.Series:
    """A synthetic published row: every group = its listed countries + 10."""
    v = {c: 0.0 for c in range(29)}
    for c in list(at.LEAVES) + list(at.LEAVES_BY_VAR[var]):
        v[c] = 100.0
    for group, (inside, _, _) in at.RESTS.items():
        v[group] = 100.0 * len(inside) + 10
    leaves = sum(v[c] for c in list(at.LEAVES) + list(at.LEAVES_BY_VAR[var]))
    v[at.TOTAL] = leaves + 10 * len(at.RESTS)
    v[4] = v[at.TOTAL] - v[at.AUSTRIA]
    v[0], v[1] = "AT", "TEST"
    return pd.Series(v)


@pytest.mark.parametrize("var", list(at.SHEETS))
def test_partition_is_exact_and_rests_are_group_minus_listed(var):
    out = at.partition(_row(var), var)
    assert sum(out.values()) == _row(var)[at.TOTAL]
    for _, name, _ in at.RESTS.values():
        assert out[name] == 10
    assert set(out) == set(at.labels_en(var))


def test_partition_rejects_listed_countries_above_group():
    r = _row("citizenship_country")
    r[8] = 50.0  # EU before 2004 smaller than Germany alone
    with pytest.raises(ValueError):
        at.partition(r, "citizenship_country")


@pytest.fixture(scope="module")
def processed():
    df, labels = at.transform()
    return df, labels


def test_output_levels_shares_and_labels(processed):
    df, labels = processed
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in at.SHEETS:
        g = d[d["variable"] == var]
        n = g.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
        assert n["NUTS0"] == 1 and n["NUTS2"] == 9 and n["NUTS3"] == 35 and n["LAU"] > 2000
        sums = g.groupby("region_id")["share"].sum()
        assert ((sums - 1).abs() < 1e-9).all()
        assert set(g["category"]) <= set(labels[var])
    # Merged municipality on the derived boundary; its LAU 2024 components have no data.
    if (schema.BOUNDARIES_DIR / f"{at.DERIVED_VERSION}.regions.csv").is_file():
        assert set(d.loc[d["boundary_version"] == at.DERIVED_VERSION, "region_id"]) == {"AT_62280"}
        comps = df[df["region_id"].isin(["AT_62252", "AT_62267"])]
        assert set(comps["category"]) == {schema.NO_DATA_CATEGORY}
