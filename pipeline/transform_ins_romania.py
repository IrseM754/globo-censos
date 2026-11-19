"""Romanian census 2021 (INS, RPL 2021 final results), tables 2.02-2.04 -> common format.

  Tabel 2.02 ethnicity     -> culture/ethnicity
  Tabel 2.03 mother tongue -> language/mother_tongue
  Tabel 2.04 religion      -> religion/religion
  Tabel 1.06 place of birth (sheet 1.6.2) -> culture/place_of_birth at NUTS0, NUTS3 and LAU (no NUTS2 rows);
             see place_of_birth(). Country of citizenship (table 1.18, counties) is not used: Eurostat
             cens_21ctz_r3 already gives it for Romania at NUTS0/2/3 (`citizenship_country`).
(see data/raw/romania/ins_census2021/SOURCE.md)

Geography (rows are named, not coded):
  sheet x.1: ROMANIA -> NUTS0 RO; development regions -> NUTS2 and counties -> NUTS3 (NUTS2024), matched by
             name without diacritics/punctuation against the NUTS names; MACROREGIUNEA 1-4 (NUTS1) not used.
  sheet x.2: county rows (checked equal to sheet x.1) and their municipalities, towns and communes -> LAU 2024
             `RO_<SIRUTA>`, matched by name within the county (NUTS3 of the official LAU 2024 -> NUTS 2024
             correspondence); "MUNICIPIUL"/"ORAS" prefixes dropped. Four spellings differ between the census
             and GISCO and are mapped explicitly (ALIASES). Every LAU unit of Romania must be matched once.
Regions of those levels without data get 'no data' (validator coverage), as for the other LAU sources.

Values: "-" = zero (not written); "*" = confidential. Where a row has confidential cells, the difference
between the published total and the sum of the published categories is written as the residual category
"Not published (confidential)" (Q16 = B; nothing is estimated); rows without "*" must add up exactly.
"Informatie nedisponibila" (information not available) is a published category and is kept.
`category` = Romanian label as published (sheet x.1 spelling); no English edition -> categories.yaml
entries need review (translations of ethnonyms/religions are not invented).

Writes data/processed/romania_ins_census2021.parquet.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "romania/ins_census2021"
RAW = schema.RAW_DIR / "romania" / "ins_census2021"
OUT = schema.PROCESSED_DIR / "romania_ins_census2021.parquet"
YEAR = 2021
# workbook -> (layer, variable, expected start of the sheet x.1 title)
BOOKS = {
    "Tabel-2.02.1-si-Tabel-2.02.2.xlsx": ("culture", "ethnicity", "2.2.1 POPULATIA REZIDENTA DUPA ETNIE"),
    "Tabel-2.03.1-si-Tabel-2.03.2.xlsx": ("language", "mother_tongue", "2.3.1 POPULATIA REZIDENTA DUPA LIMBA MATERNA"),
    "Tabel-2.04.1-si-Tabel-2.04.2.xlsx": ("religion", "religion", "2.4.1 POPULATIA REZIDENTA DUPA RELIGIE"),
}
# Table 1.6 place of birth (sheet 1.6.2: ROMANIA, counties, municipalities; columns 1-11 after the name)
BIRTH_BOOK, BIRTH_SHEET = "1.06_1.06.1-si-1.06.2.xls", "tab 1.6.2"
BIRTH_TITLE = "1.6.2. POPULATIA REZIDENTA DUPA LOCUL NASTERII"
# value columns (0 = column 2 of the table): 0 census locality; 1 other locality of the county (2 urban,
# 3 rural); 4 other county (5 urban, 6 rural); 7 other country (8 EU, 9 non-EU). Leaves = finest partition.
BIRTH_LEAVES = (0, 2, 3, 5, 6, 8, 9)
BIRTH_LABELS = [
    "Localitatea de recenzare",
    "Alta localitate din judetul de recenzare: Urban",
    "Alta localitate din judetul de recenzare: Rural",
    "Alt judet: Urban",
    "Alt judet: Rural",
    "Alta tara: Alta tara UE",
    "Alta tara: Alta tara din afara UE",
]
BUCHAREST_NUTS3, BUCHAREST_LAU = "RO321", "RO_179132"
HEADER_ROW, NUMBER_ROW = 3, 4
N_CATEGORIES = 23
# (NUTS3, normalised census name) -> LAU 2024 id, for the names spelled differently in GISCO (checked by hand:
# same commune, the GISCO unit is the only one left unmatched in that county).
ALIASES = {
    ("RO113", "RASCA"): "RO_59238",                  # GISCO "Rişca"
    ("RO123", "SFANTUGHEORGHE"): "RO_63394",         # GISCO "Municipiul Sfântul Gheorghe"
    ("RO224", "SUHURLUI"): "RO_77601",               # GISCO "Suhurului"
    ("RO322", "DOBROESTI"): "RO_179310",             # GISCO "Dobroieşti"
}
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}
CONFIDENTIAL = "*"


def norm(s) -> str:
    """Upper-case ASCII letters only, without a leading MUNICIPIUL/ORAS."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()
    s = re.sub(r"^(MUNICIPIUL|ORAS)\s+", "", s)
    return re.sub(r"[^A-Z]", "", s)


