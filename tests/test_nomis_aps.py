"""ONS Annual Population Survey 2025-26 (Nomis NM_17_5) -> common format (QUESTIONS.md Q62 = A, Q83 = A)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_nomis_aps as t  # noqa: E402


@pytest.mark.skipif(not (t.RAW_DIR / f"nm_17_5_ethnicity_{t.PERIOD_SLUG}.csv").is_file(), reason="run pipeline/download_nomis_aps_birth_nationality.py")
def test_transform():
    df = t.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"country_of_birth_aps", "citizenship_aps", "ethnicity_aps"}
    assert set(d["year"]) == {2026}
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    assert d["region_id"].str[0].isin(["E", "W", "S"]).all()          # no Northern Ireland in the APS file
    n = d.groupby("variable")["category"].nunique()
    assert n["country_of_birth_aps"] == n["citizenship_aps"] == 5      # 4 published groups + suppressed residual
    assert n["ethnicity_aps"] == 8                                     # 6 groups + suppressed + unplaced remainder
    camden = d[(d["region_id"] == "E09000007") & (d["variable"] == "ethnicity_aps")].set_index("category")["share"]
    assert abs(camden[t.REMAINDER] - 0.02) < 1e-9                       # 238,100 of 243,000 placed in the 6 groups
    nd = set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"])
    assert {r for r in nd if r.startswith("N")}                       # Northern Ireland: explicit no data


def test_display_label():
    assert t.display_label("Percentage of population who are white not UK born") == "White, not UK born"
    assert t.display_label("Percentage of population who are ethnic minority UK national") == "Ethnic minority, UK national"
    assert t.display_label("% of white - aged 16+") == "White"
    assert t.display_label("Percentage of population aged 16+ who are Pakistani/Bangladeshi") == "Pakistani or Bangladeshi"
    assert t.display_label("Percentage of population aged 16+ who are of other ethnic group") == "Other ethnic group"
