"""R1: the Eurostat Census 2021 hub tables are joined to NUTS 2021 without recoding, so no region
of a country Eurostat publishes is left as `no data` unless Eurostat itself publishes no population there."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402

DATASETS = {"cens_21cob_r3": "c_birth", "cens_21ctz_r3": "citizen"}


@pytest.mark.parametrize("dataset", sorted(DATASETS))
def test_no_gaps_in_published_countries(dataset):
    df = pd.read_parquet(schema.PROCESSED_DIR / f"europa_eurostat_{dataset}.parquet")
    assert set(df["boundary_version"].astype(str)) == {"NUTS2021"}

    raw = json.loads((schema.RAW_DIR / "europa" / f"eurostat_{dataset}" / f"{dataset}.json")
                     .read_text(encoding="utf-8"))
    geo = raw["dimension"]["geo"]["category"]["index"]
    total = raw["dimension"][DATASETS[dataset]]["category"]["index"]["TOTAL"]
    n_geo = len(geo)

    def published(rid: str) -> bool:
        """Eurostat publishes a positive total (Mayotte: no value; Svalbard/Jan Mayen NO0B: total 0)."""
        return rid in geo and (raw["value"].get(str(total * n_geo + geo[rid])) or 0) > 0

    nodata = df[df["category"] == schema.NO_DATA_CATEGORY]
    covered = {r[:2] for r in df.loc[df["category"] != schema.NO_DATA_CATEGORY, "region_id"].astype(str)}
    gaps = [r for r in nodata["region_id"].astype(str) if r[:2] in covered and published(r)]
    assert gaps == [], f"regions with published data left as 'no data': {gaps[:10]}"

    # Regions recoded in NUTS 2024 (the old gaps) now have data.
    for rid in ("PT191", "DEG0N", "NL332", "NO081", "LV006", "FI197"):
        if published(rid):
            assert rid in set(df.loc[df["category"] != schema.NO_DATA_CATEGORY, "region_id"].astype(str)), rid
