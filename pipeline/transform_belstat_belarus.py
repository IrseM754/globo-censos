"""Belarus 2019 census (Belstat bulletins, PDF) -> common format, by oblast and Minsk city.

Files: see data/raw/belarus/belstat_census2019/SOURCE.md.
  df5842f32b1b8a711043f8f54856f5c8.pdf p. 7  -> culture/ethnicity          (nationality, «национальность»)
  471b4693ab545e3c40d206338ff4ec9e.pdf p. 44 -> language/mother_tongue     («родной язык»)
                                             -> language/language_at_home («язык, на котором обычно
                                                                            разговаривают дома»)

Text is extracted with xpdf `pdftotext -table` (xpdf-tools 4.x; Git for Windows ships it as
/mingw64/bin/pdftotext; poppler's pdftotext has no -table mode and is rejected). In that output the columns
are aligned but a figure's thousands are separated by spaces, exactly like the gap between two columns, so
each data line is split into digit groups and every segmentation into the expected number of figures
(first group 1-3 digits, then groups of exactly 3) is tried; the line is accepted only if exactly one
segmentation passes the table's own arithmetic:
  - nationality: Republic = sum of the 6 oblasts and Minsk city, on every line;
  - language: each region's total equals its total in the nationality table and Belarusian + Russian do not
    exceed it; afterwards every column of the Republic line equals the sum of the 7 regions.

Partitions (rule 3: categories as published, gaps never estimated):
  - nationality: the bulletin lists the 29 most numerous nationalities («из них:»); the rest of the published
    total (other nationalities and persons who did not state one) is the explicit residual
    "Not published (other nationalities or not stated)" = total - sum of the listed figures (a difference of
    official figures, Q16 = B; never paints).
  - mother tongue / language at home: Belstat publishes only Belarusian and Russian by oblast; the rest of the
    total is "Not published (other languages or not stated)".
`category` = the Russian label as printed (nationalities in the plural, «белорусы»; languages «белорусский»).

Geography: 6 oblasts + Minsk city -> data/boundaries/BYOBL2005 (ISO 3166-2 codes); the Republic line of the same
tables (published by Belstat, never a sum computed here; it is checked to equal the sum of the regions) -> the whole
country "BY" at level NUTS0 on data/boundaries/BYADM2019 (transform_boundaries_belarus_oblasts.py), drawn at the
Countries level. Year 2019 (census day 4 October 2019).

Writes data/processed/belarus_belstat_census2019.csv.
"""
from __future__ import annotations

import itertools
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "belarus/belstat_census2019"
RAW = schema.RAW_DIR / "belarus" / "belstat_census2019"
NATIONALITY_PDF = RAW / "df5842f32b1b8a711043f8f54856f5c8.pdf"
NATIONALITY_PAGE = 7
LANGUAGE_PDF = RAW / "471b4693ab545e3c40d206338ff4ec9e.pdf"
LANGUAGE_PAGE = 44
OUT = schema.PROCESSED_DIR / "belarus_belstat_census2019.csv"
BOUNDARY_VERSION = "BYOBL2005"
LEVEL = "oblast"
COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION = "BY", "NUTS0", "BYADM2019"   # the Republic line
YEAR = 2019
# Column order of both tables (after the Republic column) and the row labels of the language table.
REGIONS = [
    ("BY-BR", "Брестская"),
    ("BY-VI", "Витебская"),
    ("BY-HO", "Гомельская"),
    ("BY-HR", "Гродненская"),
    ("BY-HM", "г.Минск"),
    ("BY-MI", "Минская"),
    ("BY-MA", "Могилевская"),
]
N_NATIONALITIES = 29
RESIDUAL_NATIONALITY = "Not published (other nationalities or not stated)"
RESIDUAL_LANGUAGE = "Not published (other languages or not stated)"
BELARUSIAN, RUSSIAN = "белорусский", "русский"
DASHES = {"–", "-", "—"}
LABEL_RX = re.compile(r"^\s*([А-Яа-яЁё][А-Яа-яЁё.\- ]*?)\s{2,}(\S.*)$")


def pdftotext(pdf: Path, page: int) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    probe = subprocess.run([exe, "-h"], capture_output=True, text=True)
    if "-table" not in (probe.stdout + probe.stderr):
        raise RuntimeError(f"{exe} has no -table mode: install xpdf-tools 4.x (not poppler)")
    res = subprocess.run([exe, "-f", str(page), "-l", str(page), "-table", "-enc", "UTF-8", str(pdf), "-"],
                         capture_output=True, check=True)
    return res.stdout.decode("utf-8")


def segmentations(tokens: list[str], n: int):
    """Every way to read the tokens (digit groups or dashes) as n figures; a dash is a zero on its own."""
    if not tokens:
        if n == 0:
            yield []
        return
    if n == 0:
        return
    head = tokens[0]
    if head in DASHES:
        for rest in segmentations(tokens[1:], n - 1):
            yield [0] + rest
        return
    if not re.fullmatch(r"\d{1,3}", head):
        return
    groups = [head]
    for k in range(1, len(tokens) + 1):
        for rest in segmentations(tokens[k:], n - 1):
            yield [int("".join(groups))] + rest
        if k < len(tokens) and re.fullmatch(r"\d{3}", tokens[k]):
            groups.append(tokens[k])
        else:
            return


