"""Lithuania, Statistics Lithuania S3R167 older years (download_lsd_lithuania_register_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/lietuva/lsd_register_timeline/<year>/*.xml
Writes  data/processed/lietuva_lsd_register_timeline.csv and the .labels_en.json sidecar

Same dataflows, partitions (confidential residual), checks and labels as transform_lsd_lithuania_register.py, one
block per year (1 January), NUTS 0 LT only; each year uses the dataflows it publishes (ethnicity: 2001, 2011, 2021).
Older years flag some categories `neraduomenu` (no data available, e.g. multiple citizenship before it was recorded):
those cells are dropped before the base partition, which still requires the remaining categories to add up exactly
to the published total (plus the confidential residual where cells are `konfidencialus`).
Ethnicity for 2001 and 2011 is published under the same indicator, but its total is exactly the census count of that
year (2001: 3,483,972; 2011: 3,043,429), not the register population on 1 January that the other two tables give:
a dataflow whose total differs from the citizenship table's is left out of that year (never shown as a register
figure of 1 January). Ethnicity is therefore kept for 2021 only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_lsd_lithuania_register as base  # noqa: E402

SOURCE_ID = "lietuva/lsd_register_timeline"
RAW = schema.RAW_DIR / "lietuva" / "lsd_register_timeline"
OUT = schema.PROCESSED_DIR / "lietuva_lsd_register_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "lietuva_lsd_register_timeline.labels_en.json"
NOT_AVAILABLE = "neraduomenu"
REFERENCE = "S3R167_M3010216"   # citizenship: the register population on 1 January
base_partition = base.partition
dropped: dict = {}


def partition(flow: str, cells: dict, total_code: str):
    """The base partition without the cells published as 'no data available'."""
    gone = [c for c, (v, st) in cells.items() if v is None and st == NOT_AVAILABLE]
    dropped[flow] = gone
    return base_partition(flow, {c: x for c, x in cells.items() if c not in gone}, total_code)


def transform() -> tuple[pd.DataFrame, dict]:
    frames, labels = [], {}
    saved = base.RAW, base.SOURCE_ID, base.TABLES
    try:
        base.SOURCE_ID, base.partition = SOURCE_ID, partition
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW = folder
            base.TABLES = {f: t for f, t in saved[2].items() if (folder / f"{f}.data.xml").is_file()}
            totals = {f: next(iter(base.observations(f, t[3]).values()))[t[4]][0] for f, t in base.TABLES.items()}
            ref = totals[REFERENCE]
            for f in [f for f, v in totals.items() if v != ref]:
                print(folder.name, f, "left out: total", totals[f], "!= register total", ref)
                del base.TABLES[f]
            df, lab, report = base.transform()
            if set(df["year"]) != {int(folder.name)}:
                raise ValueError(f"{folder.name}: years {sorted(set(df['year']))}")
            print(folder.name, sorted(base.TABLES), "confidential residuals:", report, "not available:", dropped)
            frames.append(df)
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
            for variable in set(df.loc[df["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL, "variable"]):
                c = schema.NOT_PUBLISHED_CONFIDENTIAL
                labels.setdefault(variable, {})[c] = c   # already English
    finally:
        base.RAW, base.SOURCE_ID, base.TABLES = saved
        base.partition = base_partition
    return schema.coerce(pd.concat(frames, ignore_index=True)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["variable", "year"])["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
