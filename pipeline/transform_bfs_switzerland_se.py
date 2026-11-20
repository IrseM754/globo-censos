"""Swiss Structural Survey (FSO): main languages and religious affiliation by major region and canton -> common format.

Files: see data/raw/switzerland/bfs_structural_survey/SOURCE.md.
  languages.d.xlsx   T 01.08.01.02 main languages          -> language/main_language
  religion.d.xlsx    T 01.08.02.02 religious affiliation   -> religion/religion
(.f.xlsx: French editions, same figures, checked cell by cell.)

The Structural Survey is a SAMPLE survey (permanent resident population aged 15+ in private households): values are
the FSO's weighted extrapolations (not integers), written as published. Only the sheet of the latest year is used.
Cells "X" (4 or fewer observations, not published for data protection) are never estimated:
  - religion (one answer per person; the 8 columns add up to the total, checked where nothing is suppressed):
    suppressed cells go to the residual "Not published (confidential)" = total - sum of the published columns
    (QUESTIONS.md Q16 = B);
  - main languages (up to three per person, the columns add up to more than the population): share = answers / sum
    of the published answers of the region (as for Poland, Hungary and Czechia); a suppressed language is simply
    absent from that region (its answers are unknown, and since the published answers already exceed the
    population no lower bound can be derived). Explained in the panel note.

`category` = label of the German edition as published (footnote marks "*" removed); the FSO publishes no English
edition of these tables, so build_categories.py marks them needs_review (QUESTIONS.md Q26).

Geography (names checked against data/boundaries/NUTS2024.regions.csv):
  Total -> NUTS0 CH; major regions (Grossregionen) -> NUTS2 CH01-CH07; cantons -> NUTS3. Zürich and Ticino are both
  a major region and a canton (one row, written at NUTS2 and NUTS3). Cantons are checked to add up to their major
  region and to Switzerland for the totals and every column without suppressed cells (relative tolerance 1e-6:
  the published extrapolations are floats). Other NUTS 0/2/3 regions get 'no data' (validator coverage).

Writes data/processed/switzerland_bfs_structural_survey.csv.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "switzerland/bfs_structural_survey"
RAW = schema.RAW_DIR / "switzerland" / "bfs_structural_survey"
OUT = schema.PROCESSED_DIR / "switzerland_bfs_structural_survey.csv"
# variable -> (layer, file stem, one answer per person)
TABLES = {"main_language": ("language", "languages", False), "religion": ("religion", "religion", True)}
SUPPRESSED = "X"
LEVELS = ("NUTS0", "NUTS2", "NUTS3")
# German-edition region names -> NUTS 2024 catalogue names (only where they differ)
ALIASES = {"Total": "Schweiz/Suisse/Svizzera", "Genferseeregion": "Région lémanique",
           "Appenzell A. Rh.": "Appenzell Ausserrhoden", "Appenzell I. Rh.": "Appenzell Innerrhoden"}
REL_TOL = 1e-6


def latest_sheet(path: Path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    years = [s for s in wb.sheetnames if re.fullmatch(r"\d{4}", s)]
    if not years:
        raise ValueError(f"{path.name}: no year sheets")
    year = max(years)
    return int(year), [list(r) for r in wb[year].iter_rows(values_only=True)]


def read_table(stem: str, lang: str = "d") -> tuple[int, list[str], list[tuple[str, float, dict]]]:
    """Return (year, categories, [(region label, total, {category: value or None if suppressed})])."""
    year, rows = latest_sheet(RAW / f"{stem}.{lang}.xlsx")
    head = next(i for i, r in enumerate(rows) if r[1] in ("Total", "Total Bevölkerung", "Population totale"))
    cats = []
    for j in range(2, len(rows[head]), 2):
        label = rows[head][j]
        if label is None:
            break
        cats.append(re.sub(r"\s*\*+$", "", " ".join(str(label).split())))
    first = next(i for i in range(head + 1, len(rows)) if rows[i][0] == "Total")
    data = []
    for r in rows[first:]:
        if r[0] is None:
            break
        vals = {}
        for k, c in enumerate(cats):
            v = r[2 + 2 * k]
            if v == SUPPRESSED:
                vals[c] = None
            elif isinstance(v, (int, float)):
                vals[c] = float(v)
            else:
                raise ValueError(f"{stem}: unexpected cell {v!r} in {r[0]!r}")
        if not isinstance(r[1], (int, float)) or r[1] <= 0:
            raise ValueError(f"{stem}: bad total in {r[0]!r}")
        data.append((str(r[0]).strip(), float(r[1]), vals))
    return year, cats, data


def close(a: float, b: float) -> bool:
    return abs(a - b) <= REL_TOL * max(abs(a), abs(b), 1.0)


def region_ids(labels: list[str]) -> dict[str, list[tuple[str, str]]]:
    """Map each row label to [(region_id, level)] through the NUTS 2024 catalogue names."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cat = cat[cat["region_id"].str.startswith("CH") & cat["level"].isin(LEVELS)]
    by_name: dict[str, list[tuple[str, str]]] = {}
    for rid, lvl, name in zip(cat["region_id"], cat["level"], cat["name"]):
        by_name.setdefault(name, []).append((rid, lvl))
    out = {}
    for label in labels:
        ids = by_name.get(ALIASES.get(label, label))
        if not ids:
            raise ValueError(f"region {label!r} not in the NUTS 2024 catalogue")
        out[label] = ids
    if sorted(r for ids in out.values() for r in ids) != sorted(zip(cat["region_id"], cat["level"])):
        raise ValueError("not every Swiss NUTS 0/2/3 region is in the table")
    return out


