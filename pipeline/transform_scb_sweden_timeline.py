"""Sweden, SCB older years (download_scb_sweden_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/sverige/scb_timeline/*.json
Writes  data/processed/sverige_scb_timeline.parquet and the .labels_en.json sidecar

Same variables, regions and rules as transform_scb_sweden.py (the newest year), one block per year:
  country_of_birth            BE0101E/FolkmRegFlandK: the 21 counties (= NUTS 3) and 290 municipalities (LAU) as
                              published; Sweden (NUTS 0) and the NUTS 2 regions as sums of their counties (the table
                              has no national row). Names as published in each year's English edition.
  foreign_swedish_background  BE0101Q/UtlSvBakgFin: the published cells of every age and both sexes summed per region
                              (the table has no total row), same regions.
Before 2025 SCB published exact counts (no Cell Key noise), so every total is the sum of its categories.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row in every year.
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "sverige/scb_timeline"
RAW = schema.RAW_DIR / "sverige" / "scb_timeline"
OUT = schema.PROCESSED_DIR / "sverige_scb_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "sverige_scb_timeline.labels_en.json"
LAYER = "culture"


def cube(path: Path) -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    j = json.loads(path.read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    return df, {d: j["dimension"][d]["category"]["label"] for d in dims}


def regions(wide: pd.DataFrame, lau: pd.DataFrame) -> list[tuple[str, str, dict]]:
    """(level, boundary version, {region_id: leaves}) from a frame indexed by SCB region code."""
    counties = [r for r in wide.index if len(r) == 2 and r != "00"]
    municipalities = [r for r in wide.index if len(r) == 4]
    county_nuts3 = lau.drop_duplicates("county").set_index("county")["nuts3"]
    if set(municipalities) != set(lau.index) or set(counties) != set(county_nuts3.index):
        raise ValueError("regions differ from LAU 2024 / counties")
    n3 = wide.loc[counties].set_axis([county_nuts3[c] for c in counties])
    n2 = n3.groupby(n3.index.str[:4]).sum()
    return [("NUTS0", "NUTS2024", {"SE": n3.sum()}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
            ("NUTS3", "NUTS2024", dict(n3.iterrows())),
            ("LAU", "LAU2024", {lau.at[m, "lau_id"]: wide.loc[m] for m in municipalities})]


def birth(path: Path, lau: pd.DataFrame):
    df, labels = cube(path)
    lab = {k: v.strip() for k, v in labels["Fodelseregion"].items()}
    wide = df.pivot(index="Region", columns="Fodelseregion", values="value").fillna(0.0)
    cols = [c for c in wide.columns if c != "TOTfod"]
    gap = (wide["TOTfod"] - wide[cols].sum(axis=1)).abs().max()
    if gap > 0:
        raise ValueError(f"{path.name}: total differs from the sum of countries by {gap}")
    return "country_of_birth", regions(wide[cols], lau), lab


def background(paths: list[Path], lau: pd.DataFrame):
    frames, lab = [], {}
    for p in paths:
        df, labels = cube(p)
        frames.append(df)
        lab = {k: v.strip()[:1].upper() + v.strip()[1:] for k, v in labels["UtlBakgrund"].items()}
    df = pd.concat(frames)
    wide = df.groupby(["Region", "UtlBakgrund"])["value"].sum().unstack().fillna(0.0)
    if wide.loc["00"].sum() != wide.loc[[r for r in wide.index if len(r) == 2 and r != "00"]].sum().sum():
        raise ValueError("background: country total differs from the sum of counties")
    return "foreign_swedish_background", regions(wide.drop(index="00"), lau), lab


def transform() -> tuple[pd.DataFrame, dict]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SE_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["county"] = lau["muni"].str[:2]
    lau = lau.set_index("muni")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    years = sorted({int(m.group(1)) for p in RAW.glob("*.json") if (m := re.search(r"_(\d{4})", p.name))})
    rows, labels = [], {}
    for year in years:
        blocks = [birth(RAW / f"FolkmRegFlandK_{year}.json", lau),
                  background(sorted(RAW.glob(f"UtlSvBakgFin_{year}_*.json")), lau)]
        for variable, levels, lab in blocks:
            labels.setdefault(variable, {})
            for level, bv, series in levels:
                for rid, s in series.items():
                    s = s[s > 0]
                    tot = s.sum()
                    for code, v in s.items():
                        labels[variable][lab[code]] = lab[code]
                        rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                         variable=variable, category=lab[code], value=v, share=v / tot,
                                         source_id=SOURCE_ID))
                have = set(series)
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                         if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; years", sorted(df["year"].unique()), "; categories",
          d.groupby(["variable", "year"])["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
