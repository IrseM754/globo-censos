"""Denmark, DST population by membership of the National Church (KM6 by municipality, KM1 for the country).

Reads   data/raw/danmark/dst_church/KM6.csv and data/raw/danmark/dst_church_quarterly/KM1.csv
        (download_dst_church_membership.py)
Writes  <out dir>/danmark_dst_church.parquet and the .labels_en.json sidecar
        (default out dir data/processed; `--out-dir DIR` writes elsewhere)

Newest official figures for religion in Denmark (QUESTIONS.md Q58), from the Central Person Register. Statistics
Denmark publishes only membership of the National Church (Folkekirken), no other religious communities, so the
variable is national_church_membership (not religion): a partition of the whole population into "Medlem af
Folkekirken" / "Ikke medlem af Folkekirken" (Danish names as published, rule 3; English labels from Statistics
Denmark's English edition of the same table, matched by category code). Each level shows its newest figure (Q48):
  LAU, NUTS 3, NUTS 2  KM6, 1 January of the newest year (source danmark/dst_church): the 99 municipalities (LAU 2024
                       codes DK_xxx, checked one to one) and NUTS 2 / NUTS 3 as exact sums of their municipalities
                       (Eurostat LAU 2024 - NUTS 2024 correspondence)
  NUTS 0               KM1, first day of the newest quarter (source danmark/dst_church_quarterly), whole country
                       (parish eliminated); KM1's parishes are not used for municipalities because some parishes
                       span several municipalities (never split)
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "danmark"
NAME = "danmark_dst_church"
LAYER = "religion"
VARIABLE = "national_church_membership"


def read(source: str, table: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / source / f"{table}.csv", sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c != "INDHOLD":
            parts = df[c].str.split(" ", n=1)
            df[c + "_code"], df[c] = parts.str[0], parts.str[1].str.strip()
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"])
    return df


def english_labels(source: str, table: str) -> dict[str, str]:
    """FKMED code -> English label (StatBank English edition)."""
    info = json.loads((RAW / source / f"{table}.meta.en.json").read_text(encoding="utf-8"))
    var = next(v for v in info["variables"] if v["id"] == "FKMED")
    return {x["id"]: x["text"] for x in var["values"]}


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DK_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")

    km6 = read("dst_church", "KM6")
    km1 = read("dst_church_quarterly", "KM1")
    labels, en6, en1 = {}, english_labels("dst_church", "KM6"), english_labels("dst_church_quarterly", "KM1")
    for df, en in ((km6, en6), (km1, en1)):
        for code, name in df[["FKMED_code", "FKMED"]].drop_duplicates().itertuples(index=False):
            labels[name] = en[code]
    if len(set(labels)) != 2:
        raise ValueError(f"unexpected membership categories: {labels}")

    (year6,) = km6["TID_code"].unique()
    wide = km6.pivot_table(index="KOMK_code", columns="FKMED", values="INDHOLD", aggfunc="sum").fillna(0.0)
    if set(wide.index) != set(lau.index):
        raise ValueError(f"municipalities differ from LAU 2024: {set(wide.index) ^ set(lau.index)}")
    n3 = wide.groupby(lau.loc[wide.index, "nuts3"].values).sum()
    n2 = n3.groupby(n3.index.str[:4]).sum()

    (quarter,) = km1["TID_code"].unique()
    country = km1.set_index("FKMED")["INDHOLD"]

    levels = [("NUTS0", "NUTS2024", int(quarter[:4]), "danmark/dst_church_quarterly", {"DK": country}),
              ("NUTS2", "NUTS2024", int(year6), "danmark/dst_church", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", int(year6), "danmark/dst_church", dict(n3.iterrows())),
              ("LAU", "LAU2024", int(year6), "danmark/dst_church",
               {lau.at[g, "lau_id"]: s for g, s in wide.iterrows()})]
    rows = []
    for level, bv, year, source_id, series in levels:
        for rid, s in series.items():
            s = s[s > 0]
            tot = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                          category=name, value=v, share=v / tot, source_id=source_id) for name, v in s.items()]
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=source_id)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{NAME}.parquet"
    df.to_parquet(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1,
                                                                    sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; years", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", sorted(d["category"].unique()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
