"""Austria, religion 2021 (Statistik Austria, Microcensus additional questions) by Bundesland."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statistik_austria_religion2021 as at  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not at.RAW.is_file(), reason="run download_statistik_austria_religion2021.py")
def test_austria_religion2021():
    df, labels = at.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2021} and set(d["variable"]) == {"religion"}
    assert set(d["region_id"]) == {"AT", "AT11", "AT12", "AT13", "AT21", "AT22", "AT31", "AT32", "AT33", "AT34"}
    country = d[d["region_id"] == "AT"].set_index("category")
    assert round(country["value"].sum()) == 8935839                      # Gesamtbevölkerung, thousands x 1000
    assert round(country.loc["Römisch-katholisch", "share"], 4) == 0.5521
    assert round(country.loc["Keiner Religion, Konfession oder Glaubensgemeinschaft angehörig", "share"], 4) == 0.2236
    assert "Christentum" not in country.index                            # the subtotal is not a category
    rest = country.loc[at.REST, "value"]                                 # Christentum minus its three published parts
    assert round(rest) == round(6093730.658406162 - 4933332.991583783 - 340291.8361805024 - 436667.5693175303)
    lands = d[d["level"] == "NUTS2"]
    assert round(lands["value"].sum()) == 8935839                        # the Bundesländer add up to Austria
    vienna = lands[lands["region_id"] == "AT13"].set_index("category")["share"]
    assert vienna.idxmax() == "Keiner Religion, Konfession oder Glaubensgemeinschaft angehörig"
    assert all(labels["religion"].get(c) for c in set(d["category"]))
