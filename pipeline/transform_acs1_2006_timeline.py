"""2006 ACS 1-year estimates (download_acs1_2006_timeline.py) -> common format, for the timeline (Q84, Q125).

Reads   data/raw/eeuu/acs1_2006_timeline/
Writes  data/processed/eeuu_acs1_2006_timeline.parquet

The timeline year 2006 has no ACS 5-year release (transform_acs_timeline.py starts with 2007-2011), so the 1-year
release of 2006 is used. Same variables, leaves and shares as transform_acs.py (its transform_release is reused):
  B03002 race and Hispanic origin, B04006 ancestry, B05002 + B05006 place of birth (whole population), C16001
  language spoken at home (the 2006 table: one row per language group, all of them kept), B05001 citizenship status.
Place of birth: the newest release takes the "Native" row from B05012 (Nativity in the United States); the 2006
release has no B05012, and the same published row is the "Native" row of B05002 (Place of birth by citizenship
status, universe: total population; its "Foreign born" row = B05006's total). Nothing is derived or subtracted.
Levels: the nation (the published United States record, summary level 010, region_id `US`; never a sum of states)
and the states (50 states, DC and Puerto Rico; unchanged since). 1-year estimates cover only areas of 65,000 people
or more, i.e. a minority of the counties: no county rows are written (the county level keeps its own sources).
A state is written only when every row of the table is published for it: the Census Bureau filters detailed
1-year tables out of the smaller states (B04006 in 8 states, B05006 in 15), which are then 'no data'.
Puerto Rico: B05001 and B05002 are not tabulated for it in this release (it has its own B05001PR/B05002PR): 'no data'.
Categories are the labels of the release's own table shells (they can differ from the newest release).
Sequence-Based Summary File: the table's cells are the columns given by the lookup (start position, number of cells)
in the estimates file of its sequence, matched to the fixed-width geography file by LOGRECNO.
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

SOURCE_ID = "eeuu/acs1_2006_timeline"
RAW = schema.RAW_DIR / "eeuu" / "acs1_2006_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_acs1_2006_timeline.parquet"
YEAR = 2006
LOOKUP = "merge_5_6_final.txt"
KEYS = ["B03002", "B04006", "B05012_B05006", "C16001", "B05001"]
SUBSTITUTE = {"B05012": "B05002"}   # same published "Native" row; the release has no B05012
LEVELS = ("state", "nation")        # 1-year estimates: only the larger counties are published


def shells(table: str) -> dict[int, tuple[str, int]]:
    """line -> (label, indent) from the release's table shell of one table (indentation = cell indent)."""
    (path,) = list(RAW.glob(f"{table}.xls*"))
    rows = []
    if path.suffix == ".xlsx":
        import openpyxl
        for r in openpyxl.load_workbook(path).active.iter_rows():
            rows.append((r[0].value, r[1].value, r[2].value, int(r[2].alignment.indent or 0)))
    else:
        import xlrd
        book = xlrd.open_workbook(path, formatting_info=True)
        sh = book.sheet_by_index(0)
        for i in range(sh.nrows):
            v = sh.row_values(i)
            rows.append((v[0], v[1], v[2], book.xf_list[sh.cell_xf_index(i, 2)].alignment.indent_level))
    out = {}
    for tid, line, label, indent in rows:   # the workbook also holds the collapsed "C" version of the table
        if str(tid).strip() == table and isinstance(line, (int, float)):
            out[int(line)] = (str(label).strip(), indent)
    return out


def layout() -> dict[str, tuple[str, int, int]]:
    """table -> (sequence, first column (1-based, in the estimates file), number of cells)."""
    text = (RAW / LOOKUP).read_text(encoding="latin-1")
    out = {}
    for row in csv.reader(io.StringIO(text), delimiter="\t"):
        if len(row) > 5 and re.fullmatch(r"\d+", row[4] or "") and "CELL" in row[5]:
            # first one: later sequences repeat a table for Puerto Rico
            out.setdefault(row[1], (row[2].zfill(4), int(row[4]), int(row[5].split()[0])))
    return out


