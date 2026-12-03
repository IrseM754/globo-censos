"""Armenia 2022 census (Armstat) -> common format, by marz (10 marzes and Yerevan city).

Files: see data/raw/armenia/armstat_census2022/SOURCE.md (sections 5 and 6 of each marz publication, Armenian
labels; the national sections 5 and 6 in Armenian and English only give the English labels).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity   table 5.1 (permanent population by ethnicity), column "Total", rows of the whole marz
                        (the urban/rural and sex breakdowns below are not used)
  - religion/religion   table 5.5 (permanent population by ethnicity and religious belief), row of the whole marz:
                        every religious group as published (the column "has a religious belief" is their subtotal
                        and is only used as a check), "no religious belief" and "refused to answer".
  - culture/place_of_birth   section 6, "population by birthplace, sex and age" (table 6.3; 6.2 in Aragatsotn, whose
                        publication has no citizenship table), column "Total": the marz of birth in Armenia (the
                        "birthplace RA" subtotal is replaced by them), Nagorno Karabakh, and the countries of birth
                        listed for the marz + "Other" (the "birthplace other country" subtotal is replaced by them).
                        The marzes must add up to their subtotal; where the listed countries add up to less than
                        theirs (Aragatsotn, 3 persons) the difference is "Not published (...)" (Q16 = B).
  - culture/citizenship_country   section 6, "population by country of citizenship, residence status and duration"
                        (table 6.2), first block (whole marz): Armenia, the countries listed for the marz, "Other"
                        and stateless persons (where they add up to less than the total, Kotayk: 6 persons, the
                        difference is "Not published (...)", Q16 = B). Not published for Aragatsotn
                        -> that marz is 'no data' for citizenship.
"Refused to answer" and "Other" are published categories and are kept. The list of groups differs by marz (Armstat
publishes per marz only the groups present there); every row adds up exactly to the published total (checked).
Not used: table 5.2 (mother tongue only as "language of own ethnicity / other language", not a language),
5.3 (fluency in other languages, multiple answers), 5.4 (education).

`category` = the Armenian label as published (whitespace collapsed; line-break hyphens such as "Ավետարանա-կան"
removed). English labels go to the labels_en.json sidecar for build_categories.py: Armstat's own English label of
the same row/column of the national table 5.1/5.5 (both editions have the same layout; checked), lightly
normalised in EN_FIXES; the two groups that appear only in marz tables get the plain translation of EXTRA_EN.
Section 6: English from the national tables 6.6 (birthplace) and 6.4 (citizenship) of both editions, paired by
position (checked: same figures row by row); the marz tables list a subset of the national rows. The Nagorno
Karabakh row is printed with an abbreviation nationally and with the full name (with or without a capital letter)
in the marz tables: it is matched by its place in the table (between the Armenian marzes and the "other country"
subtotal) and every marz keeps its own printed label, with Armstat's English label without the "Birthplace-" prefix.

Geography: archive marz_<nid>.7z -> COD-AB P-code (download_armstat_armenia.MARZ_PAGES ->
transform_boundaries_armenia_marzes.UNITS); the 11 units must add up to the national total of the same table.
The national tables (national_hy.7z 5.1 and 5.5, national6_hy.7z birthplace and citizenship; the same parsers) ->
the Republic of Armenia "AM" at level NUTS0 on AMADM2024 (drawn at the Countries level), with the categories as the
national tables publish them (some groups listed only in a marz table are inside "Other" nationally).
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
from transform_boundaries_armenia_marzes import (  # noqa: E402
    BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, UNITS)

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
BIRTH_RA, BIRTH_ABROAD = "Ծննդավայրը` ՀՀ", "Ծննդավայրը` այլ երկիր"   # subtotal rows of the birthplace table
# English labels of section 6 (Armstat English edition) -> display label.
EN6_FIXES = {"c. Yerevan": "Yerevan", "Birthplace- Nagorno Karabakh": "Nagorno-Karabakh", "USA": "United States",
             "No citizenship": "Stateless"}
NO_CITIZENSHIP_TABLE = {"Aragatsotn"}
# Where the listed countries of birth add up to less than the published "birthplace other country" subtotal
# (Aragatsotn: 3 persons), the difference is shown as this residual category (QUESTIONS.md Q16 = B).
NOT_PUBLISHED_ABROAD = "Not published (born in another country: published subtotal minus the listed countries)"
# Same for the citizenship table (Kotayk: 6 persons), whose first block ends where BLOCK_END starts the next one.
NOT_PUBLISHED_CITIZENSHIP = "Not published (published total minus the listed citizenships)"
BLOCK_END = "Ծննդյան օրվանից"
SKIP_TITLES = ("չբնակվող", "notliving")   # compact, lower case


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


def table_by_title(folder: Path, *words: str) -> list[tuple]:
    """Rows of the only table whose title (first rows) contains every word, ignoring whitespace; [] if none.
    Tables about the population not living continuously in its residence (national 6.5) are skipped."""
    hits = []
    for p in folder.rglob("*.xlsx"):
        if p.name.startswith("~$"):
            continue
        rows = list(openpyxl.load_workbook(p, data_only=True).worksheets[0].iter_rows(values_only=True))
        title = compact(" ".join(str(r[0]) for r in rows[:4] if r and r[0] is not None)).lower()
        if all(compact(w).lower() in title for w in words) and not any(x in title for x in SKIP_TITLES):
            hits.append(rows)
    if len(hits) > 1:
        raise ValueError(f"{folder.name}: {len(hits)} tables titled {words}")
    return hits[0] if hits else []


def data_rows(rows: list[tuple]) -> list[tuple[str, float]]:
    return [(norm(r[0]), num(r[1])) for r in rows if r and r[0] is not None and num(r[1]) is not None]


def birthplace(rows: list[tuple]) -> tuple[str, float, list[tuple[str, str, float]]]:
    """(unit label, total, [(role, category, value)]) of the birthplace table; roles: ra, karabakh, abroad."""
    data = data_rows(rows)
    unit, total = data[0]
    keys = [compact(label) for label, _ in data]
    i_ra, i_ab = keys.index(compact(BIRTH_RA)), keys.index(compact(BIRTH_ABROAD))
    if i_ra != 1 or i_ab != i_ra + 13:          # Yerevan + 10 marzes, then Nagorno Karabakh
        raise ValueError(f"birthplace, {unit}: unexpected layout {keys[:16]}")
    ra, karabakh, abroad = data[i_ra + 1:i_ra + 12], data[i_ra + 12], data[i_ab + 1:]
    if sum(v for _, v in ra) != data[i_ra][1]:
        raise ValueError(f"birthplace, {unit}: the marzes do not add up to the 'birthplace RA' subtotal")
    gap = data[i_ab][1] - sum(v for _, v in abroad)
    if gap < 0:
        raise ValueError(f"birthplace, {unit}: the countries exceed the 'birthplace other country' subtotal")
    if gap > 0:   # published subtotal minus the listed countries (Q16 = B); never estimated or spread
        abroad.append((NOT_PUBLISHED_ABROAD, gap))
    items = ([("ra", c, v) for c, v in ra] + [("karabakh", karabakh[0], karabakh[1])]
             + [("abroad", c, v) for c, v in abroad])
    if sum(v for *_, v in items) != total:
        raise ValueError(f"birthplace, {unit}: categories add up to {sum(v for *_, v in items)}, total {total}")
    return unit, total, items


def citizenship(rows: list[tuple]) -> tuple[str, float, list[tuple[str, float]]]:
    """(unit label, total, [(category, value)]) of the first block of the citizenship table."""
    data = data_rows(rows)
    unit, total = data[0]
    items = []
    for label, v in data[1:]:
        if compact(BLOCK_END) in compact(label):      # next block: population living there since birth
            break
        items.append((label, v))
    gap = total - sum(v for _, v in items)
    if gap < 0 or not items:
        raise ValueError(f"citizenship, {unit}: categories add up to {sum(v for _, v in items)}, total {total}")
    if gap > 0:   # published total minus the listed categories (Q16 = B); never estimated or spread
        items.append((NOT_PUBLISHED_CITIZENSHIP, gap))
    return unit, total, items


def english_labels6(hy: Path, en: Path) -> dict[str, dict[str, str]]:
    """{place_of_birth | citizenship_country: {Armenian label (compact): English label}} from the national section 6;
    the key "@karabakh" holds the English label of the Nagorno-Karabakh row."""
    out: dict[str, dict[str, str]] = {}
    for var, word_hy, word_en in (("place_of_birth", "ըստ ծննդավայրի", "by birthplace"),
                                  ("citizenship_country", "ըստ քաղաքացիության երկրի",
                                   "by country of citizenship, status")):
        a, b = data_rows(table_by_title(hy, word_hy)), data_rows(table_by_title(en, word_en))
        if len(b) < len(a) or [v for _, v in a] != [v for _, v in b[:len(a)]]:
            raise ValueError(f"national {var}: the editions differ")
        out[var] = {compact(x): y for (x, _), (y, _) in zip(a, b)}
        if var == "place_of_birth":
            _, _, items = birthplace(table_by_title(hy, word_hy))
            (k,) = [c for role, c, _ in items if role == "karabakh"]
            out[var]["@karabakh"] = out[var][compact(k)]
    return out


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
    level, version = (COUNTRY_LEVEL, COUNTRY_VERSION) if rid == COUNTRY_ID else (LEVEL, BOUNDARY_VERSION)
    return {"region_id": rid, "level": level, "boundary_version": version, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def national_rows(tmp: Path, en: dict, en6: dict, sidecar: dict[str, dict[str, str]]) -> list[dict]:
    """Rows of the Republic of Armenia ("AM") from the national tables, as published there; adds their English labels
    (Armstat's English edition of the same tables) to the sidecar."""
    out: list[dict] = []
    hy, hy6 = tmp / "national_hy", tmp / "national6_hy"
    for (layer, variable), (_, total, items) in ((("culture", "ethnicity"), ethnicity(table_rows(hy, "5.1"))),
                                                 (("religion", "religion"), religion(table_rows(hy, "5.5")))):
        for cat, _ in items:
            eng = en[variable].get(cat)
            if eng is None:
                raise ValueError(f"Armenia, {variable}: no English label for {cat!r}")
            sidecar[variable].setdefault(cat, EN_FIXES.get(eng, eng))
        out += [row(COUNTRY_ID, layer, variable, cat, v, v / total) for cat, v in items if v > 0]
    _, total6, items6 = birthplace(table_by_title(hy6, "ըստ ծննդավայրի"))
    pob = en6["place_of_birth"]
    for role, cat, _ in items6:
        eng = (pob["@karabakh"] if role == "karabakh" else cat if cat == NOT_PUBLISHED_ABROAD
               else pob.get(compact(cat)))
        if eng is None:
            raise ValueError(f"Armenia, place_of_birth: no English label for {cat!r}")
        sidecar["place_of_birth"].setdefault(cat, EN6_FIXES.get(eng, eng))
    out += [row(COUNTRY_ID, "culture", "place_of_birth", cat, v, v / total6) for _, cat, v in items6 if v > 0]
    _, total_c, items_c = citizenship(table_by_title(hy6, "ըստ քաղաքացիության երկրի"))
    if total_c != total6:
        raise ValueError(f"Armenia: citizenship total {total_c}, birthplace total {total6}")
    for cat, _ in items_c:
        eng = cat if cat == NOT_PUBLISHED_CITIZENSHIP else en6["citizenship_country"].get(compact(cat))
        if eng is None:
            raise ValueError(f"Armenia, citizenship_country: no English label for {cat!r}")
        sidecar["citizenship_country"].setdefault(cat, EN6_FIXES.get(eng, eng))
    out += [row(COUNTRY_ID, "culture", "citizenship_country", cat, v, v / total_c) for cat, v in items_c if v > 0]
    print(f"Armenia (national tables): {total6:.0f}; categories "
          f"{ {v: sum(1 for r in out if r['variable'] == v) for v in sidecar} }")
    return out


def main() -> int:
    archives = ([RAW / f"marz_{nid}.7z" for nid in MARZ_PAGES] + [RAW / f"marz6_{nid}.7z" for nid in MARZ_PAGES]
                + [RAW / f"national{s}_{lang}.7z" for s in ("", "6") for lang in ("hy", "en")])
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
        en6 = english_labels6(Path(tmp) / "national6_hy", Path(tmp) / "national6_en")
        nat["place_of_birth"] = birthplace(table_by_title(Path(tmp) / "national6_hy", "ըստ ծննդավայրի"))[1]
        sidecar: dict[str, dict[str, str]] = {"ethnicity": {}, "religion": {}, "place_of_birth": {},
                                              "citizenship_country": {}}
        sums = {"ethnicity": 0.0, "religion": 0.0, "place_of_birth": 0.0}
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
            folder6 = Path(tmp) / f"marz6_{nid}"
            label6, total6, items6 = birthplace(table_by_title(folder6, "ըստ ծննդավայրի"))
            for role, cat, _ in items6:
                pob = en6["place_of_birth"]
                eng = (pob["@karabakh"] if role == "karabakh" else cat if cat == NOT_PUBLISHED_ABROAD
                       else pob.get(compact(cat)))
                if eng is None:
                    raise ValueError(f"{unit}, place_of_birth: no English label for {cat!r}")
                sidecar["place_of_birth"][cat] = EN6_FIXES.get(eng, eng)
            sums["place_of_birth"] += total6
            out += [row(pcode[unit], "culture", "place_of_birth", cat, v, v / total6) for _, cat, v in items6 if v > 0]
            cit_rows = table_by_title(folder6, "ըստ քաղաքացիության երկրի")
            if not cit_rows:
                if unit not in NO_CITIZENSHIP_TABLE:
                    raise ValueError(f"{unit}: no citizenship table")
                out.append(row(pcode[unit], "culture", "citizenship_country", schema.NO_DATA_CATEGORY, None, None))
            else:
                if unit in NO_CITIZENSHIP_TABLE:
                    raise ValueError(f"{unit}: a citizenship table appeared; update NO_CITIZENSHIP_TABLE")
                _, total_c, items_c = citizenship(cit_rows)
                if total_c != total6:
                    raise ValueError(f"{unit}: citizenship total {total_c}, birthplace total {total6}")
                for cat, _ in items_c:
                    eng = cat if cat == NOT_PUBLISHED_CITIZENSHIP else en6["citizenship_country"].get(compact(cat))
                    if eng is None:
                        raise ValueError(f"{unit}, citizenship_country: no English label for {cat!r}")
                    sidecar["citizenship_country"][cat] = EN6_FIXES.get(eng, eng)
                out += [row(pcode[unit], "culture", "citizenship_country", cat, v, v / total_c)
                        for cat, v in items_c if v > 0]
            print(f"{unit} ({label}): {total:.0f}; section 6 ({label6}): {total6:.0f}")
        for variable, s in sums.items():
            if s != nat[variable]:
                raise ValueError(f"{variable}: the 11 units add up to {s}, Armenia {nat[variable]}")
            print(f"{variable}: Armenia {s:.0f}, {len(sidecar[variable])} categories")
        out += national_rows(Path(tmp), en, en6, sidecar)

    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
