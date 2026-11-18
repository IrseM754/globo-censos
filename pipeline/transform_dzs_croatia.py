"""Croatian Census 2021 (DZS, population by towns/municipalities workbook) -> common format.

Sheets 1-4: ethnicity, religion, citizenship, mother tongue. Rows used: the Republic of Croatia
(NUTS0 HR) and the 21 counties (NUTS3; county rows have an empty "local self-government unit").
Every column pair "<label>" / "<label>, %" after Total is a published category; '-' means zero.
In the citizenship sheet "Out of that: Croatian and other" is a subset of "Croatian - all" and is
excluded from the partition. The partition must add up exactly to the published Total (checked);
share = value / Total. All other NUTS2024 regions of the same levels get 'no data'.

Writes data/processed/hrvatska_dzs_census2021.csv and
data/processed/hrvatska_dzs_census2021.labels_en.json ({variable: {croatian label: English label}},
the English labels published by DZS, read by build_categories.py).
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "hrvatska/dzs_census2021"
XLSX = schema.RAW_DIR / "hrvatska" / "dzs_census2021" / "popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx"
OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2021.csv"
LABELS_OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2021.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2021
HEADER_ROW = 8
# sheet -> (layer, variable, Croatian labels excluded from the partition)
SHEETS = {
    "1.": ("culture", "ethnicity", set()),
    "2.": ("religion", "religion", set()),
    "3.": ("culture", "citizenship", {"od toga: hrvatsko i drugo"}),
    "4.": ("language", "mother_tongue", set()),
}
# Sub-columns under a merged group header (row 7) whose own label is not self-explanatory:
# the group label is prepended, as the workbook shows it ("Hrvatsko / Croatian" -> "svega / All").
GROUPED = {("3.", "svega"): ("Hrvatsko, svega", "Croatian, all")}
# Column 6 (index 5) is Total; categories start at index 7 in value/% pairs.
TOTAL_COL, FIRST_CAT_COL = 5, 7


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", str(s)).strip().lower()
    return s.removesuffix(" županija").strip()


def split_label(header: str) -> tuple[str, str]:
    """'Hrvati   \\nCroats' -> ('Hrvati', 'Croats'); footnote markers like '1)' removed."""
    parts = [p.strip() for p in str(header).split("\n") if p.strip()]
    hr, en = parts[0], (parts[1] if len(parts) > 1 else parts[0])
    return hr.replace("1)", "").strip(), en.replace("1)", "").strip()


def num(v) -> int:
    if v in (None, "-", ""):
        return 0
    return int(v)


def county_codes() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    hr3 = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("HR")]
    return {norm(n): rid for n, rid in zip(hr3["name"], hr3["region_id"])}


def read_sheet(ws, layer: str, variable: str, excluded: set, codes: dict, labels: dict) -> list[dict]:
    rows_iter = ws.iter_rows(min_row=HEADER_ROW, values_only=True)
    header = next(rows_iter)
    cats = []
    for i in range(FIRST_CAT_COL, len(header), 2):
        if header[i] is None:
            continue
        hr, en = split_label(header[i])
        if hr.lower() in excluded:
            continue
        hr, en = GROUPED.get((ws.title, hr), (hr, en))
        cats.append((i, hr))
        labels.setdefault(variable, {})[hr] = en
    out, seen = [], set()
    for r in rows_iter:
        if not r or r[0] is None or r[1] is not None or not isinstance(r[TOTAL_COL], (int, float)):
            continue  # blank / footnote / town-municipality row
        name = str(r[0]).strip()
        if name == "Republika Hrvatska":
            rid, level = "HR", "NUTS0"
        else:
            rid, level = codes[norm(name)], "NUTS3"  # KeyError = unmatched county, fail loudly
        total = num(r[TOTAL_COL])
        vals = {hr: num(r[i]) for i, hr in cats}
        if sum(vals.values()) != total:
            raise ValueError(f"{ws.title} {name}: partition {sum(vals.values())} != total {total}")
        seen.add(rid)
        for hr, v in vals.items():
            if v:
                out.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                layer=layer, variable=variable, category=hr, value=v,
                                share=v / total, source_id=SOURCE_ID))
    if len(seen) != 22:
        raise ValueError(f"{ws.title}: expected 22 regions (HR + 21 counties), got {len(seen)}")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    codes = county_codes()
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    labels: dict = {}
    rows: list[dict] = []
    for sheet, (layer, variable, excluded) in SHEETS.items():
        rows += read_sheet(wb[sheet], layer, variable, excluded, codes, labels)
    # 'no data' for every other region of the levels used (validator: full geometry coverage).
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for _, (layer, variable, _excl) in SHEETS.items():
        for level in ("NUTS0", "NUTS3"):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (layer, variable, rid) not in have:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
