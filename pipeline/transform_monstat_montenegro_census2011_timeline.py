"""Montenegrin 2011 census (MONSTAT tables O17, O18, O19, O10; download_monstat_montenegro_census2011_timeline.py)
-> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/crna_gora/monstat_census2011_timeline/{O17_ethnicity,O18_mother_tongue,O19_religion,O10_citizenship}.xls
Writes  data/processed/crna_gora_monstat_census2011_timeline.csv and the .labels_en.json sidecar

  O17 ethnicity      -> culture/ethnicity
  O18 mother tongue  -> language/mother_tongue
  O19 religion       -> religion/religion
  O10 citizenship    -> culture/citizenship (the column "of which citizens of Montenegro and foreign country" is a
                        subset of "Citizens of Montenegro" and is not a category)
As for the 2023 census (transform_monstat_montenegro.py), only the row "Crna Gora / Montenegro" is used and written
for NUTS0, NUTS2 and NUTS3 (ME, ME00, ME000: one region at every level); the other NUTS 2024 regions of those levels
get 'no data'. The categories must add up exactly to the published total, and the 21 municipalities to the country
(checked; where a municipal cell is confidential, "z" in O10, they must not exceed it). Labels are bilingual: `category` = the Montenegrin part as published (line-break hyphens joined), the
English label = the 2023 census one for the same wording, otherwise the English part of the same header.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "crna_gora/monstat_census2011_timeline"
RAW = schema.RAW_DIR / "crna_gora" / "monstat_census2011_timeline"
OUT = schema.PROCESSED_DIR / "crna_gora_monstat_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "crna_gora_monstat_census2011_timeline.labels_en.json"
YEAR = 2011
REGIONS = {"ME": "NUTS0", "ME00": "NUTS2", "ME000": "NUTS3"}
# file: (layer, variable, title start, rows holding the Montenegrin / English labels, columns that are subtotals)
TABLES = {
    "O17_ethnicity.xls": ("culture", "ethnicity", "Tabela O17.", (3, 4), ()),
    "O18_mother_tongue.xls": ("language", "mother_tongue", "Tabela O18.", (3, 4), ()),
    "O19_religion.xls": ("religion", "religion", "Tabela O19.", (3, 4), ()),
    "O10_citizenship.xls": ("culture", "citizenship", "Tabela O10.", (2, 2), (3,)),
}
COUNTRY = "crna gora / montenegro"
MUNICIPALITIES = 21
JOIN = {"drža- vljan": "državljan", "vjeroispo-vijesti": "vjeroispovijesti"}   # words broken across lines


def cell(x) -> str:
    return "" if pd.isna(x) else " ".join(str(x).split())


def number(x) -> int | None:
    """Count; "3 615" -> 3615; "z" (confidential, municipal cells of O10) -> None."""
    s = cell(x).replace(" ", "")
    if s == "z":
        return None
    if isinstance(x, (int, float)) and x == int(x) or s.isdigit():
        return int(float(s))
    raise ValueError(f"unexpected cell {x!r}")


def split(montenegrin: str, english: str) -> tuple[str, str]:
    """('Crnogorci/', 'Montenegrins') -> ('Crnogorci', 'Montenegrins'); 'Bez odgovora/ No reply' -> both parts."""
    for a, b in JOIN.items():
        montenegrin, english = montenegrin.replace(a, b), english.replace(a, b)
    parts = [p.strip() for p in montenegrin.split("/") if p.strip()]
    orig = parts[0].replace("- ", "-")
    en = (parts[1] if len(parts) > 1 else english.split("/")[-1].strip()) if montenegrin != english else \
        (parts[1] if len(parts) > 1 else "")
    return orig, " ".join(en.replace(" -", "-").split())


def read(fname: str) -> tuple[list[tuple[str, str]], int, list[int], int]:
    """(labels [(Montenegrin, English)], country total, country values, number of municipalities summed)."""
    _, _, title, (row_me, row_en), skip = TABLES[fname]
    x = pd.read_excel(RAW / fname, sheet_name=0, header=None, dtype=object)
    if not cell(x.iat[0, 0]).startswith(title):
        raise ValueError(f"{fname}: title {x.iat[0, 0]!r}")
    cols = [j for j in range(2, x.shape[1]) if j not in skip]
    labels = [split(cell(x.iat[row_me, j]), cell(x.iat[row_en, j])) for j in cols]
    if any(not o or not e for o, e in labels):
        raise ValueError(f"{fname}: labels {labels}")
    rows = [r for _, r in x.iterrows() if cell(r[0]) and isinstance(r[1], (int, float)) and not pd.isna(r[1])]
    country = [r for r in rows if cell(r[0]).lower() == COUNTRY]
    munis = [r for r in rows if cell(r[0]).lower() != COUNTRY]
    if len(country) != 1 or len(munis) != MUNICIPALITIES:
        raise ValueError(f"{fname}: {len(country)} country rows, {len(munis)} municipalities")
    c = [None] + [number(v) for v in list(country[0])[1:]]
    if None in c[1:]:
        raise ValueError(f"{fname}: confidential cell in the country row")
    for j in [1] + cols:
        m = [number(r[j]) for r in munis]
        if (sum(v for v in m if v) != c[j]) if None not in m else (sum(v for v in m if v) > c[j]):
            raise ValueError(f"{fname}: municipalities do not add up to the country in column {j}")
    return labels, c[1], [c[j] for j in cols], len(munis)


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2023 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("crna_gora/monstat_census2023") or {}).items()}
    rows, labels_en = [], {}
    for fname, (layer, variable, *_rest) in TABLES.items():
        labels, total, values, _ = read(fname)
        if sum(values) != total:
            raise ValueError(f"{fname}: categories {sum(values)} vs total {total}")
        names = [o for o, _ in labels]
        if len(set(names)) != len(names):
            raise ValueError(f"{fname}: duplicate labels {names}")
        for rid, level in REGIONS.items():
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=o, value=v, share=v / total, source_id=SOURCE_ID)
                     for o, v in zip(names, values) if v]
        labels_en[variable] = {o: en2023.get(variable, {}).get(o) or e for o, e in labels}
        print(fname, variable, len(labels), "categories, total", total)
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, *_r in TABLES.values()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in REGIONS.values() and rid not in REGIONS]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
