"""Bulgaria's population by district and municipality (pipeline/download_nsi_population.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import download_nsi_population as nsi  # noqa: E402
import schema  # noqa: E402


def test_districts_are_told_apart_by_their_sums_and_same_names_resolved_by_district():
    rows = [("Total", 60), ("Varna", 30), ("Byala", 10), ("Varna", 20), ("Ruse", 30), ("Byala", 5), ("Ruse", 25)]
    total, groups = nsi.districts([(n, v) for n, v in rows])
    assert total == 60 and [g[0] for g in groups] == ["Varna", "Ruse"]
    lau = pd.DataFrame({"region_id": ["BG_VAR05", "BG_VAR06", "BG_RSE04", "BG_RSE27"],
                        "name": ["", "", "", ""], "name_en": ["Byala", "Varna", "Byala", "Ruse"]})
    lau_nuts = {"BG_VAR05": "BG331", "BG_VAR06": "BG331", "BG_RSE04": "BG323", "BG_RSE27": "BG323"}
    names = {"BG331": "Varna Province", "BG323": "Ruse Province"}
    out = nsi.build(2025, total, groups, lau, lau_nuts, names).set_index("region_id")["population"]
    assert out["BG_VAR05"] == 10 and out["BG_RSE04"] == 5 and out["BG331"] == 30 and out["BG33"] == 30
    assert out["BG"] == 60


def test_municipalities_must_add_up_to_their_district():
    with pytest.raises(ValueError):
        nsi.districts([("Total", 30), ("Varna", 30), ("Byala", 10), ("Varna", 25)])


def test_processed_bulgaria_population_adds_up():
    f = schema.PROCESSED_DIR / "population" / "balgariya_nsi_population.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    assert df.groupby("level").size().to_dict() == {"LAU": 265, "NUTS0": 1, "NUTS2": 6, "NUTS3": 28}
    bg = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    for level in ("LAU", "NUTS2", "NUTS3"):
        assert df.loc[df["level"] == level, "population"].sum() == bg
