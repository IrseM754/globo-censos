"""Slovenian census of 31 March 1991 as republished by SURS on SiStat
(download_surs_slovenia_census1991_timeline.py) -> common format: what Slovenia shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/eslovenia/surs_census1991_timeline/<table>.json, .meta.json, .meta.sl.json
        (and, for the municipal boundaries check, the 2002 census files of data/raw/eslovenia/surs_census2002)
Writes  <out-dir>/slovenija_surs_census1991_timeline.parquet (parquet: the LAU 'no data' rows of all Europe make a
        very large CSV) and the .labels_en.json sidecar

  05W1605S  ethnic affiliation, Slovenia, year 1991 (measure "Število")            -> culture/ethnicity, NUTS0 SI
  05W1607S  mother tongue, Slovenia, year 1991                                      -> language/mother_tongue, NUTS0
  05W1606S  religion, Slovenia, year 1991, type of settlement = total               -> religion/religion, NUTS0
  0556502S  ethnic affiliation by the 192 municipalities of the 2002 census, 1991   -> culture/ethnicity, LAU 2024

Leaves and subtotals. The ethnicity tables have the subtotals "Narodno opredeljeni" (declared) and "Narodno
neopredeljeni" (undeclared): they are not categories, but each must equal the sum of its items, and total =
declared + undeclared (+ "Niso želeli odgovoriti") + "Neznano" (all checked). A cell without a value is zero when
its status is "-" and not available when it is "..." (a category that did not exist in 1991, e.g. "Bošnjaki": not
written); "z" (confidential) cells are never filled: the published items are kept and the residual "Not published
(confidential)" = published total - published items is added (QUESTIONS.md Q16 = B), as in transform_surs_slovenia.py.
Every partition must add up exactly to its published total.

`category` = the Slovenian label as published (SiStat Slovenian metadata); English label = the label of the same code
in the English metadata (with the typo fixes of transform_surs_slovenia.EN_FIXES).

Municipalities: the table gives the 1991 census on the municipal division of the 2002 census, with the official
municipality codes. A municipality is written on its LAU 2024 polygon `SI_<code>` only when the 2002 census source
finds its territory unchanged since 2002 (transform_surs_slovenia.muni_map: same 2002 population as the SURS
recalculation to the municipalities of 2007 and no later split); the municipalities are matched to those of the 2002
census by name and their code must be the LAU 2024 code; the others
stay 'no data'; the municipalities must add up to the table's SLOVENIJA row (checked).
The two sources carry different 1991 populations: 1 913 355 in the three comparison tables (1991 restated by SURS
for comparison with the 2002 census) and 1 965 986 in the municipal table (the 1991 census as originally published).
Each level therefore shows the figures of its own table, with its own total; they are never mixed or reconciled.
Statistical regions are not published for 1991 and nothing is summed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_surs_slovenia as c2002  # noqa: E402

SOURCE_ID = "eslovenia/surs_census1991_timeline"
STEM = "slovenija_surs_census1991_timeline"
RAW = schema.RAW_DIR / "eslovenia" / "surs_census1991_timeline"
YEAR = 1991
# table: (layer, variable, category dimension, total code, {subtotal code: [item codes]}, fixed coordinates)
NATIONAL = {
    "05W1605S": ("culture", "ethnicity", "NARODNA PRIPADNOST", "01",
                 {"02": [f"{i:02d}" for i in range(3, 29)], "29": ["30", "31", "32", "33"]},
                 {"MERITVE": "1", "LETO": "1991"}),
    "05W1607S": ("language", "mother_tongue", "MATERIN JEZIK", "01", {}, {"MERITVE": "1", "LETO": "1991"}),
    "05W1606S": ("religion", "religion", "VEROIZPOVED", "01", {}, {"MERITVE": "1", "TIP NASELJA": "1", "LETO": "1991"}),
}
MUNI_TABLE = "0556502S"
MUNI = ("culture", "ethnicity", "NARODNA PRIPADNOST", "0",
        {"1": [str(i) for i in range(2, 15)], "15": ["16", "17", "18"]})
MUNI_DIM, MUNI_COUNTRY = "OBČINA", "0"
ZERO, NOT_AVAILABLE, CONFIDENTIAL = "-", "...", "z"


def have_raw() -> bool:
    return all((RAW / f"{t}.json").exists() for t in [*NATIONAL, MUNI_TABLE])


def load(table: str, suffix: str = "") -> dict:
    return json.loads((RAW / f"{table}{suffix}.json").read_text(encoding="utf-8"))


def labels_of(table: str, dim: str) -> tuple[dict[str, str], dict[str, str]]:
    """({code: Slovenian label}, {code: English label}) of a dimension."""
    out = []
    for suffix in (".meta.sl", ".meta"):
        (v,) = [v for v in load(table, suffix)["variables"] if v["code"] == dim]
        out.append({c: c2002.norm(t) for c, t in zip(v["values"], v["valueTexts"])})
    return out[0], {c: c2002.EN_FIXES.get(t, t) for c, t in out[1].items()}


def value(d: dict, coords: dict):
    """int, 0 for "-", NOT_AVAILABLE or CONFIDENTIAL for a cell without a value."""
    v, status = c2002.cell(d, coords)
    if v is None:
        if status == ZERO:
            return 0
        if status in (NOT_AVAILABLE, CONFIDENTIAL):
            return status
        raise ValueError(f"{coords}: empty cell with status {status!r}")
    if v != int(v) or v < 0:
        raise ValueError(f"{coords}: {v!r} is not a count")
    return int(v)


def partition(d: dict, dim: str, total_code: str, subtotals: dict, coords: dict, where: str
              ) -> tuple[int, dict[str, int]] | None:
    """(total, {leaf code: persons}) with the confidential residual under the code CONFIDENTIAL; None when the
    territory has no published total."""
    codes = list(d["dimension"][dim]["category"]["index"])
    vals = {c: value(d, {**coords, dim: c}) for c in codes}
    total = vals[total_code]
    if not isinstance(total, int):
        return None
    for sub, items in subtotals.items():                  # a published subtotal must equal its published items
        got = [vals[c] for c in items]
        if isinstance(vals[sub], int) and CONFIDENTIAL not in got:
            if sum(v for v in got if isinstance(v, int)) != vals[sub]:
                raise ValueError(f"{where}: subtotal {sub} = {vals[sub]}, items add up to {sum(v for v in got if isinstance(v, int))}")
    leaves = [c for c in codes if c != total_code and c not in subtotals]
    out = {c: vals[c] for c in leaves if isinstance(vals[c], int)}
    rest = total - sum(out.values())
    if rest < 0 or (rest and not any(vals[c] == CONFIDENTIAL for c in leaves)):
        raise ValueError(f"{where}: items add up to {sum(out.values())}, published total {total}")
    if rest:
        out[CONFIDENTIAL] = rest
    return total, out


def transform() -> tuple[pd.DataFrame, dict, dict]:
    """(data, English labels, report)."""
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, dict[str, str]] = {}
    national: dict[str, tuple[int, dict[str, int]]] = {}

    def add(rid, level, bv, layer, variable, total, values, sl, en, where):
        named = {}
        for code, v in values.items():
            name = schema.NOT_PUBLISHED_CONFIDENTIAL if code == CONFIDENTIAL else sl[code]
            if name in named:
                raise ValueError(f"{where}: label {name!r} twice")
            named[name] = v
            if v:
                english = name if code == CONFIDENTIAL else en[code]
                if labels.setdefault(variable, {}).setdefault(name, english) != english:
                    raise ValueError(f"{variable} {name!r}: two English labels")
        parts.add(rid, level, bv, YEAR, layer, variable, total, named, where=where)
        return named

    for table, (layer, variable, dim, total_code, subtotals, coords) in NATIONAL.items():
        sl, en = labels_of(table, dim)
        got = partition(load(table), dim, total_code, subtotals, coords, table)
        if got is None:
            raise ValueError(f"{table}: no national total for {YEAR}")
        national[variable] = (got[0], add("SI", "NUTS0", "NUTS2024", layer, variable, *got, sl, en, table))
    if len({t for t, _ in national.values()}) != 1:
        raise ValueError(f"national totals differ: { {v: t for v, (t, _) in national.items()} }")

    layer, variable, dim, total_code, subtotals = MUNI
    d = load(MUNI_TABLE)
    sl, en = labels_of(MUNI_TABLE, dim)
    names, _ = labels_of(MUNI_TABLE, MUNI_DIM)
    country = partition(d, dim, total_code, subtotals, {MUNI_DIM: MUNI_COUNTRY}, f"{MUNI_TABLE} SLOVENIJA")
    if country is None:
        raise ValueError(f"{MUNI_TABLE}: no SLOVENIJA row")
    mapping, unchanged, names2002 = c2002.muni_map()
    lau = set(tl.regions(c2002.LAU_VERSION)["region_id"])
    by_name = {c2002.name_key(n): c for c, n in names2002.items()}       # 2002 census municipality codes by name
    if len(by_name) != len(names2002) or len(names) - 1 != len(names2002):
        raise ValueError(f"{MUNI_TABLE}: {len(names) - 1} municipalities, {len(names2002)} in the 2002 census")
    report = {"written": 0, "changed": [], "no_total": [], "sum": 0,
              "population": {"national": national[variable][0], "municipal_table": country[0]}}
    for code, name in names.items():
        if code == MUNI_COUNTRY:
            continue
        code2002 = by_name.get(c2002.name_key(c2002.clean_name(name)))
        if code2002 is None:
            raise ValueError(f"{MUNI_TABLE}: municipality {code} {name!r} is not a municipality of the 2002 census")
        got = partition(d, dim, total_code, subtotals, {MUNI_DIM: code}, f"{MUNI_TABLE} {name}")
        if got is None:
            report["no_total"].append(name)
            continue
        report["sum"] += got[0]
        rid = f"SI_{mapping[code2002]}"
        if mapping[code2002] != code:
            raise ValueError(f"{MUNI_TABLE}: {name!r} has code {code}, LAU 2024 code {mapping[code2002]}")
        if code2002 not in unchanged or rid not in lau:
            report["changed"].append(name)
            continue
        add(rid, "LAU", c2002.LAU_VERSION, layer, variable, *got, sl, en, f"{MUNI_TABLE} {name}")
        report["written"] += 1
    if not report["no_total"] and report["sum"] != country[0]:
        raise ValueError(f"{MUNI_TABLE}: municipalities add up to {report['sum']}, Slovenia {country[0]}")
    return parts.frame(), labels, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels, report = transform()
    print(f"municipalities written: {report['written']}; boundary changed since 2002 (no data): "
          f"{len(report['changed'])} {report['changed']}; without a total: {report['no_total']}")
    tl.write(df, labels, STEM, out_dir=args.out_dir, parquet=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
