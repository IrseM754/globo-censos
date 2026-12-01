"""Hungarian censuses 2011 and 2001 by settlement (KSH census database; download_ksh_hungary_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/magyarorszag/ksh_census2022_timeline/{structure_WBS003.json, WBS003_<group>_<year>.json}
Writes  data/processed/magyarorszag_ksh_census2022_timeline.parquet and the .labels_en.json sidecar

Same dataflow, items, territories and rules as transform_ksh_hungary.py (2022), which is reused year by year: religion,
nationality (ethnic group), mother tongue and language with family/friends, for the country, NUTS 2, NUTS 3 and the
settlements (LAU 2024; every settlement name and county checked against the catalogue, every level checked to add up
to the country), with the same residual for suppressed cells. KSH publishes the older censuses in this database on
the territorial division of the 2022 census, so the settlements are today's.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ksh_hungary as base  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_census2022_timeline"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_census2022_timeline"
OUT = schema.PROCESSED_DIR / "magyarorszag_ksh_census2022_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "magyarorszag_ksh_census2022_timeline.labels_en.json"
YEARS = [2011, 2001]


def loader(year: int):
    def load(group: str) -> dict[str, dict[str, int | None]]:
        obs = json.loads((RAW / f"WBS003_{group}_{year}.json").read_text(encoding="utf-8"))
        out: dict[str, dict[str, int | None]] = {}
        for o in obs:
            if o["TIME_PERIOD"] != str(year):
                raise ValueError(f"{group} {year}: unexpected period {o}")
            if o["OBS_VALUE"] is None:
                if o["OBS_STATUS"] != "Q":
                    raise ValueError(f"{group} {year}: missing value without suppression flag {o}")
                val = None
            else:
                val = int(o["OBS_VALUE"])
            out.setdefault(o["TERUL_GEO5"], {})[o["TEL_SZ_ADAT"]] = val
        return out
    return load


def transform() -> tuple[pd.DataFrame, dict]:
    saved = (base.RAW, base.load, base.YEAR, base.SOURCE_ID)
    frames, labels = [], {}
    try:
        base.RAW, base.SOURCE_ID = RAW, SOURCE_ID
        for year in YEARS:
            base.load, base.YEAR = loader(year), year
            df, lab = base.transform()
            frames.append(df)
            for var, d in lab.items():
                labels.setdefault(var, {}).update(d)
            real = df[df["category"] != schema.NO_DATA_CATEGORY]
            print(year, real.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    finally:
        base.RAW, base.load, base.YEAR, base.SOURCE_ID = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    res = df[df["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print(OUT, len(df), "rows; confidential residual max share",
          res.groupby(["year", "variable"])["share"].max().round(3).to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