def check_sums(variable: str, data: list, ids: dict, cats: list[str]) -> None:
    """Cantons add up to their major region and to Switzerland (totals and columns without suppressed cells)."""
    rows = {lbl: (tot, vals) for lbl, tot, vals in data}
    n3 = {rid: lbl for lbl in rows for rid, lvl in ids[lbl] if lvl == "NUTS3"}
    groups = {rid: [l for r3, l in n3.items() if r3.startswith(rid)] for lbl in rows for rid, lvl in ids[lbl]
              if lvl in ("NUTS0", "NUTS2")}
    for parent, members in groups.items():
        plabel = next(l for l in rows if (parent, "NUTS0") in ids[l] or (parent, "NUTS2") in ids[l])
        if not close(sum(rows[m][0] for m in members), rows[plabel][0]):
            raise ValueError(f"{variable}: cantons do not add up to {parent} (total)")
        for c in cats:
            vals = [rows[m][1][c] for m in members]
            if None not in vals and rows[plabel][1][c] is not None and not close(sum(vals), rows[plabel][1][c]):
                raise ValueError(f"{variable}: cantons do not add up to {parent} ({c})")


def transform() -> pd.DataFrame:
    rows, years = [], set()
    for variable, (layer, stem, single) in TABLES.items():
        year, cats, data = read_table(stem, "d")
        year_f, cats_f, data_f = read_table(stem, "f")
        if year_f != year or len(cats_f) != len(cats) or len(data_f) != len(data) or any(
                not close(a[1], b[1]) or any((x is None) != (y is None) or (x is not None and not close(x, y))
                                             for x, y in zip(a[2].values(), b[2].values()))
                for a, b in zip(data, data_f)):
            raise ValueError(f"{variable}: German and French editions differ")
        years.add(year)
        ids = region_ids([lbl for lbl, _, _ in data])
        check_sums(variable, data, ids, cats)
        for label, total, vals in data:
            pub = {c: v for c, v in vals.items() if v is not None}
            if single:
                diff = total - sum(pub.values())
                if None in vals.values():
                    # A suppressed cell can hide zero persons (Jura, Appenzell A. Rh.): no residual then.
                    if diff < -REL_TOL * total:
                        raise ValueError(f"{variable} {label}: published columns exceed the total ({diff})")
                    if not close(sum(pub.values()), total):
                        pub[schema.NOT_PUBLISHED_CONFIDENTIAL] = diff
                elif not close(sum(pub.values()), total):
                    raise ValueError(f"{variable} {label}: partition {sum(pub.values())} != total {total}")
                base = total
            else:
                base = sum(pub.values())
                if base < total * (1 - REL_TOL):
                    raise ValueError(f"{variable} {label}: answers {base} below the population {total}")
            for rid, lvl in ids[label]:
                rows += [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=year, layer=layer,
                              variable=variable, category=c, value=v, share=v / base, source_id=SOURCE_ID)
                         for c, v in pub.items() if v > 0]
    if len(years) != 1:
        raise ValueError(f"tables of different years: {years}")
    year = years.pop()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=year, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, _, _) in TABLES.items()
            for rid, lvl in zip(cat["region_id"], cat["level"])
            if lvl in LEVELS and (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(d["year"].unique()))
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("categories:", d.groupby("variable")["category"].nunique().to_dict())
    conf = d[d["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print("confidential residuals:", len(conf), "max share", round(float(conf["share"].max() or 0), 4))
    return 0


if __name__ == "__main__":
    sys.exit(main())
