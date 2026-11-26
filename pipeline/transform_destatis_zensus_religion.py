"""Germany, Zensus 2022 (15 May 2022) population by religious affiliation -> common format.

Reads   data/raw/deutschland/destatis_zensus2022_religion/<workbook>.xlsx   (download_destatis_zensus_religion.py)
Writes  data/processed/deutschland_destatis_zensus2022_religion.parquet and the .labels_en.json sidecar

Newest official religion figures for Germany (QUESTIONS.md Q58). Three categories, as published: membership of the
Roman Catholic Church (public-law), of the Protestant Church (public-law), and "Sonstige, keine, ohne Angabe"
(other, none, not stated: the census only records membership of public-law religious bodies, so this category is
published as one). Absolute counts are used; shares are of their sum (the published population can differ slightly
because of the confidentiality perturbation).

Levels:
  NUTS0  the published "Deutschland" row.
  LAU    every municipality whose official key still exists in LAU 2024 (8-digit AGS = 12-digit regional key without
         the Verband digits, LAU code DE_<AGS>). The 12 municipalities of 2022 merged into others by 2024 are not
         drawn at this level (a 2024 municipality is never filled from part of its predecessors), and the new merged
         municipalities and the unincorporated areas (gemeindefreie Gebiete) of LAU 2024 get 'no data'.
  NUTS3  Kreise as exact sums of all their 2022 municipalities (the Kreis is the first 5 digits of the key, mapped
         to NUTS 3 2024 through the Eurostat LAU 2024 - NUTS 2024 correspondence; every Kreis maps to one NUTS 3).
  NUTS2  sums of their NUTS 3 regions.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/destatis_zensus2022_religion"
RAW = schema.RAW_DIR / "deutschland" / "destatis_zensus2022_religion"
WORKBOOK = RAW / "bevoelkerung_religionszugehoerigkeit_je_gemeinde.xlsx"
OUT = schema.PROCESSED_DIR / "deutschland_destatis_zensus2022_religion.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_destatis_zensus2022_religion.labels_en.json"
YEAR = 2022
LAYER = VARIABLE = "religion"
COLUMNS = {4: "Römisch-katholische Kirche (öffentlich-rechtlich)", 6: "Evangelische Kirche (öffentlich-rechtlich)",
           8: "Sonstige, keine, ohne Angabe"}
EN = {"Römisch-katholische Kirche (öffentlich-rechtlich)": "Roman Catholic Church (public-law)",
      "Evangelische Kirche (öffentlich-rechtlich)": "Protestant Church (public-law)",
      "Sonstige, keine, ohne Angabe": "Other, none, not stated"}


def _number(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip() if v is not None else ""
    if s in ("–", "-"):
        return 0.0
    return float(s)   # raises on a secret ("") or unexpected cell


def read() -> pd.DataFrame:
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True)
    rows = list(wb["Religion"].iter_rows(values_only=True))
    wb.close()
    header = [i for i, r in enumerate(rows) if r[0] and "Gemeinde-schl" in str(r[0])]
    if len(header) != 1 or [str(rows[header[0] + 1][i]).replace("\n", " ") for i in COLUMNS] != list(COLUMNS.values()):
        raise ValueError("unexpected layout of the Religion sheet")
    out = []
    for r in rows[header[0] + 3:]:
        if r[2] in ("Bund", "Gemeinde"):
            out.append({"key": str(r[0]), "level": r[2], **{name: _number(r[i]) for i, name in COLUMNS.items()}})
    return pd.DataFrame(out).set_index("key")


def transform() -> tuple[pd.DataFrame, dict]:
    df = read()
    cats = list(COLUMNS.values())
    (bund,) = df.index[df["level"] == "Bund"]
    gem = df[df["level"] == "Gemeinde"][cats]
    ags = gem.index.str[:5] + gem.index.str[9:12]
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    corr = corr[corr["lau_id"].str.startswith("DE_")]
    kreis_nuts3 = corr.assign(k=corr["lau_id"].str[3:8]).drop_duplicates("k").set_index("k")["nuts3"]
    kreise = gem.index.str[:5]
    if not set(kreise) <= set(kreis_nuts3.index):
        raise ValueError(f"Kreise without NUTS 3: {sorted(set(kreise) - set(kreis_nuts3.index))}")
    n3 = gem.groupby(kreis_nuts3.loc[kreise].values).sum()
    n2 = n3.groupby(n3.index.str[:4]).sum()
    if (n3.sum() / df.loc[bund, cats] - 1).abs().max() > 0.01:
        raise ValueError("municipalities do not add up to Germany")
    lau_ids = set(corr["lau_id"])
    lau = gem.set_axis("DE_" + ags)
    lau = lau[lau.index.isin(lau_ids)]

    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    levels = [("NUTS0", "NUTS2024", {"DE": df.loc[bund, cats]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", dict(n3.iterrows())), ("LAU", "LAU2024", dict(lau.iterrows()))]
    rows = []
    for level, bv, series in levels:
        for rid, s in series.items():
            s = s.astype(float)
            tot = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                          category=c, value=v, share=v / tot, source_id=SOURCE_ID) for c, v in s.items() if v > 0]
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: EN}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict())
    print(" ", d[d["region_id"] == "DE"][["category", "share"]].round(3).values.tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
