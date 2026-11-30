"""Denmark, DST older years (download_dst_denmark_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/danmark/dst_folk1b_timeline/FOLK1B_<year>.csv, dst_folk1c_timeline/FOLK1C_<year>.csv
Writes  data/processed/danmark_dst_timeline.parquet and the .labels_en.json sidecar

Same variables, regions and rules as transform_dst_denmark.py (citizenship_country from FOLK1B, country_of_origin from
FOLK1C; Denmark, the NUTS 2 and NUTS 3 units as sums of the 98 municipalities, which must add up to the published
national row), one block per year at 1 January. Names as published in each year's English edition.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_dst_denmark import leaves_of, rows_for  # noqa: E402

RAW = schema.RAW_DIR / "danmark"
OUT = schema.PROCESSED_DIR / "danmark_dst_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "danmark_dst_timeline.labels_en.json"
VARIABLES = {"FOLK1B": ("citizenship_country", "STATSB"), "FOLK1C": ("country_of_origin", "IELAND")}


def read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c != "INDHOLD":
            parts = df[c].str.split(" ", n=1)
            df[c + "_code"], df[c] = parts.str[0], parts.str[1].str.strip()
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"])
    return df


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DK_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")
    rows, labels = [], {}
    for table, (variable, column) in VARIABLES.items():
        source_id = f"danmark/dst_{table.lower()}_timeline"
        for path in sorted((RAW / f"dst_{table.lower()}_timeline").glob(f"{table}_*.csv")):
            year = int(re.search(r"_(\d{4})\.csv$", path.name).group(1))
            df = read(path)
            (period,) = df["TID_code"].unique()
            if period != f"{year}K1":
                raise ValueError(f"{path.name}: period {period}")
            wide = leaves_of(df, "OMRÅDE", column)
            munis = [r for r in wide.index if r >= "100"]
            if set(munis) != set(lau.index):
                raise ValueError(f"{path.name}: municipalities differ from LAU 2024: {set(munis) ^ set(lau.index)}")
            m = wide.loc[munis]
            if (m.sum() - wide.loc["000"]).abs().max() > 0.5:
                raise ValueError(f"{path.name}: municipalities do not add up to Denmark")
            n3 = m.groupby(lau.loc[munis, "nuts3"].values).sum()
            n2 = n3.groupby(n3.index.str[:4]).sum()
            levels = [("NUTS0", "NUTS2024", {"DK": wide.loc["000"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                      ("NUTS3", "NUTS2024", dict(n3.iterrows())),
                      ("LAU", "LAU2024", {lau.at[g, "lau_id"]: s for g, s in m.iterrows()})]
            more, lab = rows_for(variable, source_id, year, levels, cat)
            rows += more
            labels.setdefault(variable, {}).update(lab)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; categories", d.groupby(["variable", "year"])["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
