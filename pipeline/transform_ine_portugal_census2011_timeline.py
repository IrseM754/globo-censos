"""Portugal, INE Census 2011 by municipality (download_ine_portugal_census2011_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/portugal/ine_census2011_timeline/<varcd>.{PT.json,meta.json}
Writes  data/processed/portugal_ine_census2011_timeline.parquet and the .labels_en.json sidecar

Census 2011 (reference date 21 March 2011): religion (population aged 15+, 0006396), nationality (0006351) and place
of birth (0006352), whole resident population, both sexes, all ages. `category` = the Portuguese label as published;
the English label is INE's own (metadata, lang=EN).
Categories: the leaves of INE's classification. The indicators publish totals and groups beside the countries
(Total, Foreign, continents, EU 27, dual nationality); those listed in AGGREGATES are left out and the remaining
leaves are checked to add up exactly to INE's Total in every municipality and in Portugal, so nothing is counted
twice (e.g. nationality: Portuguese only + each foreign country + "other countries" of each continent + stateless +
the three kinds of dual nationality).
Geography: the 2011 civil parishes were reorganised in 2013, so there is no parish level for 2011. The 308
municipalities are unchanged since 2011; each one is matched to today's NUTS 3 region (NUTS 2024) through the
parishes of LAU 2024, whose codes start with the municipality code (checked: one NUTS 3 region per municipality,
all 308 found). NUTS 3, NUTS 2 and Portugal are written as sums of their municipalities (checked against INE's own
figure for Portugal). Every other region of those levels and Portugal's LAU units get 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_census2011_timeline"
RAW = schema.RAW_DIR / "portugal" / "ine_census2011_timeline"
OUT = schema.PROCESSED_DIR / "portugal_ine_census2011_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_census2011_timeline.labels_en.json"
YEAR = 2011
# varcd -> (layer, variable, dimension of the categories)
INDICATORS = {"0006396": ("religion", "religion", "dim_3"),
              "0006351": ("culture", "citizenship_country", "dim_5"),
              "0006352": ("culture", "country_of_birth", "dim_5")}
TOTAL = "T"
# groups published beside their members (Total is checked against the leaves). In the religion indicator the codes
# 1-9 are the religions themselves; in the other two 1-5 are continents.
GROUPS = {"T", "EST", "NAC-D", "NAC-E", "1", "2", "3", "4", "5", "1XC", "1ZZ"}   # "TOP" (other countries) is a leaf
AGGREGATES = {"0006396": {"T"}, "0006351": GROUPS, "0006352": GROUPS}


def answers(varcd: str) -> pd.DataFrame:
    data = json.loads((RAW / f"{varcd}.PT.json").read_text(encoding="utf-8"))
    df = pd.DataFrame([c for a in data for c in a[0]["Dados"][str(YEAR)]])
    df["valor"] = pd.to_numeric(df["valor"])
    return df


def english(varcd: str, dim: str) -> dict[str, str]:
    meta = json.loads((RAW / f"{varcd}.meta.json").read_text(encoding="utf-8"))
    key = f"Dim_Num{dim[-1]}_"
    return {c[k][0]["cat_id"]: c[k][0]["categ_dsg"].strip() for c in meta[0]["Dimensoes"]["Categoria_Dim"]
            for k in c if k.startswith(key)}


def municipality_nuts3() -> dict[str, str]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("PT_")]
    groups = lau.groupby(lau["lau_id"].str[3:7])["nuts3"].unique()
    if (groups.str.len() != 1).any():
        raise ValueError(f"municipalities in several NUTS 3 regions: {list(groups[groups.str.len() != 1].index)}")
    return {m: n[0] for m, n in groups.items()}


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    m_n3 = municipality_nuts3()
    rows, labels_en = [], {}
    for varcd, (layer, variable, dim) in INDICATORS.items():
        df = answers(varcd)
        if df["valor"].isna().any():
            raise ValueError(f"{varcd}: missing values")
        labels = dict(zip(df[dim], df[f"{dim}_t"].str.strip()))
        en = english(varcd, dim)
        wide = df.pivot_table(index="geocod", columns=dim, values="valor", aggfunc="sum", fill_value=0)
        leaves = [c for c in wide.columns if c not in AGGREGATES[varcd]]
        bad = (wide[leaves].sum(axis=1) - wide[TOTAL]).abs()
        if bad.max() > 0:
            raise ValueError(f"{varcd}: leaves do not add up to the total in {list(bad[bad > 0].index[:5])}")
        munis = wide.loc[[c for c in wide.index if c != "PT"], leaves]
        if len(munis) != 308 or set(munis.index) - set(m_n3):
            raise ValueError(f"{varcd}: municipalities {sorted(set(munis.index) - set(m_n3))}")
        n3 = munis.groupby(munis.index.map(m_n3)).sum()
        n2 = n3.groupby(n3.index.str[:4]).sum()
        n0 = pd.DataFrame({"PT": n3.sum()}).T
        if (n0.loc["PT"] - wide.loc["PT", leaves]).abs().max() > 0:
            raise ValueError(f"{varcd}: municipalities do not add up to Portugal")
        for level, frame in (("NUTS3", n3), ("NUTS2", n2), ("NUTS0", n0)):
            for rid, s in frame.iterrows():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                              variable=variable, category=labels[k], value=float(v), share=v / tot,
                              source_id=SOURCE_ID) for k, v in s.items()]
        labels_en[variable] = {labels[k]: en[k] for k in leaves}
        print(varcd, variable, len(leaves), "categories;", {lv: len(f) for lv, f in
                                                            (("NUTS3", n3), ("NUTS2", n2), ("NUTS0", n0))})
    have = {(r["variable"], r["level"], r["region_id"]) for r in rows}
    for _, (layer, variable, _) in INDICATORS.items():
        for level, bv in (("NUTS0", "NUTS2024"), ("NUTS2", "NUTS2024"), ("NUTS3", "NUTS2024"), ("LAU", "LAU2024")):
            ids = cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in ids if (variable, level, rid) not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
