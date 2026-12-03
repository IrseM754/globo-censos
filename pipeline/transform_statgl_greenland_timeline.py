"""Greenland, Statistics Greenland BEXST8G older years (download_statgl_greenland_timeline.py) -> common format, for
the timeline (QUESTIONS.md Q84).

Reads   data/raw/greenland/statgl_bexst8g_timeline/BEXST8G_<year>.json
Writes  data/processed/greenland_statgl_register_timeline.csv

Same categories, checks and geography as transform_statgl_greenland.py (place of birth by municipality, GLMUN2018),
one block per year at 1 January. A year where a unit's places of birth do not add up exactly to its published total
is left out whole (1 Jan 2001: Kommuneqarfik Sermersooq, 19 752 vs 19 753), never estimated.

No year for the first position of the timeline (2000, QUESTIONS.md Q125): checked on 2026-12-03, every year of
BEXST8G from 1990 to 2004 has places of birth adding up to one person less than the published total (1 Jan 2000:
56 123 vs 56 124), so under the rule above none of them is used and the download script does not fetch them; the
first year that adds up is 2005.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statgl_greenland as base  # noqa: E402

SOURCE_ID = "greenland/statgl_bexst8g_timeline"
RAW = schema.RAW_DIR / "greenland" / "statgl_bexst8g_timeline"
OUT = schema.PROCESSED_DIR / "greenland_statgl_register_timeline.csv"


def transform() -> pd.DataFrame:
    frames = []
    for path in sorted(RAW.glob("BEXST8G_*.json")):
        try:
            df, country, year, _ = base.transform(json.loads(path.read_bytes().decode("utf-8-sig")), SOURCE_ID)
        except ValueError as e:
            print(path.stem, "left out:", e)
            continue
        if path.stem != f"BEXST8G_{year}":
            raise ValueError(f"{path.name}: year {year}")
        print(year, f"Greenland {country:.0f}")
        frames.append(df)
    return schema.coerce(pd.concat(frames, ignore_index=True))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
