"""Liechtenstein in the year 2000 (Amt für Statistik) -> common format, first step of the timeline (QUESTIONS.md
Q125).

Reads   data/raw/liechtenstein/statistik_census2020/*.xlsx          (download_li_census2020.py; time-series sheets)
        data/raw/liechtenstein/statistik_bevoelkerungsstand/*.xlsx  (download_li_statistik.py; time-series sheet)
Writes  data/processed/liechtenstein_statistik_timeline.parquet and the .labels_en.json sidecar

No new download: the two workbooks already in the project carry time series ("Zeitreihen") that go back to the
Population Census of 5 December 2000 and to the population register of 31 December 2000. Year 2000 only (the
census years 2010 and 2015 of the same sheets are not used here).

  religion/religion                   sheet 2.152 "Bevölkerung nach Religion und Heimat seit 1990", first block
                                      (whole population), column 2000: 8 groups, adding up to the published 33 307.
  language/main_language              sheet 2.153 "Bevölkerung nach Hauptsprache und Heimat seit 1990", first block,
                                      column 2000. Cells printed "*" (not available for that year: only
                                      "Norwegisch" in 2000) are left out; the other languages add up to 33 307.
  culture/country_of_birth_group      sheet 2.154 "Bevölkerung nach Wohnland bei Geburt und Wohngemeinde seit 1990":
                                      "Liechtenstein", "Ausland", "Ohne Angabe" for the country and each of the 11
                                      municipalities, rows 2000. The office's notion is the country where the mother
                                      lived at the birth ("Wohnland bei Geburt"), published in these three groups.
                                      (Sheet 2.150 prints other 2000 figures for Liechtenstein / Ohne Angabe, 18 817 /
                                      2 098 instead of 18 521 / 2 394: 2.154 is used because it is the table by
                                      municipality and its three rows add up in every column.)
  culture/citizenship_group           sheet 4.4 "Ständige Bevölkerung nach Nationalität seit 2000" of the
                                      Bevölkerungsstand workbook, row 2000 (permanent population on 31 December
                                      2000, 32 863): "Liechtenstein", "EWR" (EEA of 18 states in 2000), "Schweiz",
                                      "Drittstaaten". Whole country only.
Every partition must add up exactly to the published total of its row / column. `category` keeps the German label
as published (rule 3); English names in the sidecar.

Levels: LI (NUTS 0) and its single NUTS 2 / NUTS 3 region (LI00, LI000) for every variable; the 11 municipalities
(GISCO LAU 2024, matched by name, unchanged since 2000) for country_of_birth_group. Every other region of the levels
used gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_li_census2020 import LABELS_EN as LABELS_2020  # noqa: E402

SOURCE_ID = "liechtenstein/statistik_timeline"
CENSUS_DIR = schema.RAW_DIR / "liechtenstein" / "statistik_census2020"
REGISTER_DIR = schema.RAW_DIR / "liechtenstein" / "statistik_bevoelkerungsstand"
OUT = schema.PROCESSED_DIR / "liechtenstein_statistik_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "liechtenstein_statistik_timeline.labels_en.json"
YEAR = 2000
TOTAL = "Bevölkerung"
NOT_AVAILABLE = "*"
NUTS = [("NUTS0", "LI"), ("NUTS2", "LI00"), ("NUTS3", "LI000")]
BIRTH = ["Liechtenstein", "Ausland", "Ohne Angabe"]
CITIZENSHIP = ["Liechtenstein", "EWR", "Schweiz", "Drittstaaten"]
LABELS_EN = {
    **LABELS_2020,
    "Protestantisch": "Protestant",
    "Übrige westeuropäische Sprachen": "Other Western European languages",
    "Übrige osteuropäische Sprachen": "Other Eastern European languages",
}
LABELS_GROUPS = {
    "country_of_birth_group": {"Liechtenstein": "Liechtenstein", "Ausland": "Abroad", "Ohne Angabe": "Not stated"},
    "citizenship_group": {"Liechtenstein": "Liechtenstein", "EWR": "EEA countries", "Schweiz": "Switzerland",
                          "Drittstaaten": "Third countries"},
}


def workbook(folder: Path):
    files = sorted(folder.glob("*.xlsx"))
    return openpyxl.load_workbook(files[0], read_only=True, data_only=True) if len(files) == 1 else None


def have_raw() -> bool:
    return len(list(CENSUS_DIR.glob("*.xlsx"))) == 1 and len(list(REGISTER_DIR.glob("*.xlsx"))) == 1


def grid(ws) -> list[list]:
    return [list(r) for r in ws.iter_rows(values_only=True)]


def first_block(ws, title: str) -> dict[str, int]:
    """{category: value in 2000} of the first block (whole population) of a 'seit 1990' sheet."""
    rows = grid(ws)
    if title not in str(rows[0][0]):
        raise ValueError(f"{ws.title}: unexpected title {rows[0][0]!r}")
    head = next(i for i, r in enumerate(rows) if YEAR in r and 1990 in r)
    col = rows[head].index(YEAR)
    name_col = rows[head].index(1990) - 1          # the categories sit in the column before the first year
    start = next(i for i in range(head + 1, len(rows)) if rows[i][0] == TOTAL)
    total, out = rows[start][col], {}
    for r in rows[start + 1:]:
        if r[name_col] in (None, ""):                  # next block ("Liechtensteiner ...") or the end
            break
        label = str(r[name_col]).strip()
        v = r[col]
        if v == NOT_AVAILABLE:
            continue
        if not isinstance(v, (int, float)) or v != int(v) or v < 0:
            raise ValueError(f"{ws.title}: {label}: unexpected value {v!r}")
        out[label] = int(v)
    if sum(out.values()) != total:
        raise ValueError(f"{ws.title}: categories add up to {sum(out.values())}, published total {total}")
    return out


def birth_by_municipality(ws) -> tuple[list[str], dict[str, list[int]]]:
    """(municipalities, {group: [Liechtenstein, municipality...]}) of sheet 2.154, rows of the year 2000."""
    rows = grid(ws)
    if "Wohnland bei Geburt und Wohngemeinde" not in str(rows[0][0]):
        raise ValueError(f"{ws.title}: unexpected title {rows[0][0]!r}")
    head = next(i for i, r in enumerate(rows) if "Vaduz" in r)
    first = rows[head].index("Vaduz") - 1          # column of the Liechtenstein total
    munis = [str(x) for x in rows[head][first + 1:] if x is not None]
    if rows[head - 1][first] != "Liechtenstein":
        raise ValueError(f"{ws.title}: unexpected header")
    blocks, label = {}, None
    for r in rows[head + 1:]:
        text = next((str(x).strip() for x in r[:first - 1] if x not in (None, "")), None)
        if text and text.startswith("Veränderung"):
            break
        if text:
            label = text
        if r[first - 1] == YEAR:
            vals = r[first:first + 1 + len(munis)]
            if label in blocks or any(not isinstance(v, (int, float)) or v != int(v) for v in vals):
                raise ValueError(f"{ws.title}: unexpected rows for {label!r}")
            blocks[label] = [int(v) for v in vals]
    if list(blocks) != [TOTAL, *BIRTH]:
        raise ValueError(f"{ws.title}: blocks {list(blocks)}")
    for j, total in enumerate(blocks[TOTAL]):
        if sum(blocks[g][j] for g in BIRTH) != total:
            raise ValueError(f"{ws.title}: column {j} does not add up to {total}")
    if sum(blocks[TOTAL][1:]) != blocks[TOTAL][0]:
        raise ValueError(f"{ws.title}: municipalities do not add up to the country")
    return munis, {g: blocks[g] for g in BIRTH}


def citizenship(ws) -> dict[str, int]:
    """{group: value} of sheet 4.4, row 2000 (31 December 2000)."""
    rows = grid(ws)
    if "Ständige Bevölkerung nach Nationalität seit 2000" not in str(rows[0][0]):
        raise ValueError(f"{ws.title}: unexpected title {rows[0][0]!r}")
    head = next(i for i, r in enumerate(rows) if r[0] == "Jahr")
    names = [x for x in rows[head] if x is not None]
    if names != ["Jahr", "Total", *CITIZENSHIP]:
        raise ValueError(f"{ws.title}: unexpected columns {names}")
    row = next(r for r in rows[head + 1:] if r[0] == YEAR)
    vals = [x for x in row[1:] if isinstance(x, (int, float))]
    total, parts = int(vals[0]), [int(v) for v in vals[1:]]
    if len(parts) != len(CITIZENSHIP) or sum(parts) != total:
        raise ValueError(f"{ws.title}: {parts} do not add up to {total}")
    return dict(zip(CITIZENSHIP, parts))


def transform() -> tuple[pd.DataFrame, dict]:
    census, register = workbook(CENSUS_DIR), workbook(REGISTER_DIR)
    if census is None or register is None:
        raise FileNotFoundError("run download_li_census2020.py and download_li_statistik.py")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau_cat = cat[(cat["boundary_version"] == "LAU2024") & cat["region_id"].str.startswith("LI_")]
    lau = dict(zip(lau_cat["name"], lau_cat["region_id"]))

    rows, labels, used = [], {}, []

    def write(level: str, bv: str, rid: str, layer: str, variable: str, items: dict[str, int]) -> None:
        total = sum(items.values())
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                         category=c, value=v, share=v / total, source_id=SOURCE_ID) for c, v in items.items() if v)

    national = {
        ("religion", "religion"): first_block(census["2.152"], "Bevölkerung nach Religion und Heimat seit 1990"),
        ("language", "main_language"): first_block(census["2.153"],
                                                   "Bevölkerung nach Hauptsprache und Heimat seit 1990"),
        ("culture", "citizenship_group"): citizenship(register["4.4"]),
    }
    for (layer, variable), items in national.items():
        names = LABELS_GROUPS.get(variable, LABELS_EN)
        missing = set(items) - set(names)
        if missing:
            raise ValueError(f"{variable}: no English label for {sorted(missing)}")
        labels[variable] = {c: names[c] for c in items}
        for level, rid in NUTS:
            write(level, "NUTS2024", rid, layer, variable, items)
            used.append((layer, variable, "NUTS2024", level))

    munis, birth = birth_by_municipality(census["2.154"])
    if set(munis) != set(lau):
        raise ValueError(f"2.154: municipalities {set(munis) ^ set(lau)} differ from LAU 2024")
    variable = "country_of_birth_group"
    labels[variable] = dict(LABELS_GROUPS[variable])
    for level, rid in NUTS:
        write(level, "NUTS2024", rid, "culture", variable, {g: v[0] for g, v in birth.items()})
        used.append(("culture", variable, "NUTS2024", level))
    for j, m in enumerate(munis, start=1):
        write("LAU", "LAU2024", lau[m], "culture", variable, {g: v[j] for g, v in birth.items()})
    used.append(("culture", variable, "LAU2024", "LAU"))

    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, bv, level in used
            for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
            if (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / OUT.name
    df.to_parquet(out, index=False)
    (args.out_dir / LABELS_OUT.name).write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; regions", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print(d[d["level"] == "NUTS0"].groupby("variable")["value"].sum().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
