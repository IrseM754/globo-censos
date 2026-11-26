"""Liechtenstein, permanent resident population by citizenship and municipality on 31 December -> common format.

Reads   data/raw/liechtenstein/statistik_bevoelkerungsstand/*.xlsx   (download_li_statistik.py)
Writes  data/processed/liechtenstein_statistik.parquet and the .labels_en.json sidecar

Newest official figures for Liechtenstein's nationality (QUESTIONS.md Q58): table 2.1.5 of the Office of Statistics,
permanent resident population (ständige Bevölkerung, population register) by every citizenship, 31 December.
Variable citizenship_country (build_dev_geojson.py gives it the "__national" key, apart from the Eurostat 2021 hub).

Rows: group (Liechtenstein, Schweiz, EWR, Übriges Europa, Afrika, Amerika, Asien, Ozeanien) -> country -> sex.
Leaves: every country row, and the groups without countries (Liechtenstein, Schweiz); each group's countries are
checked to add up to the group, and the groups to the total. Categories as published (German, rule 3).
English names: the German country names already translated for the Destatis AZR and Statistik Austria sources (their
sidecars, from the Eurostat code lists), plus EN_EXTRA for Liechtenstein's own spellings.

Levels: LI (NUTS 0) and its single NUTS 2 / NUTS 3 region (LI00, LI000), which are the whole country, from the
published total; the 11 municipalities (LAU 2024 codes LI_LI0000xxxx, matched by name). Every other region of the
NUTS 2024 and LAU 2024 catalogues gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "liechtenstein/statistik_bevoelkerungsstand"
RAW = schema.RAW_DIR / "liechtenstein" / "statistik_bevoelkerungsstand"
OUT = schema.PROCESSED_DIR / "liechtenstein_statistik.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "liechtenstein_statistik.labels_en.json"
LAYER, VARIABLE = "culture", "citizenship_country"
SEX = ("Frauen", "Männer")
EN_SIDECARS = ["deutschland_destatis_azr", "osterreich_statistik_austria"]
EN_EXTRA = {"Liechtenstein": "Liechtenstein", "Schweiz": "Switzerland", "Bosnien-Herzegowina": "Bosnia and Herzegovina",
            "Russland": "Russia", "Kongo (Demokr. Rep.)": "Congo (Democratic Republic)",
            "Dominikanische Rep.": "Dominican Republic", "USA": "United States", "Korea (Republik)": "South Korea",
            "Verein. arab. Emirate": "United Arab Emirates"}


def read() -> tuple[int, list[str], dict[str, list[float]], pd.Series]:
    (path,) = RAW.glob("*.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    year = int(next(r[1] for r in wb["Metadaten"].iter_rows(values_only=True) if r[0] == "Berichtsjahr:"))
    rows = list(wb["2.1.5"].iter_rows(values_only=True))
    wb.close()
    if f"31.12.{year}" not in str(rows[1][0]):
        raise ValueError(f"table 2.1.5 is not dated 31.12.{year}: {rows[1][0]}")
    (hdr,) = [i for i, r in enumerate(rows) if r[3] == "Total" and r[4] == "Wohngemeinde"]
    munis = [str(c) for c in rows[hdr + 1][4:] if c]
    if len(munis) != 11:
        raise ValueError(f"expected 11 municipalities: {munis}")
    nums = lambda r: [float(c or 0) for c in r[3:4 + len(munis)]]  # noqa: E731
    leaves, groups, group, total = {}, {}, None, None
    for i, r in enumerate(rows[hdr + 2:], start=hdr + 2):
        if r[0] == "Total":
            total = nums(r)
        elif r[0] and str(r[0]).startswith("<<<"):
            break
        elif r[0]:
            group = r[0]
            groups[group] = nums(r)
            if rows[i + 1][2] in SEX:   # a group without countries is itself a leaf
                leaves[group] = nums(r)
        elif r[1]:
            leaves[(group, r[1])] = nums(r)
    for g, v in groups.items():
        members = [k for k in leaves if k == g or (isinstance(k, tuple) and k[0] == g)]
        if any(abs(sum(leaves[k][j] for k in members) - v[j]) > 0.5 for j in range(len(v))):
            raise ValueError(f"group {g}: countries do not add up")
    if any(abs(sum(v[j] for v in groups.values()) - total[j]) > 0.5 for j in range(len(total))):
        raise ValueError("groups do not add up to the total")
    named = {(k[1] if isinstance(k, tuple) else k): v for k, v in leaves.items()}
    if len(named) != len(leaves):
        raise ValueError("a country name appears in two groups")
    return year, munis, named, pd.Series(total, index=["Total", *munis])


def english(names) -> dict[str, str]:
    known = dict(EN_EXTRA)
    for f in EN_SIDECARS:
        for v in json.loads((schema.PROCESSED_DIR / f"{f}.labels_en.json").read_text(encoding="utf-8")).values():
            known.update({k: e for k, e in v.items() if k not in EN_EXTRA})
    missing = [n for n in names if n not in known]
    if missing:
        raise ValueError(f"no English name for {missing}: add them to EN_EXTRA")
    return {n: known[n] for n in names}


def transform() -> tuple[pd.DataFrame, dict]:
    year, munis, leaves, _ = read()
    wide = pd.DataFrame(leaves, index=["Total", *munis]).T   # country x (Total, municipalities)
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = cat[(cat["boundary_version"] == "LAU2024") & cat["region_id"].str.startswith("LI_")].set_index("name")["region_id"]
    if set(munis) != set(lau.index):
        raise ValueError(f"municipalities differ from LAU 2024: {set(munis) ^ set(lau.index)}")
    levels = [("NUTS0", "NUTS2024", {"LI": wide["Total"]}), ("NUTS2", "NUTS2024", {"LI00": wide["Total"]}),
              ("NUTS3", "NUTS2024", {"LI000": wide["Total"]}), ("LAU", "LAU2024", {lau[m]: wide[m] for m in munis})]
    rows = []
    for level, bv, series in levels:
        for rid, s in series.items():
            s = s[s > 0]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                          category=c, value=float(v), share=v / s.sum(), source_id=SOURCE_ID) for c, v in s.items()]
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    used = sorted(wide.index[wide["Total"] > 0])
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: english(used)}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(), "; categories", d["category"].nunique())
    print(d[d["region_id"] == "LI"].nlargest(6, "share")[["category", "share"]].round(3).values.tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
