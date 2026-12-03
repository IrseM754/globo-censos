"""Montenegrin 2003 census (MONSTAT books 1 and 3; download_monstat_montenegro_census2003_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/crna_gora/monstat_census2003_timeline/{Popis01a,knjiga3SVE}.txt (pdftotext -layout of the PDFs)
Writes  <out-dir>/crna_gora_monstat_census2003_timeline.csv and crna_gora_monstat_census2003_timeline.labels_en.json
        (default out-dir: data/processed)

  Book 1, review for the Republic, parts 1-2  -> culture/ethnicity     (19 categories)
  Book 3, table 1                             -> religion/religion     (10 categories)
  Book 3, table 2                             -> language/mother_tongue (13 categories)

As for the 2011 and 2023 censuses, only the row "Republika Crna Gora" / "Република Црна Гора" is used and written for
NUTS0, NUTS2 and NUTS3 (ME, ME00, ME000: one region at every level); the other regions of those levels of the NUTS 2024
catalogue get 'no data' (as in transform_monstat_montenegro_census2011_timeline.py). The municipalities (21, as of
1 January 2003) are not used: there is no municipal geometry for Montenegro, and four municipalities were created since
(Petnjica 2013, Gusinje 2014, Tuzi 2018, Zeta 2022).

The column headers are wrapped over several lines in the PDF text, so the category names are listed here in the
column order of the tables (as printed, words broken across lines joined) and every word of them is checked to be in the
header block. Figures come only from the text: the categories must add up exactly to the published total, the three
tables must give the same total, and each ethnicity count must round to the percentage of the % version of the table.
`category` = the Montenegrin name as published (book 1: Latin script; book 3: Cyrillic script, the only edition).
English label: the label of the 2011 or 2023 census sidecar for the same name (book 3 names compared after
transliteration to Latin script), otherwise the English header of book 1, otherwise the plain translation in
EN_FALLBACK (book 3 has no English edition).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_monstat_montenegro_census2003_timeline.py [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

NAME = "crna_gora_monstat_census2003_timeline"
SOURCE_ID = "crna_gora/monstat_census2003_timeline"
RAW = schema.RAW_DIR / "crna_gora" / "monstat_census2003_timeline"
BOOK1, BOOK3 = RAW / "Popis01a.txt", RAW / "knjiga3SVE.txt"
YEAR = 2003
REGIONS = {"ME": "NUTS0", "ME00": "NUTS2", "ME000": "NUTS3"}
SIDECARS = ("crna_gora_monstat_census2011_timeline", "crna_gora_monstat_census2023")

# Book 1 (Latin / English), parts 1 and 2 of the review: (Montenegrin as published, English header as published)
ETHNICITY = [
    ("Crnogorci", "Montenegrins"), ("Srbi", "Serbs"), ("Jugosloveni", "Yugoslavs"), ("Albanci", "Albanians"),
    ("Bošnjaci", "Bosniaks"), ("Egipćani", "Egyptians"), ("Italijani", "Italians"), ("Makedonci", "Macedonians"),
    ("Madjari", "Hungarians"),
    ("Muslimani", "Moslems"), ("Nemci", "Germans"), ("Romi", "Romanies"), ("Rusi", "Russians"),
    ("Slovenci", "Slovenes"), ("Hrvati", "Croats"), ("Ostali", "The others"),
    ("Neizjašnjeni / neopredeljeni", "Undeclared / undefined"), ("Regionalna pripadnost", "Regional affiliation"),
    ("Nepoznato", "Unknown"),
]
PART1 = 9   # columns of part 1
# English header cut short in the PDF itself ("Undeclar"): the header check uses the printed form
PRINTED = {"Undeclared / undefined": "Undeclar / undefined"}
# Book 3 (Cyrillic only)
RELIGION = ["Исламска", "Јудаистичка", "Католичка", "Православна", "Протестантска", "Прооријенталних култова",
            "Друге вјероисповјести", "Неизјашњен", "Није вјерник", "Непознато"]
MOTHER_TONGUE = ["Српски", "Црногорски", "Албански", "Босански", "Бошњачки", "Мађарски", "Македонски", "Њемачки",
                 "Ромски", "Словеначки", "Хрватски", "Остали језици", "Није се изјаснио и непознато"]
# English for the book 3 names with no equal name in the 2011/2023 sidecars (plain translations; book 3 has no
# English edition)
EN_FALLBACK = {
    "Јудаистичка": "Judaism", "Протестантска": "Protestant", "Прооријенталних култова": "Pro-oriental cults",
    "Друге вјероисповјести": "Other religions", "Неизјашњен": "Undeclared", "Није вјерник": "Not a believer",
    "Непознато": "Unknown", "Није се изјаснио и непознато": "Undeclared and unknown",
}
CYR = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџш",
               ["a", "b", "v", "g", "d", "đ", "e", "ž", "z", "i", "j", "k", "l", "lj", "m", "n", "nj", "o", "p", "r",
                "s", "t", "ć", "u", "f", "h", "c", "č", "dž", "š"]))
# Cyrillic letters that the PDF uses inside Latin words of book 1 ("Мacedonians")
HOMOGLYPHS = str.maketrans("асеорхм", "aceopxm")
NUM = re.compile(r"^\s*(Republika Crna Gora|Република Црна Гора)\s+((?:[\d.]+\s+)*[\d.]+)\s*$")


def have_raw() -> bool:
    return BOOK1.exists() and BOOK3.exists()


def latin(s: str) -> str:
    """Serbian/Montenegrin Cyrillic -> Latin ('Њемачки' -> 'Njemački'); Latin 'o' typed in a Cyrillic word kept."""
    out = []
    for ch in s:
        low = ch.lower()
        t = CYR.get(low, ch)
        out.append(t.capitalize() if ch != low and low in CYR else t)
    return "".join(out)


def country_rows(path: Path) -> list[list[str]]:
    """Every line 'Republika Crna Gora <numbers>' of the text, in order, as lists of number strings."""
    return [m.group(2).split() for line in path.read_text(encoding="utf-8").splitlines() if (m := NUM.match(line))]


def check_header(text: str, title: str, names: list[str], span: int = 1500) -> None:
    """Every word of the category names can be put together from pieces of the header block that follows the title
    (the PDF text wraps the headers: 'Ислам-' / 'ска', 'Ал-' / 'бан-' / 'ски')."""
    start = text.find(title)
    if start < 0:
        raise ValueError(f"title {title!r} not found")
    pieces = {p for p in re.split(r"[\s\-/]+", text[start:start + span].lower().translate(HOMOGLYPHS)) if p}

    def fits(word: str) -> bool:
        ok = [True] + [False] * len(word)
        for i in range(len(word)):
            if ok[i]:
                for j in range(i + 1, len(word) + 1):
                    ok[j] = ok[j] or word[i:j] in pieces
        return ok[-1]

    for name in names:
        for word in re.split(r"[\s/]+", name.lower().translate(HOMOGLYPHS)):
            if word and not fits(word):
                raise ValueError(f"{title}: header word {word!r} of {name!r} not found")


def ints(cells: list[str]) -> list[int]:
    if not all(c.isdigit() for c in cells):
        raise ValueError(f"unexpected cells {cells}")
    return [int(c) for c in cells]


def ethnicity() -> tuple[int, list[int]]:
    rows = country_rows(BOOK1)
    if len(rows) != 4 or [len(r) for r in rows] != [PART1 + 1, len(ETHNICITY) - PART1] * 2:
        raise ValueError(f"book 1: country rows {rows}")
    counts = ints(rows[0]) + ints(rows[1])
    pct = [float(c) for c in rows[2] + rows[3]]
    total, values = counts[0], counts[1:]
    if pct[0] != 100.0:
        raise ValueError("book 1: % table total is not 100")
    for v, p in zip(values, pct[1:]):
        if abs(round(100 * v / total, 2) - p) > 0.0051:
            raise ValueError(f"book 1: {v} of {total} does not round to {p} %")
    text = BOOK1.read_text(encoding="utf-8")
    check_header(text, "Deo 1", [o for o, _ in ETHNICITY[:PART1]] + [e for _, e in ETHNICITY[:PART1]])
    check_header(text, "Deo 2", [o for o, _ in ETHNICITY[PART1:]] + [PRINTED.get(e, e) for _, e in ETHNICITY[PART1:]])
    return total, values


def book3() -> dict[str, tuple[int, list[int]]]:
    rows = [r for r in country_rows(BOOK3) if len(r) > 1]
    if len(rows) < 2 or len(rows[0]) != len(RELIGION) + 1 or len(rows[1]) != len(MOTHER_TONGUE) + 1:
        raise ValueError(f"book 3: country rows {rows[:2]}")
    text = BOOK3.read_text(encoding="utf-8")
    check_header(text, "1. СТАНОВНИШТВО ПРЕМА ВЈЕРОИСПОВЈЕСТИ", RELIGION)
    check_header(text, "2. СТАНОВНИШТВО ПРЕМА МАТЕРЊЕМ ЈЕЗИКУ", MOTHER_TONGUE)
    rel, mt = ints(rows[0]), ints(rows[1])
    return {"religion": (rel[0], rel[1:]), "mother_tongue": (mt[0], mt[1:])}


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    known: dict[str, dict[str, str]] = {}
    for name in SIDECARS:
        path = schema.PROCESSED_DIR / f"{name}.labels_en.json"
        if path.exists():
            for var, labels in json.loads(path.read_text(encoding="utf-8")).items():
                for o, e in labels.items():
                    known.setdefault(var, {}).setdefault(o, e)
    b3 = book3()
    tables = {
        ("culture", "ethnicity"): (ethnicity(), ETHNICITY),
        ("religion", "religion"): (b3["religion"], [(n, None) for n in RELIGION]),
        ("language", "mother_tongue"): (b3["mother_tongue"], [(n, None) for n in MOTHER_TONGUE]),
    }
    totals = {v: t for (_, v), ((t, _), _) in tables.items()}
    if len(set(totals.values())) != 1:
        raise ValueError(f"tables give different totals {totals}")
    rows, labels_en = [], {}
    for (layer, variable), ((total, values), cats) in tables.items():
        if len(values) != len(cats) or sum(values) != total:
            raise ValueError(f"{variable}: categories {sum(values)} vs total {total}")
        for rid, level in REGIONS.items():
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=o, value=v, share=v / total, source_id=SOURCE_ID)
                     for (o, _), v in zip(cats, values) if v]
        labels_en[variable] = {o: known.get(variable, {}).get(latin(o)) or en or EN_FALLBACK[o] for o, en in cats}
        print(variable, len(cats), "categories, total", total)
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable in tables
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in REGIONS.values() and rid not in REGIONS]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    if not have_raw():
        print("raw files missing: run pipeline/download_monstat_montenegro_census2003_timeline.py")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
