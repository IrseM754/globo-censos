"""Portugal, INE annual estimates by nationality (transform_ine_portugal.py) on the versioned raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_portugal as tp  # noqa: E402

pytestmark = pytest.mark.skipif(not (tp.RAW / f"{tp.VARCD}.PT.json").is_file(), reason="raw INE files not downloaded")


def test_portugal_whole_population_by_nationality():
    df, labels = tp.transform()
    pt = df[(df["region_id"] == "PT") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(pt["level"]) == {"NUTS0"} and set(pt["year"]) == {2025}
    assert abs(pt["share"].sum() - 1) < 1e-9
    # Portuguese nationals are included (whole resident population, not foreign residents only).
    assert "Portugal" in set(pt["category"])
    assert pt["category"].is_unique
    # Every category has an English name from INE's English edition.
    assert set(labels[tp.VARIABLE]) == set(pt["category"])
    others = df[df["region_id"] != "PT"]
    assert set(others["category"]) == {schema.NO_DATA_CATEGORY}