def label(s) -> str:
    return " ".join(str(s).split())


def cells(row: tuple) -> tuple[int, list[int | None]]:
    """(total, category values); None = confidential."""
    total = row[1]
    if isinstance(total, bool) or not isinstance(total, int) or total <= 0:
        raise ValueError(f"{row[0]!r}: bad total {total!r}")
    vals = []
    for v in row[2:2 + N_CATEGORIES]:
        if isinstance(v, str) and v.strip() == "-":
            vals.append(0)
        elif isinstance(v, str) and v.strip() in (CONFIDENTIAL, CONFIDENTIAL * 2):  # one "**" (mother tongue, Tandarei)
            vals.append(None)
        elif isinstance(v, int) and not isinstance(v, bool) and v >= 0:
            vals.append(v)
        else:
            raise ValueError(f"{row[0]!r}: unexpected cell {v!r}")
    return total, vals


def read_sheet(ws, title: str | None) -> tuple[list[str], list[tuple]]:
    rows = [tuple(r) for r in ws.iter_rows(values_only=True)]
    if title and not str(rows[0][1]).startswith(title):  # title in column B
        raise ValueError(f"{ws.title}: unexpected title {rows[0][1]!r}")
    labels = [label(c) for c in rows[HEADER_ROW][2:2 + N_CATEGORIES]]
    numbers = [str(c) for c in rows[NUMBER_ROW][1:2 + N_CATEGORIES]]
    if numbers != [str(i) for i in range(1, N_CATEGORIES + 2)] or any(not x for x in labels):
        raise ValueError(f"{ws.title}: unexpected header {labels} / {numbers}")
    data = [r for r in rows[NUMBER_ROW + 1:] if r and isinstance(r[0], str) and isinstance(r[1], int)]
    return labels, data


def merge(a: tuple[int, list], b: tuple[int, list], where: str) -> tuple[int, list]:
    """Combine the two publications of a county row: they must agree wherever both publish a value; a cell
    confidential in one and published in the other takes the published value."""
    if a[0] != b[0]:
        raise ValueError(f"{where}: totals differ ({a[0]} / {b[0]})")
    out = []
    for x, y in zip(a[1], b[1]):
        if x is not None and y is not None and x != y:
            raise ValueError(f"{where}: values differ between sheets ({x} / {y})")
        out.append(x if x is not None else y)
    return a[0], out


def rows_for(tgt: tuple, layer: str, variable: str, labels: list[str], total: int, vals: list) -> list[dict]:
    rid, lvl, bv = tgt
    published = sum(v for v in vals if v)
    residual = total - published
    if residual < 0 or (residual and None not in vals):
        raise ValueError(f"{variable} {rid}: categories {published} vs total {total}")
    out = [(lab, v) for lab, v in zip(labels, vals) if v]
    if residual:
        out.append((schema.NOT_PUBLISHED_CONFIDENTIAL, residual))
    return [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=lab, value=v, share=v / total, source_id=SOURCE_ID) for lab, v in out]


