"""Liechtenstein, Population Census 2020: religion, main language and language at home by municipality -> common format.

Reads   data/raw/liechtenstein/statistik_census2020/*.xlsx   (download_li_census2020.py)
Writes  data/processed/liechtenstein_census2020.parquet and the .labels_en.json sidecar

Permanent resident population on 31 December 2020. Sheets 1.108 (religion), 1.111 (Hauptsprache = main language)
and 1.115 (Sprache zu Hause = language spoken at home); only the first block of each (whole population: the later
blocks split it by nationality or sex). One answer per person in every table: the categories add up exactly to the
row "Bevölkerung" in every municipality and in the country (checked), so share = value / that total. `category`
keeps the German label as published (rule 3); the English display names in LABELS_EN are plain translations of
language and religion names (no ethnonyms or disputed names involved).

Levels: LI (NUTS 0) and its single NUTS 2 / NUTS 3 region (LI00, LI000), which are the whole country, and the 11
municipalities = GISCO LAU 2024 (matched by name, checked one to one). Every other region of the NUTS 2024 and LAU
2024 catalogues gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "liechtenstein/statistik_census2020"
RAW = schema.RAW_DIR / "liechtenstein" / "statistik_census2020"
OUT = schema.PROCESSED_DIR / "liechtenstein_census2020.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "liechtenstein_census2020.labels_en.json"
YEAR = 2020
TOTAL = "Bevölkerung"
# variable -> (layer, sheet)
SHEETS = {"religion": ("religion", "1.108"), "main_language": ("language", "1.111"),
          "language_at_home": ("language", "1.115")}
LABELS_EN = {
    "Römisch-katholisch": "Roman Catholic", "Evangelisch (reformiert, protestantisch)":
    "Protestant (Reformed, Protestant)", "Evangelisch-lutherisch": "Evangelical Lutheran",
    "Andere protestantische Kirchen": "Other Protestant churches", "Christlich-orthodox": "Christian Orthodox",
    "Andere christliche Kirchen": "Other Christian churches", "Islamisch": "Islamic", "Buddhistisch": "Buddhist",
    "Andere Religionen": "Other religions", "Keine Zugehörigkeit": "No religious affiliation",
    "Ohne Angabe": "Not stated",
    "Deutsch": "German", "Französisch": "French", "Italienisch": "Italian", "Rätoromanisch": "Romansh",
    "Englisch": "English", "Niederländisch": "Dutch", "Spanisch": "Spanish", "Portugiesisch": "Portuguese",
    "Dänisch": "Danish", "Norwegisch": "Norwegian", "Schwedisch": "Swedish", "Finnisch": "Finnish",
    "Übrige nordeuropäische Sprachen": "Other Northern European languages",
    "Serbisch und Kroatisch": "Serbian and Croatian", "Serbisch/ Kroatisch": "Serbian/Croatian",
    "Russisch": "Russian", "Polnisch": "Polish", "Tschechisch": "Czech", "Slowakisch": "Slovak",
    "Mazedonisch": "Macedonian", "Liechtensteiner Dialekt": "Liechtenstein dialect",
    "Anderer deutschsprachiger Dialekt": "Other German dialect", "Hochdeutsch": "Standard German",
    "Albanisch": "Albanian", "Türkisch": "Turkish", "Übrige Sprachen": "Other languages",
    "Afrikanische Sprachen": "African languages", "Arabisch": "Arabic", "Bulgarisch": "Bulgarian",
    "Griechisch": "Greek", "Indoarische und drawidische Sprachen": "Indo-Aryan and Dravidian languages",
    "Ostasiatische Sprachen": "East Asian languages", "Rumänisch": "Romanian", "Slowenisch": "Slovenian",
    "Ungarisch": "Hungarian", "Westasiatische Sprachen": "West Asian languages",
}


def first_block(ws) -> tuple[list[str], dict[str, list[float]]]:
    """(municipality names, {category: [Liechtenstein, municipality...]}) of the sheet's first block."""
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    head = next(i for i, r in enumerate(rows) if "Vaduz" in [str(x) for x in r if x is not None])
    munis = [str(x) for x in rows[head] if x is not None]
    first = rows[head].index("Vaduz") - 1   # column of the Liechtenstein total; labels sit in the columns before it
    start = next(i for i in range(head + 1, len(rows)) if rows[i] and rows[i][0] == TOTAL)
    total = [float(x) for x in rows[start][first:] if x is not None]
    block, sums = {}, [0.0] * len(total)
    for r in rows[start + 1:]:
        label = " ".join(" ".join(str(x) for x in r[:first] if x not in (None, "")).split())
        vals = [x for x in r[first:] if x is not None]
        if not label and not vals:
            continue   # blank spacer row
        if not label or len(vals) != len(total):
            break
        if sums == total:
            break   # the next block (another population group or sex) starts here
        block[label] = [float(v) for v in vals]
        sums = [a + b for a, b in zip(sums, block[label])]
    if sums != total:
        raise ValueError(f"{ws.title}: categories {sums} do not add up to the totals {total}")
    if len(munis) + 1 != len(total):
        raise ValueError(f"{ws.title}: {len(munis)} municipalities, {len(total)} columns")
    return munis, block


def transform() -> tuple[pd.DataFrame, dict]:
    (path,) = RAW.glob("*.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau_cat = cat[(cat["boundary_version"] == "LAU2024") & cat["region_id"].str.startswith("LI_")]
    lau = dict(zip(lau_cat["name"], lau_cat["region_id"]))
    rows, labels = [], {}
    for variable, (layer, sheet) in SHEETS.items():
        munis, block = first_block(wb[sheet])
        if set(munis) != set(lau):
            raise ValueError(f"{sheet}: municipalities {set(munis) ^ set(lau)} differ from LAU 2024")
        missing = set(block) - set(LABELS_EN)
        if missing:
            raise ValueError(f"{sheet}: no English label for {sorted(missing)}")
        labels[variable] = {c: LABELS_EN[c] for c in block}
        cols = [("NUTS0", "NUTS2024", "LI", 0), ("NUTS2", "NUTS2024", "LI00", 0), ("NUTS3", "NUTS2024", "LI000", 0)]
        cols += [("LAU", "LAU2024", lau[m], i + 1) for i, m in enumerate(munis)]
        have = set()
        for level, bv, rid, j in cols:
            tot = sum(v[j] for v in block.values())
            have.add((bv, level, rid))
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=c, value=v[j], share=v[j] / tot, source_id=SOURCE_ID)
                     for c, v in block.items() if v[j] > 0]
        for bv, level in (("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")):
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if (bv, level, rid) not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions", d.groupby(["variable", "level"])["region_id"].nunique().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
