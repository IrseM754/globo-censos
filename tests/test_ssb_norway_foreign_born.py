"""SSB 05185 (Norway, foreign-born by country of birth) -> common format (QUESTIONS.md Q71 = 1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ssb_norway_foreign_born as t  # noqa: E402


@pytest.mark.skipif(not (t.RAW / "05185.json").is_file(), reason="run pipeline/download_ssb_norway_foreign_born.py")
def test_transform():
    df = t.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"NO"} and set(d["level"]) == {"NUTS0"}
    assert set(d["variable"]) == {"foreign_born_country_of_birth"}
    assert abs(d["share"].sum() - 1) < 1e-9
    assert "Norway" not in set(d["category"]) and "Poland" in set(d["category"])
    assert (df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"] != "NO").all()
