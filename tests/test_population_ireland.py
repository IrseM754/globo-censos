"""Ireland's population by region (CSO PEA04) and local electoral area (Census 2022 SAPS)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402


def test_processed_ireland_population():
    f = schema.PROCESSED_DIR / "population" / "eire_cso_population.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    assert df.groupby("level").size().to_dict() == {"LAU": 166, "NUTS0": 1, "NUTS2": 3, "NUTS3": 8}
    ie = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    # Estimates published in thousands with one decimal: regions add up to the State within rounding.
    assert abs(df.loc[df["level"] == "NUTS3", "population"].sum() - ie) <= 400
    lau = df[df["level"] == "LAU"]
    assert lau["year"].eq(2022).all() and lau["source_id"].eq("eire/cso_saps2022").all()
    assert lau["population"].sum() == 5_149_139   # Census 2022 population of the State
