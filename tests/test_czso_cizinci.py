"""Czechia, ČSÚ foreigners by citizenship (transform_czso_cizinci.py) on the versioned raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_czso_cizinci as tc  # noqa: E402

pytestmark = pytest.mark.skipif(not list(tc.RAW.glob("290038-*data*.zip")), reason="raw ČSÚ files not downloaded")


def test_czechia_foreign_residents_by_citizenship():
    df, labels = tc.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"].str[:2]) == {"CZ"} and set(d["variable"]) == {tc.VARIABLE}
    assert d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict() == \
        {"NUTS0": 1, "NUTS2": 8, "NUTS3": 14}
    for _, g in d.groupby("region_id"):
        assert abs(g["share"].sum() - 1) < 1e-9 and g["category"].is_unique
    # Foreign residents only: no Czech citizens; the kraje add up to Czechia minus the unknown okres.
    assert not d["category"].str.contains("Česk").any()
    cz = d[d["region_id"] == "CZ"]["value"].sum()
    n3 = d[d["level"] == "NUTS3"]["value"].sum()
    assert n3 == d[d["level"] == "NUTS2"]["value"].sum() and 0 < cz - n3 < 0.01 * cz
    # English names for every category; outdated code-list names replaced by the Eurostat ones.
    en = labels[tc.VARIABLE]
    assert set(en) == set(d["category"]) and all(en.values())
    assert en["Severní Makedonie"] == "North Macedonia" and en["Ukrajina"] == "Ukraine"
    assert set(df[~df["region_id"].str.startswith("CZ")]["category"]) == {schema.NO_DATA_CATEGORY}
