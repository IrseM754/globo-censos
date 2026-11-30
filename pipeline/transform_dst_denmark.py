"""Denmark, DST population by citizenship (newest quarter, regions) and country of birth (1 January, country).

Reads   data/raw/danmark/dst_folk1b/FOLK1B.csv and data/raw/danmark/dst_bef5/BEF5.csv   (download_dst_denmark.py)
Writes  data/processed/danmark_dst.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the Central Person Register, names as published in Statistics
Denmark's English edition (rule 3). Never merged with the Eurostat 2021 census hub (build_dev_geojson.py gives
them the "__national" keys):
  citizenship_country  FOLK1B, first day of the newest quarter (source danmark/dst_folk1b): Denmark (NUTS 0), the
                       99 municipalities (LAU 2024 codes DK_xxx, checked one to one), and NUTS 2 / NUTS 3 as exact
                       sums of their municipalities (Eurostat LAU 2024 - NUTS 2024 correspondence)
  country_of_origin    FOLK1C, same quarter and regions as FOLK1B (source danmark/dst_folk1c): Statistics Denmark's
                       country of origin of the whole population - "Denmark" for persons of Danish origin (at least
                       one parent a Danish citizen born in Denmark); for immigrants and descendants, the country of
                       birth of the immigrant or of the parents (DST definition). Shown in the Ethnicity mode, as
                       the Netherlands' herkomstland (Q64), never merged with country of birth
  country_of_birth     BEF5, 1 January of the newest year (source danmark/dst_bef5), whole country only (DST does
                       not publish country of birth by region)
Every published category except "Total" is a leaf (checked: they add up exactly to the published total).
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.

The tooltip text of danmark/dst_folk1b (web/src/i18n/en.json) names the quarter's first day; EXPECTED_QUARTER makes
the transform stop when a newer quarter is downloaded, so that text is updated with it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "danmark"
OUT = schema.PROCESSED_DIR / "danmark_dst.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "danmark_dst.labels_en.json"
LAYER = "culture"
EXPECTED_QUARTER = "2026K4"   # = "1 Oct {year}" in sourcekind.danmark/dst_folk1b


def read(table: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / f"dst_{table.lower()}" / f"{table}.csv", sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c != "INDHOLD":
            parts = df[c].str.split(" ", n=1)
            df[c + "_code"], df[c] = parts.str[0], parts.str[1].str.strip()
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"])
    return df


def leaves_of(df: pd.DataFrame, region: str | None, category: str) -> pd.DataFrame:
    """region x category counts without the total column, after checking the categories add up to it."""
    idx = df[region + "_code"] if region else pd.Series("DK", index=df.index)
    wide = df.assign(_r=idx).pivot_table(index="_r", columns=category, values="INDHOLD", aggfunc="sum")
    total = wide.pop("Total") if "Total" in wide.columns else None
    if total is not None and (wide.fillna(0).sum(axis=1) - total).abs().max() > 0.5:
        raise ValueError(f"{category}: categories do not add up to the total")
    return wide.fillna(0.0)


def rows_for(variable, source_id, year, levels, cat) -> tuple[list[dict], dict]:
    rows, labels = [], {}
    for level, bv, series in levels:
        for rid, s in series.items():
            s = s[s > 0]
            tot = s.sum()
            for name, v in s.items():
                labels[name] = name
                rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                 variable=variable, category=name, value=v, share=v / tot, source_id=source_id))
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=source_id)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    return rows, labels


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DK_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")

    folk = read("FOLK1B")
    (quarter,) = folk["TID_code"].unique()
    if quarter != EXPECTED_QUARTER:
        raise ValueError(f"FOLK1B quarter {quarter}: update EXPECTED_QUARTER and sourcekind.danmark/dst_folk1b")
    wide = leaves_of(folk, "OMRÅDE", "STATSB")
    munis = [r for r in wide.index if r >= "100"]
    if set(munis) != set(lau.index):
        raise ValueError(f"municipalities differ from LAU 2024: {set(munis) ^ set(lau.index)}")
    m = wide.loc[munis]
    if (m.sum() - wide.loc["000"]).abs().max() > 0.5:
        raise ValueError("municipalities do not add up to Denmark")
    n3 = m.groupby(lau.loc[munis, "nuts3"].values).sum()
    n2 = n3.groupby(n3.index.str[:4]).sum()
    year = int(quarter[:4])
    levels = [("NUTS0", "NUTS2024", {"DK": wide.loc["000"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", dict(n3.iterrows())),
              ("LAU", "LAU2024", {lau.at[g, "lau_id"]: s for g, s in m.iterrows()})]
    rows, lab_c = rows_for("citizenship_country", "danmark/dst_folk1b", year, levels, cat)

    folk_c = read("FOLK1C")
    (quarter_c,) = folk_c["TID_code"].unique()
    if quarter_c != quarter:
        raise ValueError(f"FOLK1C quarter {quarter_c} != FOLK1B {quarter}")
    wide_c = leaves_of(folk_c, "OMRÅDE", "IELAND")
    if set(wide_c.index) != set(wide.index):
        raise ValueError("FOLK1C regions differ from FOLK1B")
    m_c = wide_c.loc[munis]
    if (m_c.sum() - wide_c.loc["000"]).abs().max() > 0.5:
        raise ValueError("FOLK1C municipalities do not add up to Denmark")
    n3_c = m_c.groupby(lau.loc[munis, "nuts3"].values).sum()
    n2_c = n3_c.groupby(n3_c.index.str[:4]).sum()
    levels_c = [("NUTS0", "NUTS2024", {"DK": wide_c.loc["000"]}), ("NUTS2", "NUTS2024", dict(n2_c.iterrows())),
                ("NUTS3", "NUTS2024", dict(n3_c.iterrows())),
                ("LAU", "LAU2024", {lau.at[g, "lau_id"]: s for g, s in m_c.iterrows()})]
    origin, lab_o = rows_for("country_of_origin", "danmark/dst_folk1c", year, levels_c, cat)
    rows += origin

    bef = read("BEF5")
    birth = leaves_of(bef, None, "FODLAND")
    (byear,) = bef["TID_code"].unique()
    more, lab_b = rows_for("country_of_birth", "danmark/dst_bef5", int(byear),
                           [("NUTS0", "NUTS2024", {"DK": birth.loc["DK"]})], cat)
    df = schema.coerce(pd.DataFrame(rows + more, columns=schema.COLUMNS))
    return df, {"citizenship_country": lab_c, "country_of_birth": lab_b, "country_of_origin": lab_o}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; years", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
