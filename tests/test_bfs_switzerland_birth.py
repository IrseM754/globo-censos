"""Switzerland, STATPOP by canton and country of birth (FSO table px-x-0103010000_425)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_bfs_switzerland_birth as ch  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not ch.have_raw(), reason="run download_bfs_switzerland_birth.py (raw files not versioned)")
def test_switzerland_birth():
    df, labels = ch.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"country_of_birth"} and d["year"].nunique() == 1
    by_level = d.groupby("level")["region_id"].nunique()
    assert by_level["NUTS0"] == 1 and by_level["NUTS2"] == 7 and by_level["NUTS3"] == 26
    totals = d.groupby("level")["value"].sum()
    assert totals["NUTS0"] == totals["NUTS2"] == totals["NUTS3"]          # cantons and regions add up to Switzerland
    country = d[d["region_id"] == "CH"].set_index("category")["value"]
    assert country.idxmax() == "Switzerland" and "Country of birth - total" not in country.index
    # Région lémanique = Vaud + Valais + Genève, category by category
    lem = d[d["region_id"] == "CH01"].set_index("category")["value"]
    parts = d[d["region_id"].isin(["CH011", "CH012", "CH013"])].groupby("category")["value"].sum()
    assert lem.to_dict() == parts.to_dict()
    assert all(labels["country_of_birth"].get(c) for c in set(d["category"]))
