"""Denmark, DST BEF5 older years (download_dst_denmark_bef5_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84, Q125).

Reads   data/raw/danmark/dst_bef5_timeline/BEF5_<year>.csv and BEF5_<year>_total.csv
Writes  data/processed/danmark_dst_bef5_timeline.csv and the .labels_en.json sidecar

culture/country_of_birth, Denmark only (NUTS 0, NUTS2024): BEF5 is a national table. One block per year at 1 January;
2000 is the first position of the timeline (Q125). Same variable and rules as the newest year in
transform_dst_denmark.py (source danmark/dst_bef5): names as published in StatBank's English edition, countries
with no persons left out. The categories of each year must add up exactly to the published total of the second
extract (country of birth eliminated).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "danmark/dst_bef5_timeline"
STEM = "danmark_dst_bef5_timeline"
RAW = schema.RAW_DIR / "danmark" / "dst_bef5_timeline"
LAYER, VARIABLE = "culture", "country_of_birth"
BASELINE_YEAR = 2000
EUROSTAT_YEARS = {2011, 2016, 2021}


def have_raw() -> bool:
    return (RAW / f"BEF5_{BASELINE_YEAR}.csv").is_file()


def read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c != "INDHOLD":
            parts = df[c].str.split(" ", n=1)
            df[c + "_code"], df[c] = parts.str[0], parts.str[1].str.strip()
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"])
    return df


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, str] = {}
    for path in sorted(RAW.glob("BEF5_????.csv")):
        year = int(re.search(r"_(\d{4})\.csv$", path.name).group(1))
        if year in EUROSTAT_YEARS:   # already on the map from Eurostat migr_pop3ctb (one source per region, mode, year)
            continue
        df, tot = read(path), read(RAW / f"BEF5_{year}_total.csv")
        for d in (df, tot):
            if set(d["TID_code"]) != {str(year)}:
                raise ValueError(f"{path.name}: unexpected period")
        if not df["FODLAND"].is_unique or "Total" in set(df["FODLAND"]):
            raise ValueError(f"{path.name}: unexpected categories")
        (total,) = tot["INDHOLD"]
        values = {c: int(v) for c, v in zip(df["FODLAND"], df["INDHOLD"])}
        parts.add("DK", "NUTS0", "NUTS2024", year, LAYER, VARIABLE, int(total), values, where=path.name)
        labels.update({c: c for c, v in values.items() if v})
    return parts.frame(), {VARIABLE: labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby("year").agg(categories=("category", "size"), total=("value", "sum")).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
