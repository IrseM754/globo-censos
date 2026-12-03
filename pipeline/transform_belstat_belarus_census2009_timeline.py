"""Belarus, Population Census 2009 (Belstat) -> common format, by oblast and Minsk city (timeline, older years).

Timeline source (older years) of belarus/belstat_census2019. Files: see
data/raw/belarus/belstat_census2009_timeline/SOURCE.md (RAR archives, one PDF inside each, opened with 7-Zip).
  census_2009_vol3.rar  Volume III «Национальный состав населения Республики Беларусь» (2011)
      page 7      table 1.1, nationality by oblast and Minsk city, 2009          -> culture/ethnicity, 2009
      pages 8-22  table 1.2, the same nationalities in the censuses 1959-2009,
                  one page of counts per territory; the 1999 column            -> culture/ethnicity, 1999
  bul_republic.rar      bulletin «Общая численность населения, его состав по ... национальностям, языку ...»
      page 25     use of Belarusian and Russian by oblast and Minsk city        -> language/mother_tongue («родной
                                                                                  язык») and language/
                                                                                  language_at_home («язык, на
                                                                                  котором обычно разговаривают
                                                                                  дома»), 2009
Citizenship is published for the Republic only (Volume III, table 6.1); it is not part of this source (the 2019
census, the newest source, has no citizenship mode either).

Text is extracted with xpdf `pdftotext -table` (as in transform_belstat_belarus.py). Both PDFs use fonts whose
Cyrillic glyphs come out shifted into U+023A-U+0279 (the windows-1251 code plus 0x17A) and, in the bulletin,
spaces as U+0003; `fix_text` undoes both. Figures are written with thousands separated by a dot (table 1.1) or
a space (table 1.2, bulletin), the same gap as between two columns, so each data line is split into digit
groups and every segmentation into the expected number of figures (first group 1-3 digits, then groups of
exactly 3; a dash or "..." is one figure) is tried; a line is accepted only if exactly one segmentation passes
the table's own arithmetic:
  - table 1.1: Republic = sum of the 6 oblasts and Minsk city, on every line;
  - table 1.2: the 2009 column equals table 1.1 for the same nationality and territory; the 1999 column is then
    fixed by requiring Republic = sum of the 7 territories for every nationality (exactly one combination);
  - bulletin: each region's total equals its total in table 1.1, Belarusian + Russian do not exceed it, and
    every column of the Republic line equals the sum of the 7 regions.

Partitions (rule 3: categories as published, gaps never estimated), as for the 2019 census:
  - nationality: the 20 most numerous nationalities that Volume III lists; the rest of the published total
    (other nationalities and persons who did not state one) is the explicit residual
    "Not published (other nationalities or not stated)" = total - sum of the listed figures.
  - mother tongue / language at home: only Belarusian and Russian are published by oblast; the rest of the
    total is "Not published (other languages or not stated)".
`category` = the Russian label as printed: nationalities capitalised, as in Volume III («Белорусы»); languages
as the bulletin's column headings («белорусский», «русский»).

Geography: 6 oblasts + Minsk city -> data/boundaries/BYOBL2005 (ISO 3166-2 codes), the layer of the 2019 census;
the Republic line / page of the same tables (published, checked to equal the sum of the regions) -> the whole
country "BY" at level NUTS0 on data/boundaries/BYADM2019, as for the 2019 census. Years 2009 (census of
14 October 2009) and 1999 (ethnicity only; set INCLUDE_1999 = False to leave it out). Volume III gives no note on
boundary changes of the oblasts or Minsk city between 1999 and 2009; the units are matched by name.

English labels (sidecar): those already reviewed for the same Russian label (compared case-insensitively) in
belarus/belstat_census2019 (config/categories.yaml), plus EXTRA_LABELS for a spelling variant.

Writes data/processed/belarus_belstat_census2009_timeline.csv and its .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "belarus/belstat_census2009_timeline"
LABEL_SOURCE = "belarus/belstat_census2019"   # reviewed English labels reused for identical Russian labels
RAW = schema.RAW_DIR / "belarus" / "belstat_census2009_timeline"
VOLUME3 = RAW / "census_2009_vol3.rar"
BULLETIN = RAW / "bul_republic.rar"
RAW_FILES = (VOLUME3, BULLETIN)
NATIONALITY_PAGE = 7
DYNAMICS_PAGES = range(8, 23, 2)        # counts on even pages, shares on the odd ones
LANGUAGE_PAGE = 25
OUT = schema.PROCESSED_DIR / "belarus_belstat_census2009_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "belarus_belstat_census2009_timeline.labels_en.json"
BOUNDARY_VERSION = "BYOBL2005"
COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION = "BY", "NUTS0", "BYADM2019"   # the Republic line (2019 transform)
LEVEL = "oblast"
YEAR = 2009
YEAR_1999 = 1999
INCLUDE_1999 = True
# Column order of table 1.1 and of the bulletin (after the Republic) and the territory headings of table 1.2.
REGIONS = [
    ("BY-BR", "Брестская область"),
    ("BY-VI", "Витебская область"),
    ("BY-HO", "Гомельская область"),
    ("BY-HR", "Гродненская область"),
    ("BY-HM", "г.Минск"),
    ("BY-MI", "Минская область"),
    ("BY-MA", "Могилевская область"),
]
REPUBLIC = "Республика Беларусь"
TOTAL = "Все население"
N_NATIONALITIES = 20
RESIDUAL_NATIONALITY = "Not published (other nationalities or not stated)"
RESIDUAL_LANGUAGE = "Not published (other languages or not stated)"
BELARUSIAN, RUSSIAN = "белорусский", "русский"
# Obvious translations of labels whose spelling differs from the reviewed 2019 label: Volume III prints
# «Молдоване», the 2019 bulletin «молдаване» (same nationality, translated as in 2019).
EXTRA_LABELS = {"ethnicity": {"Молдоване": "Moldovans"}}
PLACEHOLDERS = {"–", "-", "—", "...", "…"}
LABEL_RX = re.compile(r"^\s*([А-Яа-яЁё][^\d…]*?)\s{2,}(\S.*)$")


def fix_text(text: str) -> str:
    """Undo the shifted Cyrillic glyphs (U+023A-U+0279 = windows-1251 + 0x17A) and the U+0003 spaces."""
    out = []
    for ch in text:
        o = ord(ch)
        out.append(bytes([o - 0x17A]).decode("cp1251") if 0x23A <= o <= 0x279 else " " if ch == "\x03" else ch)
    return "".join(out)


def seven_zip() -> str:
    for cand in (shutil.which("7z"), shutil.which("7za"),
                 os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "7-Zip", "7z.exe"),
                 os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "7-Zip", "7z.exe")):
        if cand and os.path.isfile(cand):
            return cand
    raise FileNotFoundError("7-Zip (7z.exe) is needed to open the RAR archives")


def rar_pdf(path: Path) -> bytes:
    """The bytes of the only PDF inside a RAR archive."""
    exe = seven_zip()
    listing = subprocess.run([exe, "l", "-slt", "-ba", "-mcp=866", "-sccUTF-8", str(path)],
                             capture_output=True, check=True).stdout.decode("utf-8")
    names = [line[7:] for line in listing.splitlines() if line.startswith("Path = ")]
    pdfs = [n for n in names if n.lower().endswith(".pdf")]
    if len(pdfs) != 1:
        raise ValueError(f"{path.name}: expected one PDF inside, found {names}")
    data = subprocess.run([exe, "e", "-so", "-mcp=866", "-sccUTF-8", str(path), pdfs[0]],
                          capture_output=True, check=True).stdout
    if not data.startswith(b"%PDF"):
        raise ValueError(f"{path.name}: member {pdfs[0]!r} is not a PDF")
    return data


def pdftotext(pdf: Path, page: int) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    probe = subprocess.run([exe, "-h"], capture_output=True, text=True)
    if "-table" not in (probe.stdout + probe.stderr):
        raise RuntimeError(f"{exe} has no -table mode: install xpdf-tools 4.x (not poppler)")
    res = subprocess.run([exe, "-f", str(page), "-l", str(page), "-table", "-enc", "UTF-8", str(pdf), "-"],
                         capture_output=True, check=True)
    return fix_text(res.stdout.decode("utf-8"))


def segmentations(tokens: list[str], n: int):
    """Every way to read the tokens (digit groups or placeholders) as n figures; a placeholder is a zero."""
    if not tokens:
        if n == 0:
            yield []
        return
    if n == 0:
        return
    head = tokens[0]
    if head in PLACEHOLDERS:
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


def data_lines(text: str, start: str) -> list[tuple[str, list[str]]]:
    """(Russian label, number tokens) of the data lines after the `start` heading."""
    body = text.split(start, 1)[1] if start in text else ""
    out = []
    for line in (start + body).splitlines():
        m = LABEL_RX.match(line)
        if not m:
            continue
        tokens = m.group(2).replace(".", " ").split() if re.search(r"\d\.\d{3}", m.group(2)) else m.group(2).split()
        # (page footers such as «Национальный состав населения Республики Беларусь  7» have a single figure)
        if len(tokens) > 2 and all(re.fullmatch(r"\d+", t) or t in PLACEHOLDERS for t in tokens):
            label = " ".join(m.group(1).split(" / ")[0].split())
            out.append((label, tokens))
    return out


def parse_nationality(text: str) -> tuple[list[int], dict[str, list[int]]]:
    """(totals [Republic, 7 regions], {nationality: [Republic, 7 regions]}) from table 1.1."""
    balanced = lambda s: s[0] == sum(s[1:])  # noqa: E731
    rows = {label: unique(tokens, 8, balanced, label) for label, tokens in data_lines(text, TOTAL)}
    totals = rows.pop(TOTAL)
    if len(rows) != N_NATIONALITIES:
        raise ValueError(f"expected {N_NATIONALITIES} nationalities, got {len(rows)}: {list(rows)}")
    return totals, rows


def dynamics_territory(text: str) -> str:
    """Territory of a page of table 1.2: the heading that ends with ' /' (e.g. «Брестская область /»)."""
    for line in text.splitlines():
        s = line.strip()
        if s.endswith(" /") and s[0].isalpha():
            return " ".join(s[:-2].split())
    raise ValueError("table 1.2 page without a territory heading")


def parse_1999(pages: dict[str, str], v2009: dict[str, dict[str, int]]) -> dict[str, dict[str, int]]:
    """{label (Все население or nationality): {territory: 1999 figure}} from table 1.2.

    v2009[label][territory] are the 2009 figures of table 1.1; territories are REPUBLIC and the REGIONS names."""
    candidates: dict[str, dict[str, set[int]]] = {}
    for territory, text in pages.items():
        for label, tokens in data_lines(text, TOTAL):
            if label not in v2009:
                raise ValueError(f"table 1.2, {territory}: unexpected row {label!r}")
            want = v2009[label][territory]
            found = {s[4] for s in segmentations(tokens, 6) if s[5] == want}
            if not found:
                raise ValueError(f"table 1.2, {territory}, {label}: no reading ends with the 2009 figure {want}")
            candidates.setdefault(label, {})[territory] = found
    names = [name for _, name in REGIONS]
    out = {}
    for label, by_t in candidates.items():
        if sorted(by_t) != sorted(names + [REPUBLIC]):
            raise ValueError(f"table 1.2, {label}: territories {sorted(by_t)}")
        combos = [[]]
        for name in names:
            combos = [c + [v] for c in combos for v in sorted(by_t[name])]
        hits = [(r, c) for r in by_t[REPUBLIC] for c in combos if r == sum(c)]
        if len(hits) != 1:
            raise ValueError(f"table 1.2, {label}: {len(hits)} readings of the 1999 column add up")
        rep, regs = hits[0]
        out[label] = {REPUBLIC: rep, **dict(zip(names, regs))}
    if TOTAL not in out or len(out) != N_NATIONALITIES + 1:
        raise ValueError(f"table 1.2: {len(out)} rows")
    return out


def parse_language(text: str, region_totals: dict[str, int]) -> dict[str, list[int]]:
    """{region code or 'BY': [total, mother BE, mother RU, home BE, home RU]} from bulletin page 25."""
    names = {name.replace(" ", ""): code for code, name in REGIONS}
    names.update({n.replace(" область", "").replace(" ", ""): c for c, n in REGIONS})
    out = {}
    for label, tokens in data_lines(text, REPUBLIC):
        key = label.replace(" ", "")
        code = "BY" if key == REPUBLIC.replace(" ", "") else names.get(key)
        if code is None:
            continue                                 # urban / rural sub-rows
        t = region_totals[code]
        s = unique(tokens, 7, lambda s, t=t: s[0] == t and s[1] + s[2] <= t and s[3] + s[4] <= t
                   and s[5] <= t and s[6] <= t, label)
        out[code] = s[:5]
    if sorted(out) != sorted([c for c, _ in REGIONS] + ["BY"]):
        raise ValueError(f"language rows: {sorted(out)}")
    for j in range(5):
        if out["BY"][j] != sum(out[c][j] for c, _ in REGIONS):
            raise ValueError(f"language column {j}: Republic != sum of the regions")
    return out


def rows_for(code: str, year: int, variable: str, layer: str, items: list[tuple[str, int]], total: int,
             residual: str) -> list[dict]:
    listed = sum(v for _, v in items)
    if listed > total:
        raise ValueError(f"{code} {year} {variable}: listed {listed} > total {total}")
    items = items + [(residual, total - listed)]
    level, version = (COUNTRY_LEVEL, COUNTRY_VERSION) if code == COUNTRY_ID else (LEVEL, BOUNDARY_VERSION)
    return [{"region_id": code, "level": level, "boundary_version": version, "year": year,
             "layer": layer, "variable": variable, "category": cat, "value": float(v),
             "share": v / total, "source_id": SOURCE_ID} for cat, v in items if v > 0]


def have_raw() -> bool:
    return all(p.is_file() for p in RAW_FILES)


def english_labels(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8")) or {}
    labels: dict[str, dict[str, str]] = {}
    for var, entries in (cats.get(LABEL_SOURCE) or {}).items():
        ok = {e["original"].casefold(): e["en"] for e in entries if e.get("status") == "ok" and e.get("en")}
        for cat in sorted(set(df.loc[df["variable"] == var, "category"]) - {schema.NO_DATA_CATEGORY}):
            if cat.casefold() in ok:
                labels.setdefault(var, {})[cat] = ok[cat.casefold()]
    for var, extra in EXTRA_LABELS.items():
        present = set(df.loc[df["variable"] == var, "category"])
        labels.setdefault(var, {}).update({o: en for o, en in extra.items() if o in present})
    return labels


def transform() -> tuple[pd.DataFrame, dict]:
    if not have_raw():
        raise FileNotFoundError(f"raw files missing in {RAW}; "
                                "run pipeline/download_belstat_belarus_census2009_timeline.py")
    with tempfile.TemporaryDirectory() as tmp:
        vol3, bul = Path(tmp) / "vol3.pdf", Path(tmp) / "bulletin.pdf"
        vol3.write_bytes(rar_pdf(VOLUME3))
        bul.write_bytes(rar_pdf(BULLETIN))
        nat_text = pdftotext(vol3, NATIONALITY_PAGE)
        dyn_pages = {}
        for p in DYNAMICS_PAGES:
            text = pdftotext(vol3, p)
            dyn_pages[dynamics_territory(text)] = text
        lang_text = pdftotext(bul, LANGUAGE_PAGE)

    totals, nationalities = parse_nationality(nat_text)
    region_totals = {"BY": totals[0], **{code: totals[i + 1] for i, (code, _) in enumerate(REGIONS)}}
    language = parse_language(lang_text, region_totals)

    rows: list[dict] = []
    for i, (code, _) in enumerate([(COUNTRY_ID, REPUBLIC), *REGIONS], start=-1):
        rows += rows_for(code, YEAR, "ethnicity", "culture",
                         [(nat, vals[i + 1]) for nat, vals in nationalities.items()], totals[i + 1],
                         RESIDUAL_NATIONALITY)
        t, m_be, m_ru, h_be, h_ru = language[code]
        rows += rows_for(code, YEAR, "mother_tongue", "language", [(BELARUSIAN, m_be), (RUSSIAN, m_ru)], t,
                         RESIDUAL_LANGUAGE)
        rows += rows_for(code, YEAR, "language_at_home", "language", [(BELARUSIAN, h_be), (RUSSIAN, h_ru)], t,
                         RESIDUAL_LANGUAGE)

    if INCLUDE_1999:
        v2009 = {label: {REPUBLIC: vals[0], **{name: vals[i + 1] for i, (_, name) in enumerate(REGIONS)}}
                 for label, vals in [(TOTAL, totals), *nationalities.items()]}
        y1999 = parse_1999(dyn_pages, v2009)
        for code, name in [(COUNTRY_ID, REPUBLIC), *REGIONS]:
            rows += rows_for(code, YEAR_1999, "ethnicity", "culture",
                             [(nat, y1999[nat][name]) for nat in nationalities], y1999[TOTAL][name],
                             RESIDUAL_NATIONALITY)

    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    labels = english_labels(df)
    for (var, year), g in df.groupby(["variable", "year"]):
        print(f"  {var} {year}: {g['region_id'].nunique()} regions, {g['category'].nunique()} categories, "
              f"{len(labels.get(var, {}))} English labels reused")
    return df, labels


def main() -> int:
    if not have_raw():
        print(f"Missing raw files in {RAW}; run pipeline/download_belstat_belarus_census2009_timeline.py first")
        return 1
    df, labels = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
