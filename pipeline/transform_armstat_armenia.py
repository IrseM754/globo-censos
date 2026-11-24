"""Armenia 2022 census (Armstat) -> common format, by marz (10 marzes and Yerevan city).

Files: see data/raw/armenia/armstat_census2022/SOURCE.md (section 5 of each marz publication, Armenian labels; the
national section 5 in Armenian and English only gives the English labels).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity   table 5.1 (permanent population by ethnicity), column "Total", rows of the whole marz
                        (the urban/rural and sex breakdowns below are not used)
  - religion/religion   table 5.5 (permanent population by ethnicity and religious belief), row of the whole marz:
                        every religious group as published (the column "has a religious belief" is their subtotal
                        and is only used as a check), "no religious belief" and "refused to answer".
"Refused to answer" and "Other" are published categories and are kept. The list of groups differs by marz (Armstat
publishes per marz only the groups present there); every row adds up exactly to the published total (checked).
Not used: table 5.2 (mother tongue only as "language of own ethnicity / other language", not a language),
5.3 (fluency in other languages, multiple answers), 5.4 (education).

`category` = the Armenian label as published (whitespace collapsed; line-break hyphens such as "Ավետարանա-կան"
removed). English labels go to the labels_en.json sidecar for build_categories.py: Armstat's own English label of
the same row/column of the national table 5.1/5.5 (both editions have the same layout; checked), lightly
normalised in EN_FIXES; the two groups that appear only in marz tables get the plain translation of EXTRA_EN.

Geography: archive marz_<nid>.7z -> COD-AB P-code (download_armstat_armenia.MARZ_PAGES ->
transform_boundaries_armenia_marzes.UNITS); the 11 units must add up to the national total of the same table.
Year 2022.

Writes data/processed/armenia_armstat_census2022.csv and armenia_armstat_census2022.labels_en.json.
Requires 7-Zip (see download_armstat_armenia.seven_zip) to open the archives.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_armstat_armenia import MARZ_PAGES, OUT_DIR as RAW, seven_zip  # noqa: E402
from transform_boundaries_armenia_marzes import BOUNDARY_VERSION, LEVEL, UNITS  # noqa: E402

OUT = schema.PROCESSED_DIR / "armenia_armstat_census2022.csv"
LABELS = OUT.with_name("armenia_armstat_census2022.labels_en.json")
SOURCE_ID = "armenia/armstat_census2022"
YEAR = 2022
# Armstat English label -> display label (spelling/capitalisation only).
EN_FIXES = {
    "Armenian apostolic": "Armenian Apostolic",
    "Jehovah's witness": "Jehovah's Witness",
    "Molokai": "Molokan",
}
# Religious groups published only in some marz tables (folded into "Other" in the national table, so without an
# Armstat English label).
EXTRA_EN = {
    "Բողոքական": "Protestant",
    "Տրանսցենդետալ մեդիտացիա": "Transcendental Meditation",
}
NO_BELIEF = "Չունեն կրոնական դավանանք"
REFUSED = "Հրաժարվել են պատասխանել"


def norm(s) -> str:
    """Collapse whitespace and drop line-break hyphens inside Armenian words."""
    s = re.sub(r"\s+", " ", str(s)).strip()
    return re.sub(r"(?<=[Ա-֏])-(?=[Ա-֏])", "", s)


def compact(s) -> str:
    return re.sub(r"\s+", "", str(s))


def num(v) -> float | None:
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and re.fullmatch(r"\s*\d+\s*", v):
        return float(v)
    return None


def table_rows(folder: Path, table: str) -> list[tuple]:
    files = [p for p in folder.rglob("*.xlsx") if not p.name.startswith("~$")
             and re.search(r"table ?" + re.escape(table) + r"(?!\d)", p.name)]
    if len(files) != 1:
        raise ValueError(f"{folder.name}: expected one table {table}, found {[p.name for p in files]}")
    return list(openpyxl.load_workbook(files[0], data_only=True).worksheets[0].iter_rows(values_only=True))


def ethnicity(rows: list[tuple]) -> tuple[str, float, list[tuple[str, float]]]:
    """(unit label, total, [(category, value)]) of the whole-unit block of table 5.1."""
    data = [(norm(r[0]), num(r[1])) for r in rows if r and r[0] is not None and num(r[1]) is not None]
    if not data:
        raise ValueError("table 5.1: no data rows")
    unit, total = data[0]
    items = []
    for label, v in data[1:]:
        if compact(label) in ("Քաղաք", "Գյուղ", "Տղամարդ", "Կին"):
            break
        items.append((label, v))
    if sum(v for _, v in items) != total:
        raise ValueError(f"table 5.1, {unit}: categories add up to {sum(v for _, v in items)}, total {total}")
    return unit, total, items


def religion(rows: list[tuple]) -> tuple[str, float, list[tuple[str, float]]]:
    """(unit label, total, [(category, value)]) of the first data row of table 5.5."""
    top = next(r for r in rows if r and r[0] is not None and norm(r[0]).startswith("Ազգ"))
    head = next(r for r in rows if len(r) > 1 and r[1] is not None and norm(r[1]).startswith("Բնակչ"))
    first = next(r for r in rows if r and r[0] is not None and num(r[1]) is not None)
    top_n = [norm(x) if x is not None else "" for x in top]
    c_none = top_n.index(NO_BELIEF)
    c_ref = top_n.index(REFUSED)
    if c_ref != c_none + 1 or norm(head[2]) != "Ունեն կրոնական դավանանք":
        raise ValueError(f"table 5.5: unexpected header {top_n} / {head}")
    groups = [(norm(head[c]), c) for c in range(3, c_none) if head[c] is not None]
    if [c for _, c in groups] != list(range(3, c_none)):
        raise ValueError(f"table 5.5: gaps in the religious groups {groups}")
    unit, total, believers = norm(first[0]), num(first[1]), num(first[2])
    items = [(label, num(first[c]) or 0.0) for label, c in groups]
    if sum(v for _, v in items) != believers:
        raise ValueError(f"table 5.5, {unit}: groups add up to {sum(v for _, v in items)}, subtotal {believers}")
    items += [(NO_BELIEF, num(first[c_none]) or 0.0), (REFUSED, num(first[c_ref]) or 0.0)]
    if sum(v for _, v in items) != total:
        raise ValueError(f"table 5.5, {unit}: categories add up to {sum(v for _, v in items)}, total {total}")
    return unit, total, items


def english_labels(hy: Path, en: Path) -> dict[str, dict[str, str]]:
    """{variable: {Armenian label: English label}} from the national tables of both editions."""
    out: dict[str, dict[str, str]] = {"ethnicity": {}, "religion": {}}
    a, b = table_rows(hy, "5.1"), table_rows(en, "5.1")
    if len(a) != len(b):
        raise ValueError("national table 5.1: the editions differ in length")
    for ra, rb in zip(a, b):
        if ra and ra[0] is not None and num(ra[1]) is not None:
            if num(ra[1]) != num(rb[1]):
                raise ValueError(f"national table 5.1: editions differ at {ra[0]!r}/{rb[0]!r}")
            out["ethnicity"].setdefault(norm(ra[0]), norm(rb[0]))
    a, b = table_rows(hy, "5.5"), table_rows(en, "5.5")
    for pick in (lambda r: r and r[0] is not None and norm(r[0]).startswith(("Ազգ", "Ethnicity")),
                 lambda r: len(r) > 1 and r[1] is not None and norm(r[1]).startswith(("Բնակչ", "Population"))):
        ra, rb = next(r for r in a if pick(r)), next(r for r in b if pick(r))
        for x, y in zip(ra, rb):
            if x is not None and y is not None:
                out["religion"][norm(x)] = norm(y)
    return out


def row(rid: str, layer: str, variable: str, category: str, value, share) -> dict:
    return {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def main() -> int:
    archives = [RAW / f"marz_{nid}.7z" for nid in MARZ_PAGES] + [RAW / "national_hy.7z", RAW / "national_en.7z"]
    if not all(p.is_file() for p in archives):
        print(f"Missing archives in {RAW}; run pipeline/download_armstat_armenia.py first")
        return 1
    pcode = {name: code for code, name in UNITS.items()}
    z = seven_zip()
    out: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        for p in archives:
            subprocess.run([z, "x", "-y", f"-o{Path(tmp) / p.stem}", str(p)], check=True, capture_output=True)
        en = english_labels(Path(tmp) / "national_hy", Path(tmp) / "national_en")
        nat = {"ethnicity": ethnicity(table_rows(Path(tmp) / "national_hy", "5.1"))[1],
               "religion": religion(table_rows(Path(tmp) / "national_hy", "5.5"))[1]}
        sidecar: dict[str, dict[str, str]] = {"ethnicity": {}, "religion": {}}
        sums = {"ethnicity": 0.0, "religion": 0.0}
        for nid, unit in MARZ_PAGES.items():
            folder = Path(tmp) / f"marz_{nid}"
            for (layer, variable), (label, total, items) in (
                    (("culture", "ethnicity"), ethnicity(table_rows(folder, "5.1"))),
                    (("religion", "religion"), religion(table_rows(folder, "5.5")))):
                for cat, _ in items:
                    eng = en[variable].get(cat) or EXTRA_EN.get(cat)
                    if eng is None:
                        raise ValueError(f"{unit}, {variable}: no English label for {cat!r}")
                    sidecar[variable][cat] = EN_FIXES.get(eng, eng)
                sums[variable] += total
                out += [row(pcode[unit], layer, variable, cat, v, v / total) for cat, v in items if v > 0]
            print(f"{unit} ({label}): {total:.0f}")
        for variable, s in sums.items():
            if s != nat[variable]:
                raise ValueError(f"{variable}: the 11 units add up to {s}, Armenia {nat[variable]}")
            print(f"{variable}: Armenia {s:.0f}, {len(sidecar[variable])} categories")

    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
