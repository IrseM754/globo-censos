"""Portugal, INE Census 2021 religion (resident population aged 15 and over) -> common format.

Reads   data/raw/portugal/ine_census2021_religion/0012311.{PT,EN}.json   (download_ine_portugal_religion.py)
Writes  data/processed/portugal_ine_census2021_religion.parquet and the .labels_en.json sidecar

Census 2021 (reference date 19 April 2021), the newest official figures on religion in Portugal. `category` = the
Portuguese label as published (lang=PT); the English label is INE's own English edition (sidecar). The 11 religion
categories are leaves of INE's "Total" (checked: they add up exactly to it in every published place), and that total
is the population aged 15+ that answered the voluntary question, so share = value / total.

Geography (INE codes of the NUTS 2024 place-of-residence classification):
  6-digit codes  civil parishes (freguesias)  -> GISCO LAU 2024 `PT_<code>` (checked one to one: same 3092 codes)
  3-character    NUTS 3                       -> NUTS 2024 `PT<code>`
  2-character    NUTS 2 (and "PT" = Portugal)  -> NUTS 2024 `PT<code>` / NUTS 0 `PT`
Municipalities (4-digit codes) have no geometry level of their own in this project and NUTS 1 is not drawn: they
are not written. Every other region of the written levels gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_census2021_religion"
RAW = schema.RAW_DIR / "portugal" / "ine_census2021_religion"
OUT = schema.PROCESSED_DIR / "portugal_ine_census2021_religion.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_census2021_religion.labels_en.json"
VARCD, YEAR = "0012311", "2021"


def cells(lang: str) -> pd.DataFrame:
    data = json.loads((RAW / f"{VARCD}.{lang}.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(data[0]["Dados"][YEAR])
    df["valor"] = pd.to_numeric(df["valor"])
    return df


def region_of(code: str) -> tuple[str, str, str] | None:
    if code == "PT":
        return "NUTS0", "NUTS2024", "PT"
    if len(code) == 6:
        return "LAU", "LAU2024", f"PT_{code}"
    if len(code) == 3:
        return "NUTS3", "NUTS2024", f"PT{code}"
    if len(code) == 2:
        return "NUTS2", "NUTS2024", f"PT{code}"
    return None   # NUTS 1 (1 character) and municipalities (4 digits): not written


def transform() -> tuple[pd.DataFrame, dict]:
    pt, en = cells("PT"), cells("EN")
    labels = dict(zip(pt["dim_3"], pt["dim_3_t"].str.strip()))
    labels_en = {labels[k]: v.strip() for k, v in zip(en["dim_3"], en["dim_3_t"]) if k != "T"}
    if pt["valor"].isna().any():
        raise ValueError("unexpected missing values")
    wide = pt.pivot_table(index="geocod", columns="dim_3", values="valor", aggfunc="sum")
    total = wide.pop("T")
    if (wide.sum(axis=1) - total).abs().max() > 0.5:
        raise ValueError("religions do not add up to the total")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    known = set(zip(cat["boundary_version"], cat["region_id"]))
    rows, have = [], set()
    for code, s in wide.iterrows():
        reg = region_of(code)
        if reg is None:
            continue
        level, bv, rid = reg
        if (bv, rid) not in known:
            raise ValueError(f"{code} -> {rid} not in {bv}")
        have.add((level, bv, rid))
        tot = total[code]
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=int(YEAR), layer="religion",
                      variable="religion", category=labels[k], value=v, share=v / tot, source_id=SOURCE_ID)
                 for k, v in s.items() if v > 0]
    pt_lau = {r for r in cat.loc[cat["boundary_version"] == "LAU2024", "region_id"] if r.startswith("PT_")}
    if pt_lau != {rid for lvl, _, rid in have if lvl == "LAU"}:
        raise ValueError("freguesias differ from LAU 2024")
    for level, bv in (("NUTS0", "NUTS2024"), ("NUTS2", "NUTS2024"), ("NUTS3", "NUTS2024"), ("LAU", "LAU2024")):
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=int(YEAR), layer="religion",
                      variable="religion", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if (level, bv, rid) not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {"religion": labels_en}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict(), "; categories", sorted(d["category"].unique()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
