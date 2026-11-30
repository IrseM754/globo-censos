"""config/hidden_sources.yaml (Q77): hidden sources keep their regions on the map as 'no data'."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import build_dev_geojson as b  # noqa: E402
import schema  # noqa: E402


def test_ukraine_2001_is_hidden():
    assert "ukraine/ukrstat_census2001" in schema.hidden_sources()


def test_hide_sources_turns_rows_into_one_no_data_row_per_mode():
    rows = [dict(region_id=r, level="oblast", boundary_version="X", year=2001, layer="culture", variable="ethnicity",
                 category=c, value=1.0, share=0.5, source_id=s)
            for r, s in (("A", "hidden/src"), ("B", "shown/src")) for c in ("p", "q")]
    df = b.hide_sources(schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {"hidden/src"})
    a = df[df["region_id"] == "A"]
    assert list(a["category"]) == [schema.NO_DATA_CATEGORY] and a["share"].isna().all()
    assert sorted(df.loc[df["region_id"] == "B", "category"]) == ["p", "q"]
