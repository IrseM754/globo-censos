"""Eurostat cens_01nsctz, 2001 census round by citizenship (download_eurostat_cens01_birth_timeline.py) -> common
format, start of the timeline (QUESTIONS.md Q125).

Reads   data/raw/europa/eurostat_census2001_citizenship_timeline/cens_01nsctz.json
Writes  data/processed/europa_eurostat_census2001_citizenship_timeline.csv and the .labels_en.json sidecar

National level only (NUTS 0, NUTS2024), whole population at the census: Bulgaria (1 March 2001, year 2001) and
Romania (18 March 2002, year 2002), which have no figure by citizenship before their 2011 censuses in the project.
  culture/citizenship_country   same rules as transform_eurostat_cens01_birth_timeline.py: the reporting country
                                under its own name, every other country of citizenship, "Serbia and Montenegro"
                                and "Others" as published; continents and groups are subtotals and left out; the
                                difference to the published TOTAL (Bulgaria 7, Romania 216 persons) is the explicit
                                residual "Not published (total minus the published citizenships)".
Every other NUTS 0 region gets 'no data'.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_eurostat_cens01_birth_timeline as birth  # noqa: E402

SOURCE_ID = "europa/eurostat_census2001_citizenship_timeline"
STEM = "europa_eurostat_census2001_citizenship_timeline"
RAW = schema.RAW_DIR / "europa" / "eurostat_census2001_citizenship_timeline" / "cens_01nsctz.json"
DIM, VARIABLE = "citizen", "citizenship_country"
YEARS = {"BG": 2001, "RO": 2002}   # year of the census
RESIDUAL = "Not published (total minus the published citizenships)"


def have_raw() -> bool:
    return RAW.is_file()


def transform() -> tuple[pd.DataFrame, dict]:
    return birth.transform_dataset(RAW, DIM, SOURCE_ID, VARIABLE, YEARS, RESIDUAL)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, sidecar = transform()
    tl.write(df, sidecar, STEM, out_dir=args.out_dir)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby(["region_id", "year"]).agg(categories=("category", "size"), total=("value", "sum")).to_string())
    for geo in YEARS:
        print(d[d["region_id"] == geo].nlargest(6, "value")[["region_id", "category", "value"]].to_string(index=False, header=False))
    print(d[d["category"].isin([RESIDUAL, "Others"])][["region_id", "category", "value"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
