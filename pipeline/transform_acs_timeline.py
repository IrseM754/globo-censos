"""Older ACS 5-year estimates (download_acs_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/eeuu/acs5_2024_timeline/<year>/
Writes  data/processed/eeuu_acs5_2024_timeline.parquet

Same tables, variables, leaves and shares as transform_acs.py (its transform_release is reused), for the 5-year
releases 2007-2011, 2012-2016 and 2017-2021 (year = last year of the period), county, state and nation levels (the
nation = the published United States record, 50 states and DC, region_id `US`; never a sum of states):
  B03002 race and Hispanic origin, B04006 ancestry, B05012 + B05006 place of birth (whole population), C16001
  language spoken at home (2011: B16001, the release has no C16001; its level-1 rows, as for C16001), B05001
  citizenship status.
B05006 alone (foreign-born only) is left out: the map ranks foreign-only figures against the newest population.
Categories are the labels published in each release's own table shells (they can differ from the newest release).
  2021  Table-Based Summary File (same reader as the newest release).
  2016, 2011  Sequence-Based Summary File: the table's cells are the columns given by the release's lookup (start
        position, number of cells) in the estimates file of its sequence, matched to the geography file by LOGRECNO;
        indentation of each row from the release's table shells.
Counties on today's boundaries (CB2024): a county is written only when its territory is the same in the release.
From the Census Bureau's «Substantial Changes to Counties» (saved with the download), between 2011 and 2024:
  - name and code changes, same territory: Wade Hampton (02270) -> Kusilvak (02158), Shannon (46113) -> Oglala
    Lakota (46102), both 2015: the 2011 figures are written under the new code;
  - territory changes in 2013: Petersburg (02195), Hoonah-Angoon (02105), Prince of Wales-Hyder (02198), Alaska, and
    Bedford County (51019), Virginia (which absorbed Bedford city, 51515): no 2011 figures ('no data');
  - Valdez-Cordova (02261) split in 2019 and Connecticut's counties replaced by planning regions in 2022: the old codes
    are not in today's geometry, so Chugach, Copper River and the Connecticut planning regions get 'no data'.
States: unchanged.
"""
from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_acs as base  # noqa: E402

SOURCE_ID = "eeuu/acs5_2024_timeline"
RAW = schema.RAW_DIR / "eeuu" / "acs5_2024_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_acs5_2024_timeline.parquet"
YEARS = [2011, 2016, 2021]
KEYS = ["B03002", "B04006", "B05012_B05006", "C16001", "B05001"]
SEQ_YEARS = {2016: ("ACS_5yr_Seq_Table_Number_Lookup.txt", "ACS2016_Table_Shells.xlsx"),
             2011: ("Sequence_Number_and_Table_Number_Lookup.txt", "ACS2011_5-Year_TableShells.xls")}
LANGUAGE = {2011: "B16001"}   # table used for C16001 in that release
RENAMED = {2011: {"02270": "02158", "46113": "46102"}}
CHANGED = {2011: {"02195", "02105", "02198", "51019"}}
CHANGE_PAGES = ["county-changes.2010.html"]


def check_changes() -> None:
    """Every code named above appears in the saved Census Bureau list of county changes."""
    text = " ".join((RAW / p).read_text(encoding="utf-8", errors="replace") for p in CHANGE_PAGES)
    for y in YEARS:
        for code in set(RENAMED.get(y, {})) | set(RENAMED.get(y, {}).values()) | CHANGED.get(y, set()):
            if f"({code[:2]}-{code[2:]})" not in text:
                raise ValueError(f"county {code} not in the saved list of county changes")


def shells(year: int) -> dict[str, dict[int, tuple[str, int]]]:
    """table -> {line: (label, indent)} from the release's table shells (Excel; indentation = cell indent)."""
    path = RAW / str(year) / SEQ_YEARS[year][1]
    rows = []
    if path.suffix == ".xlsx":
        import openpyxl
        ws = openpyxl.load_workbook(path).active
        for r in ws.iter_rows():
            rows.append((r[0].value, r[1].value, r[3].value, int(r[3].alignment.indent or 0)))
    else:
        import xlrd
        book = xlrd.open_workbook(path, formatting_info=True)
        sh = book.sheet_by_index(0)
        for i in range(sh.nrows):
            v = sh.row_values(i)
            rows.append((v[0], v[1], v[3], book.xf_list[sh.cell_xf_index(i, 3)].alignment.indent_level))
    out: dict[str, dict[int, tuple[str, int]]] = {}
    for table, order, label, indent in rows:
        try:
            n = int(float(order))
        except (TypeError, ValueError):
            continue
        out.setdefault(str(table), {})[n] = (str(label).strip(), indent)
    return out


def seq_layout(year: int) -> dict[str, tuple[str, int, int]]:
    """table -> (sequence, first column (1-based, in the estimates file), number of cells)."""
    text = (RAW / str(year) / SEQ_YEARS[year][0]).read_text(encoding="latin-1")
    out = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) > 5 and re.fullmatch(r"\d+", row[4] or "") and "CELL" in row[5]:
            out[row[1]] = (row[2], int(row[4]), int(row[5].split()[0]))
    return out