def unique(tokens: list[str], n: int, ok, what: str) -> list[int]:
    hits = [s for s in segmentations(tokens, n) if ok(s)]
    if len(hits) != 1:
        raise ValueError(f"{what}: {len(hits)} readings of {' '.join(tokens)!r}")
    return hits[0]


def data_lines(text: str, start: str, stop: str | None) -> list[tuple[str, list[str]]]:
    """(label, number tokens) of the lines between the `start` heading and the `stop` heading."""
    body = text.split(start, 1)[1]
    if stop:
        body = body.split(stop, 1)[0]
    out = []
    for line in body.splitlines():
        m = LABEL_RX.match(line)
        if not m:
            continue
        tokens = m.group(2).split()
        if tokens and all(re.fullmatch(r"\d+", t) or t in DASHES for t in tokens):
            out.append((" ".join(m.group(1).split()), tokens))
    return out


def parse_nationality(text: str) -> tuple[list[int], dict[str, list[int]]]:
    """(totals [Republic, 7 regions], {nationality: [Republic, 7 regions]}) from page 7."""
    lines = data_lines(text, "Все население", None)
    balanced = lambda s: s[0] == sum(s[1:])  # noqa: E731
    rows = {label: unique(tokens, 8, balanced, label) for label, tokens in lines}
    totals = rows.pop("Всего")
    if len(rows) != N_NATIONALITIES:
        raise ValueError(f"expected {N_NATIONALITIES} nationalities, got {len(rows)}: {list(rows)}")
    return totals, rows


def parse_language(text: str, region_totals: dict[str, int]) -> dict[str, list[int]]:
    """{region code or 'BY': [total, mother BE, mother RU, home BE, home RU]} from page 44 (all population)."""
    lines = data_lines(text, "Все население", "Городское население")
    names = {name: code for code, name in REGIONS}
    out = {}
    for label, tokens in lines:
        code = "BY" if label.startswith("Республика") else names.get(label)
        if code is None:
            raise ValueError(f"unexpected row {label!r}")
        total = region_totals[code]
        out[code] = unique(tokens, 5, lambda s, t=total: s[0] == t and s[1] + s[2] <= t and s[3] + s[4] <= t, label)
    if sorted(out) != sorted(list(names.values()) + ["BY"]):
        raise ValueError(f"language rows: {sorted(out)}")
    for j in range(5):
        if out["BY"][j] != sum(out[c][j] for c, _ in REGIONS):
            raise ValueError(f"language column {j}: Republic != sum of the regions")
    return out


def rows_for(code: str, variable: str, layer: str, items: list[tuple[str, int]], total: int, residual: str):
    listed = sum(v for _, v in items)
    if listed > total:
        raise ValueError(f"{code} {variable}: listed {listed} > total {total}")
    items = items + [(residual, total - listed)]
    level, version = (COUNTRY_LEVEL, COUNTRY_VERSION) if code == COUNTRY_ID else (LEVEL, BOUNDARY_VERSION)
    return [{"region_id": code, "level": level, "boundary_version": version, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v),
             "share": v / total, "source_id": SOURCE_ID} for cat, v in items]


def main() -> int:
    for p in (NATIONALITY_PDF, LANGUAGE_PDF):
        if not p.is_file():
            print(f"Missing {p}; run pipeline/download_belstat_belarus.py first")
            return 1
    totals, nationalities = parse_nationality(pdftotext(NATIONALITY_PDF, NATIONALITY_PAGE))
    region_totals = {"BY": totals[0], **{code: totals[i + 1] for i, (code, _) in enumerate(REGIONS)}}
    language = parse_language(pdftotext(LANGUAGE_PDF, LANGUAGE_PAGE), region_totals)

    rows = []
    for i, (code, _) in enumerate([(COUNTRY_ID, "Республика"), *REGIONS], start=-1):
        total = totals[i + 1]
        rows += rows_for(code, "ethnicity", "culture",
                         [(nat, vals[i + 1]) for nat, vals in nationalities.items()], total, RESIDUAL_NATIONALITY)
        t, m_be, m_ru, h_be, h_ru = language[code]
        rows += rows_for(code, "mother_tongue", "language", [(BELARUSIAN, m_be), (RUSSIAN, m_ru)], t, RESIDUAL_LANGUAGE)
        rows += rows_for(code, "language_at_home", "language", [(BELARUSIAN, h_be), (RUSSIAN, h_ru)], t,
                         RESIDUAL_LANGUAGE)
    df = pd.DataFrame(rows, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    resid = df[df["category"].str.startswith("Not published")]
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} units incl. the Republic); "
          f"Republic total {totals[0]}")
    print(resid.groupby("variable")["share"].agg(["min", "max"]).round(4).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