class Release:
    """Reader of the release, with the same interface as transform_acs.read_part."""

    def __init__(self):
        self.layout = layout()
        self.cache: dict[str, pd.DataFrame] = {}
        self.states = sorted(d.name for d in RAW.iterdir() if d.is_dir())
        # geography file (fixed width): record type, state, summary level (9-11), component (12-13), LOGRECNO
        # (14-20) and, further on, the GEOID "<level>US<code>". Only the state record of each state folder and the
        # United States record of the country-wide folder "us" (whole unit, component 00) are used; GEO_ID written
        # as in the newest release ("<level>0000US<code>").
        self.geo = {}
        for st in self.states:
            recs = {}
            for line in (RAW / st / f"g{YEAR}1{st}.txt").read_text(encoding="latin-1").splitlines():
                level, component = line[8:11], line[11:13]
                if level == ("010" if st == "us" else "040") and component == "00":
                    (code,) = re.findall(rf"\b{level}00US(\d*)", line)
                    recs[int(line[13:20])] = f"{level}0000US{code}"
            if len(recs) != 1:
                raise ValueError(f"{st}: {len(recs)} records of the whole unit")
            self.geo[st] = recs

    def table(self, table: str, cols: list[str]) -> pd.DataFrame:
        if table not in self.cache:
            seq, start, cells = self.layout[table]
            parts = []
            for st in self.states:
                path = RAW / st / f"e{YEAR}1{st}{seq}000.txt"
                if not path.stat().st_size:   # sequence without any table for this area (Puerto Rico): empty file
                    continue
                e = pd.read_csv(path, header=None, dtype=str, encoding="latin-1")
                e = e[e[5].astype(int).isin(self.geo[st])]
                data = {"GEO_ID": e[5].astype(int).map(self.geo[st]).values}
                data.update({f"{table}_E{k + 1:03d}": e[start - 1 + k].values for k in range(cells)})
                parts.append(pd.DataFrame(data))
            self.cache[table] = pd.concat(parts, ignore_index=True)
        return self.cache[table][["GEO_ID"] + cols]

    def read_part(self, table: str, leaves_cfg, product: int, year: int):
        src = SUBSTITUTE.get(table, table)
        labels = shells(src)
        if len(labels) != self.layout[src][2]:
            raise ValueError(f"{src}: {len(labels)} rows in the table shell, {self.layout[src][2]} cells in the lookup")
        if table == "C16001":
            leaves = [n for n in sorted(labels) if n != base.TOTAL]   # one row per language group
            if any(labels[n][1] != 1 for n in leaves):
                raise ValueError("C16001: rows below the first level")
        elif leaves_cfg == "auto":
            leaves = base.auto_leaves(labels)
        else:
            newest = base.load_labels(table)
            if any(labels[n][0].rstrip(":") != newest[n][0].rstrip(":") for n in leaves_cfg):
                raise ValueError(f"{src}: rows differ from the newest release")
            leaves = leaves_cfg
        names = base.category_names(labels, leaves)
        if len(set(names.values())) != len(leaves):
            raise ValueError(f"{src}: duplicate category names")
        tcol = f"{src}_E{base.TOTAL:03d}"
        lcols = [f"{src}_E{n:03d}" for n in leaves]
        return self.table(src, [tcol] + lcols).copy(), lcols, {c: names[n] for c, n in zip(lcols, leaves)}, tcol


def transform() -> pd.DataFrame:
    frames = []
    saved = (base.read_part, base.source_id)
    try:
        base.source_id = lambda product, year: SOURCE_ID
        base.read_part = Release().read_part
        for key in KEYS:
            # strict: a state counts only when every row is published (B05006 is filtered out in 15 states
            # whose "Native" row exists: 'no data', never a partial breakdown)
            df = base.transform_release(key, 1, YEAR, strict=True)
            df = df[df["level"].isin(LEVELS)]
            real = df[df["category"] != schema.NO_DATA_CATEGORY]
            print(key, real.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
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