class Release:
    """Reader of one older release, with the same interface as transform_acs.read_part."""

    def __init__(self, year: int):
        self.year = year
        self.cache: dict[str, pd.DataFrame] = {}
        if year in SEQ_YEARS:
            self.labels_all = shells(year)
            self.layout = seq_layout(year)
            # one folder per state; the geography file gives each (state, LOGRECNO) its GEOID, here only the state
            # and county summaries of the whole unit (component 00), plus the country-wide folder "us" for the
            # nation record (summary level 010 -> GEO_ID 0100000US, the published national figure). Old GEOIDs are "<sumlevel>00US<code>"; the newest
            # release writes "<sumlevel>0000US<code>".
            self.states = sorted(d.name for d in (RAW / str(year)).iterdir() if d.is_dir())
            self.geo = {}
            for st in self.states:
                g = pd.read_csv(RAW / str(year) / st / f"g{year}5{st}.csv", header=None, dtype=str,
                                encoding="latin-1")
                # first row: the state (state folders) or the United States (country-wide folder "us")
                geo_col = next(c for c in g.columns if re.fullmatch(r"04000US\d{2}|01000US", str(g.at[0, c])))
                # country-wide folder: only its nation record (its other summaries are not on the map's levels)
                g = g[g[2].isin(["010"] if st == "us" else ["040", "050"]) & (g[3] == "00")]
                self.geo[st] = dict(zip(g[4].astype(int), g[2] + "0000US" + g[geo_col].str.split("US").str[1]))

    def labels(self, table: str) -> dict[int, tuple[str, int]]:
        if self.year in SEQ_YEARS:
            return self.labels_all[table]
        saved = (base.raw_dir, base.PRODUCTS)
        try:
            base.raw_dir = lambda product, year: RAW / str(year)
            return base.load_labels(table, 5, self.year)
        finally:
            base.raw_dir = saved[0]

    def table(self, table: str, cols: list[str]) -> pd.DataFrame:
        if self.year not in SEQ_YEARS:
            return pd.read_csv(RAW / str(self.year) / f"acsdt5y{self.year}-{table.lower()}.dat", sep="|", dtype=str,
                               usecols=["GEO_ID"] + cols)
        if table not in self.cache:
            seq, start, cells = self.layout[table]
            parts = []
            for st in self.states:
                e = pd.read_csv(RAW / str(self.year) / st / f"e{self.year}5{st}{seq}000.txt", header=None, dtype=str,
                                encoding="latin-1")
                e = e[e[5].astype(int).isin(self.geo[st])]
                data = {"GEO_ID": e[5].astype(int).map(self.geo[st]).values}
                data.update({f"{table}_E{k + 1:03d}": e[start - 1 + k].values for k in range(cells)})
                parts.append(pd.DataFrame(data))
            self.cache[table] = pd.concat(parts, ignore_index=True)
        return self.cache[table][["GEO_ID"] + cols]

    def read_part(self, table: str, leaves_cfg, product: int, year: int):
        src = LANGUAGE.get(self.year, table) if table == "C16001" else table
        labels = self.labels(src)
        if table == "C16001":
            leaves = [n for n, (_, ind) in sorted(labels.items()) if ind == 1]   # each language with its total
        elif leaves_cfg == "auto":
            leaves = base.auto_leaves(labels)
        else:
            newest = base.load_labels(table)
            if any(labels[n][0].rstrip(":") != newest[n][0].rstrip(":") for n in leaves_cfg):
                raise ValueError(f"{self.year} {table}: rows differ from the newest release")
            leaves = leaves_cfg
        names = base.category_names(labels, leaves)
        if len(set(names.values())) != len(leaves):
            raise ValueError(f"{self.year} {src}: duplicate category names")
        tcol = f"{src}_E{base.TOTAL:03d}"
        lcols = [f"{src}_E{n:03d}" for n in leaves]
        raw = self.table(src, [tcol] + lcols).copy()
        code = raw["GEO_ID"].str.split("US").str[1]
        raw["GEO_ID"] = raw["GEO_ID"].str.split("US").str[0] + "US" + code.replace(RENAMED.get(self.year, {}))
        raw = raw[~(raw["GEO_ID"].str.startswith(base.LEVELS["county"]) & code.isin(CHANGED.get(self.year, set())))]
        return raw, lcols, {c: names[n] for c, n in zip(lcols, leaves)}, tcol


def transform() -> pd.DataFrame:
    check_changes()
    frames = []
    saved = (base.read_part, base.source_id)
    try:
        base.source_id = lambda product, year: SOURCE_ID
        for year in YEARS:
            rel = Release(year)
            base.read_part = rel.read_part
            for key in KEYS:
                df = base.transform_release(key, 5, year)
                real = df[df["category"] != schema.NO_DATA_CATEGORY]
                print(year, key, real.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
                      real["category"].nunique(), "categories")
                frames.append(df)
    finally:
        base.read_part, base.source_id = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
