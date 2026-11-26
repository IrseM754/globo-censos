"""Norway, SSB population by citizenship at 1 January (table 11366) -> common format.

Reads   data/raw/norge/ssb/11366.json   (download_ssb_norway.py)
Writes  data/processed/norge_ssb.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the population register: every citizenship (Norwegian included,
plus "Stateless" and "Unknown"), names as published in SSB's English edition (rule 3). One variable,
citizenship_country, never merged with the Eurostat 2021 census hub (build_dev_geojson.py gives it the "__national"
key). Levels: Norway (NUTS 0), the 15 counties of 2024 (= NUTS 3 units, checked one to one through the Eurostat
LAU 2024 - NUTS 2024 correspondence), NUTS 2 as sums of their counties, and the 357 municipalities (= LAU 2024 codes
NO_xxxx). Historical region codes of the table (no 2026 figures) are ignored.

SSB rounds counts of one and two persons in counties and municipalities (confidentiality), so the table has no
total and its regional figures can differ slightly between levels: shares are of the published categories.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.

Country of birth stays with the Eurostat 2021 census hub: SSB publishes the foreign-born by single country only for
the whole country, and by world region (without the Norwegian-born) for municipalities.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "norge/ssb"
RAW = schema.RAW_DIR / "norge" / "ssb"
OUT = schema.PROCESSED_DIR / "norge_ssb.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "norge_ssb.labels_en.json"
LAYER = "culture"
VARIABLE = "citizenship_country"


def cube() -> tuple[pd.DataFrame, dict[str, str], int]:
    j = json.loads((RAW / "11366.json").read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    (year,) = df["Tid"].unique()
    labels = {k: v.strip() for k, v in j["dimension"]["Statsborg"]["category"]["label"].items()}
    return df.pivot(index="Region", columns="Statsborg", values="value"), labels, int(year)


def transform() -> tuple[pd.DataFrame, dict]:
    wide, lab, year = cube()
    wide = wide[wide.fillna(0).sum(axis=1) > 0].fillna(0.0)   # regions with figures for the year
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("NO_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["county"] = lau["muni"].str[:2]
    if lau.groupby("county")["nuts3"].nunique().max() != 1:
        raise ValueError("a county spans several NUTS 3 units")
    county_nuts3 = lau.drop_duplicates("county").set_index("county")["nuts3"]
    counties = [r for r in wide.index if len(r) == 2]
    municipalities = [r for r in wide.index if len(r) == 4]
    if set(counties) != set(county_nuts3.index):
        raise ValueError(f"counties differ from LAU 2024: {set(counties) ^ set(county_nuts3.index)}")
    if set(municipalities) != set(lau["muni"]):
        raise ValueError(f"municipalities differ from LAU 2024: {set(municipalities) ^ set(lau['muni'])}")
    muni_lau = lau.set_index("muni")["lau_id"]
    n3 = wide.loc[counties].set_axis([county_nuts3[c] for c in counties])
    n2 = n3.groupby(n3.index.str[:4]).sum()
    levels = [("NUTS0", "NUTS2024", {"NO": wide.loc["0"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", dict(n3.iterrows())),
              ("LAU", "LAU2024", {muni_lau[m]: wide.loc[m] for m in municipalities})]
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    rows, labels = [], {}
    for level, bv, series in levels:
        for rid, s in series.items():
            s = s[s > 0]
            tot = s.sum()
            for code, v in s.items():
                labels[lab[code]] = lab[code]
                rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                 variable=VARIABLE, category=lab[code], value=v, share=v / tot, source_id=SOURCE_ID))
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
