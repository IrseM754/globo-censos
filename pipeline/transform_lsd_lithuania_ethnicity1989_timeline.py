r"""Lithuania, resident population by ethnicity in 1989 as published by Statistics Lithuania
(download_lsd_lithuania_ethnicity1989_timeline.py) -> common format: what Lithuania shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/lietuva/lsd_ethnicity1989_timeline/{M3010215_1.structure.xml, S3R167_M3010215_1.data.xml}
Writes  <out-dir>/lietuva_lsd_ethnicity1989_timeline.csv and the .labels_en.json sidecar

  S3R167_M3010215_1, period 1989  -> culture/ethnicity, whole country (NUTS0 LT, NUTS2024)
Same reader and rules as transform_lsd_lithuania_register.py: `category` = Lithuanian name of the code, English
label = the English name of the same code in the structure file; the categories (every code but the total) must
add up exactly to the published total; codes published without a value because they did not exist that year
(status "nebuvo") are skipped. Nothing else is published by the agency for a year up to 2000 (see the download
script), so mother tongue, religion, citizenship and country of birth have no figure before the 2001 census.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_lsd_lithuania_register as base  # noqa: E402

SOURCE_ID = "lietuva/lsd_ethnicity1989_timeline"
STEM = "lietuva_lsd_ethnicity1989_timeline"
RAW = schema.RAW_DIR / "lietuva" / "lsd_ethnicity1989_timeline"
FLOW, YEAR = "S3R167_M3010215_1", 1989


def have_raw() -> bool:
    return (RAW / f"{FLOW}.data.xml").is_file()


def transform() -> tuple[pd.DataFrame, dict]:
    dsd, layer, variable, cat, total_code = base.TABLES[FLOW]
    saved = base.RAW
    try:
        base.RAW = RAW
        data = base.observations(FLOW, cat)
    finally:
        base.RAW = saved
    if set(data) != {YEAR}:
        raise ValueError(f"{FLOW}: periods {sorted(data)}")
    names = base.codelist(RAW / f"{dsd}.structure.xml", cat)
    cells = data[YEAR]
    part = base.partition(FLOW, cells, total_code)
    if any(c == schema.NOT_PUBLISHED_CONFIDENTIAL or v != int(v) for c, v in part):
        raise ValueError(f"{FLOW}: unexpected residual or non-integer value")
    values = {names[c]["lt"]: int(v) for c, v in part}
    if len(values) != len(part):
        raise ValueError(f"{FLOW}: a name twice")
    labels = {variable: {names[c]["lt"]: names[c].get("en") or names[c]["lt"] for c, v in part if v}}
    parts = tl.Partitions(SOURCE_ID)
    parts.add("LT", "NUTS0", "NUTS2024", YEAR, layer, variable, int(cells[total_code][0]), values, where=FLOW)
    return parts.frame(), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    print(df[df["category"] != schema.NO_DATA_CATEGORY][["category", "value", "share"]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