def xls_number(v) -> int | None:
    """Cell of the legacy .xls table: float count, "-" = zero, "*" = confidential (None)."""
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, str) and v.strip() == CONFIDENTIAL:
        return None
    if isinstance(v, float) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def lost_i_match(raw: str, county: str, lau_by_name: dict) -> str | None:
    """LAU id for a name of table 1.06 where some "ȚI" lost the I: try every Ț as Ț or ȚI; unique match only."""
    parts = raw.split("Ț")
    found = set()
    for mask in range(1, 2 ** (len(parts) - 1)):
        s = parts[0]
        for k, part in enumerate(parts[1:]):
            s += ("ȚI" if mask >> k & 1 else "Ț") + part
        if (county, norm(s)) in lau_by_name:
            found.add(lau_by_name[(county, norm(s))])
    return found.pop() if len(found) == 1 else None


def place_of_birth(by_name: dict, lau_by_name: dict, ro_lau: set[str], pop: dict[str, int]) -> list[dict]:
    """Table 1.6.2 -> culture/place_of_birth at NUTS0, NUTS3 and LAU (finest published partition).

    Rows are not indented, and some communes share a county's name (e.g. Calarasi, Satu Mare), so a row is a
    county row only if its name is a county's and its total equals that county's resident population in
    table 2.02 (`pop`). In this file "TI" after T-comma often lost its I ("DOROBANȚ" = Dorobanți), so a name
    not found is retried with "Ț" -> "ȚI". Every matched unit must have the same total as in table 2.02."""
    import xlrd  # legacy .xls only here
    sh = xlrd.open_workbook(RAW / BIRTH_BOOK).sheet_by_name(BIRTH_SHEET)
    if not str(sh.cell_value(1, 0)).startswith(BIRTH_TITLE):
        raise ValueError(f"{BIRTH_BOOK}: unexpected title {sh.cell_value(1, 0)!r}")
    numbers = [str(c) for c in sh.row_values(6)[:12]]
    if numbers != ["A"] + [f"{i}.0" for i in range(1, 12)]:
        raise ValueError(f"{BIRTH_BOOK}: unexpected column numbers {numbers}")
    out, county, seen, counties, county_rows = [], None, set(), set(), {}
    for i in range(7, sh.nrows):
        r = sh.row_values(i)
        if not isinstance(r[0], str) or not r[0].strip() or not isinstance(r[1], float):
            continue
        name, total = norm(r[0]), xls_number(r[1])
        v = [xls_number(x) for x in r[2:12]]
        for parent, kids in ((1, (2, 3)), (4, (5, 6)), (7, (8, 9))):  # published subtotals must add up
            if None not in (v[parent], *(v[k] for k in kids)) and v[parent] != sum(v[k] for k in kids):
                raise ValueError(f"{BIRTH_BOOK} {r[0]!r}: subtotal column {parent + 2} does not add up")
        vals = [v[j] for j in BIRTH_LEAVES]
        if name == "ROMANIA":
            tgt = ("RO", "NUTS0", "NUTS2024")
        elif (by_name.get(("NUTS3", name)) not in (None, county)
              and pop[by_name[("NUTS3", name)]] == total):
            county = by_name[("NUTS3", name)]
            counties.add(county)
            county_rows[county] = (total, vals)
            tgt = (county, "NUTS3", "NUTS2024")
        else:  # municipality (Bucharest's municipality row repeats its county row)
            rid = lau_by_name.get((county, name)) or lost_i_match(r[0], county, lau_by_name)
            if rid is None or rid in seen or pop[rid] != total:
                raise ValueError(f"{BIRTH_BOOK}: {r[0]!r} ({county}) not matched to a single LAU unit "
                                 f"with the same population")
            seen.add(rid)
            tgt = (rid, "LAU", "LAU2024")
        out += rows_for(tgt, "culture", "place_of_birth", BIRTH_LABELS, total, vals)
    # Bucharest (county = one LAU unit) has only its county row in this table: same territory and population.
    if BUCHAREST_LAU not in seen and pop[BUCHAREST_LAU] == county_rows[BUCHAREST_NUTS3][0]:
        seen.add(BUCHAREST_LAU)
        out += rows_for((BUCHAREST_LAU, "LAU", "LAU2024"), "culture", "place_of_birth", BIRTH_LABELS,
                        *county_rows[BUCHAREST_NUTS3])
    if len(counties) != 42 or seen != ro_lau:
        raise ValueError(f"{BIRTH_BOOK}: {len(counties)} counties; LAU without row: {sorted(ro_lau - seen)}")
    return out


