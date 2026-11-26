"""Slovenia, SURS foreigners by groups of citizenship (transform_surs_slovenia_foreigners.py) on the versioned raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_surs_slovenia_foreigners as t  # noqa: E402


def test_foreign_residents_by_group():
    if not (t.RAW / "05E1018S.sl.json").is_file():
        pytest.skip("raw SURS files not downloaded")
    df, labels = t.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"foreign_citizenship_country"} and d["year"].nunique() == 1
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 2, "NUTS3": 12}
    assert set(d["category"]) <= {"Nekdanja Jugoslavija", "Evropska unija", "Druge države"}
    # Foreign residents only: no Slovenian citizens and no derived category.
    assert not {"Slovenija", "Slovenian citizens"} & set(d["category"])
    sums = d.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # NUTS 3 adds up to Slovenia, and so do the published cohesion regions.
    si = d[d["region_id"] == "SI"]["value"].sum()
    assert d[d["level"] == "NUTS3"]["value"].sum() == si == d[d["level"] == "NUTS2"]["value"].sum()
    assert labels["foreign_citizenship_country"]["Evropska unija"] == "European Union"
