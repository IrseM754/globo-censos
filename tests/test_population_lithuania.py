"""Lithuania's population by county and municipality (pipeline/download_lsd_population.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import download_lsd_population as lsd  # noqa: E402
import schema  # noqa: E402

TERR = {"00": ("LT", "NUTS0", "NUTS2024"), "LT01": ("LT01", "NUTS2", "NUTS2024"),
        "01": ("LT011", "NUTS3", "NUTS2024"), "13": ("LT_13", "LAU", "LAU2024"), "41": ("LT_41", "LAU", "LAU2024")}
LAU_NUTS = {"LT_13": "LT011", "LT_41": "LT011"}


def test_counties_regions_and_country_must_add_up():
    out = lsd.build(2026, {"00": 30, "LT01": 30, "01": 30, "13": 20, "41": 10}, TERR, LAU_NUTS)
    assert out.set_index("region_id")["population"].to_dict() == {"LT": 30, "LT01": 30, "LT011": 30, "LT_13": 20,
                                                                    "LT_41": 10}
    with pytest.raises(ValueError):
        lsd.build(2026, {"00": 30, "LT01": 30, "01": 31, "13": 20, "41": 10}, TERR, LAU_NUTS)


def test_processed_lithuania_population():
    f = schema.PROCESSED_DIR / "population" / "lietuva_lsd_population.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    assert df.groupby("level").size().to_dict() == {"LAU": 60, "NUTS0": 1, "NUTS2": 2, "NUTS3": 10}
    lt = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    for level in ("LAU", "NUTS2", "NUTS3"):
        assert df.loc[df["level"] == level, "population"].sum() == lt
