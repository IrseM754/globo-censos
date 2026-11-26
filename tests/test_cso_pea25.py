"""Ireland, CSO Population and Migration Estimates by citizenship (transform_cso_pea25.py) on the versioned raw file."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cso_pea25 as tc  # noqa: E402

pytestmark = pytest.mark.skipif(not (tc.RAW / f"{tc.TABLE}.json").is_file(), reason="raw CSO file not downloaded")


def test_ireland_whole_population_by_citizenship_group():
    df = tc.transform()
    ie = df[(df["region_id"] == "IE") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(ie["level"]) == {"NUTS0"} and set(ie["year"]) == {2026}
    assert abs(ie["share"].sum() - 1) < 1e-9
    # Whole population: Irish citizens are included, the total itself is not a category.
    assert {"Ireland", "United Kingdom"} <= set(ie["category"])
    assert "All Countries" not in set(ie["category"])
    assert len(ie) == 5 and ie["category"].is_unique
    # Thousands converted to persons.
    assert (ie["value"] % 100 == 0).all() and ie["value"].sum() > 5_000_000
    others = df[df["region_id"] != "IE"]
    assert set(others["category"]) == {schema.NO_DATA_CATEGORY}