def catalog():
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    lau_n3 = dict(zip(corr["lau_id"], corr["nuts3"]))
    nuts = reg[(reg["boundary_version"] == "NUTS2024") & reg["region_id"].str.startswith("RO")]
    by_name = {(lv, norm(n)): rid for rid, n, lv in zip(nuts["region_id"], nuts["name"], nuts["level"])}
    lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("RO_")]
    lau_by_name: dict[tuple[str, str], str] = {}
    for rid, n in zip(lau["region_id"], lau["name"]):
        key = (lau_n3[rid], norm(n))
        if key in lau_by_name:
            raise ValueError(f"two LAU units named {n!r} in {key[0]}")
        lau_by_name[key] = rid
    lau_by_name.update(ALIASES)
    return reg, by_name, lau_by_name, set(lau["region_id"])


def transform() -> pd.DataFrame:
    reg, by_name, lau_by_name, ro_lau = catalog()
    rows, pop = [], {}  # pop: resident population per NUTS3/LAU id (table 2.02), to check table 1.06
    for book, (layer, variable, title) in BOOKS.items():
        wb = openpyxl.load_workbook(RAW / book, read_only=True)
        try:
            labels, top = read_sheet(wb.worksheets[0], title)
            labels2, local = read_sheet(wb.worksheets[1], None)
        finally:
            wb.close()
        if [norm(x) for x in labels] != [norm(x) for x in labels2]:
            raise ValueError(f"{book}: category headers differ between sheets: {labels} / {labels2}")
        county_vals = {}
        for r in top:
            name = norm(r[0])
            total, vals = cells(r)
            if name == "ROMANIA":
                tgt = ("RO", "NUTS0", "NUTS2024")
            elif name.startswith("MACROREGIUNEA"):
                continue
            elif ("NUTS2", name) in by_name:
                tgt = (by_name[("NUTS2", name)], "NUTS2", "NUTS2024")
            elif ("NUTS3", name) in by_name:
                county_vals[by_name[("NUTS3", name)]] = (total, vals)
                continue  # written after sheet x.2, which may publish more of its cells
            else:
                raise ValueError(f"{book}: region {r[0]!r} not found in NUTS 2024")
            rows += rows_for(tgt, layer, variable, labels, total, vals)
        if len(county_vals) != 42:
            raise ValueError(f"{book}: {len(county_vals)} counties, expected 42")
        county, seen, county_merged = None, set(), {}
        for r in local:
            name, total_vals = norm(r[0]), cells(r)
            if name == "ROMANIA":
                continue
            if not r[0].startswith(" "):
                county = by_name.get(("NUTS3", name))
                if county is None:
                    raise ValueError(f"{book}: county row {r[0]!r} not in NUTS 2024")
                merged = merge(county_vals[county], total_vals, f"{book} {r[0]!r}")
                if merged != county_vals[county]:
                    county_merged[county] = merged
                continue
            rid = lau_by_name.get((county, name))
            if rid is None or rid in seen:
                raise ValueError(f"{book}: {r[0]!r} ({county}) not matched to a single LAU unit")
            seen.add(rid)
            if pop.setdefault(rid, total_vals[0]) != total_vals[0]:
                raise ValueError(f"{book}: population of {rid} differs between tables")
            rows += rows_for((rid, "LAU", "LAU2024"), layer, variable, labels, *total_vals)
        if seen != ro_lau:
            raise ValueError(f"{book}: LAU units without census row: {sorted(ro_lau - seen)}")
        for n3, (total, vals) in county_vals.items():
            total, vals = county_merged.get(n3, (total, vals))
            if pop.setdefault(n3, total) != total:
                raise ValueError(f"{book}: population of {n3} differs between tables")
            rows += rows_for((n3, "NUTS3", "NUTS2024"), layer, variable, labels, total, vals)
        print(f"{variable}: {len(county_merged)} counties with cells published only in sheet x.2")
    rows += place_of_birth(by_name, lau_by_name, ro_lau, pop)
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _ in [*BOOKS.values(), ("culture", "place_of_birth", None)]:
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    conf = d[d["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print("regions with a confidential residual:", conf.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("max confidential share:", conf.groupby("variable")["share"].max().round(4).to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
