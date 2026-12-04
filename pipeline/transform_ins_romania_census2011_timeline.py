"""Romanian census 2011 (INS, RPL 2011 final results; download_ins_romania_census2011_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/romania/ins_census2011_timeline/{sR_Tab_8,sR_TAB_10,sR_TAB_13,vol1_t8,vol1_t9,vol1_t22}.xls
Writes  data/processed/romania_ins_census2011_timeline.csv and the .labels_en.json sidecar

  Tab 8  ethnicity     -> culture/ethnicity
  Tab 10 mother tongue -> language/mother_tongue
  Tab 13 religion      -> religion/religion
  Volume I, table 8  place of birth by county (block of all localities, row "Ambele sexe") -> culture/place_of_birth:
      "LOCALITATEA DE RECENZARE", "ALTA LOCALITATE DIN JUDETUL DE RECENZARE" and "ALT JUDET" (each split, as
      published, into "Municipii si orase" and "Comune"; their "TOTAL" columns are checked and not written) and
      "ALTA TARA". Country, counties and NUTS 2 (sums of counties, as the other tables).
  Volume I, table 9  country of birth (block ROMANIA, row "Ambele sexe", column of the total stable population)
      -> culture/country_of_birth, whole country only (the table has no counties): Romania, 20 countries, "ALTE
      TARI DIN EUROPA" and "TARI DIN ALTE CONTINENTE"; they must add up to the total, and the countries other
      than Romania to "ALTA TARA" of table 8. Footnote marks are removed from the labels (the United Kingdom
      includes the Channel Islands and the British Virgin Islands; the United States Guam, Puerto Rico, the Virgin
      Islands and American Samoa; China Hong Kong and Macao; Israel Palestine).
  Volume I, table 22 citizenship (first block, both sexes) -> culture/citizenship_country for the country, the
      development regions (NUTS 2, published rows, never sums) and the counties: "CETATENI ROMANI", the 16
      countries of citizenship, "Alte tari din Europa", "Tari din alte continente", "Fara cetatenie" (stateless)
      and "Informatie nedisponibila". "CETATENI STRAINI: TOTAL" (the subtotal of everything but the Romanian
      citizens) is checked and not written; the two last columns (dual citizens, an overlapping count) and the
      macroregions (NUTS 1) are not used. Cells "*" (fewer than 3) go to "Not published (confidential)" = total
      minus the published cells, as in the other tables.
Same rules as transform_ins_romania.py (2021): "-" = zero, "*" = confidential; where a row has confidential cells,
the published total minus the published categories is the residual "Not published (confidential)" (Q16 = B), and
rows without "*" must add up exactly; "Informatie nedisponibila" (information not available) is a published
category and is kept. `category` = the Romanian label as published (header of the table, blanks normalised).
English labels: the 2021 census ones (config/categories.yaml, romania/ins_census2021) for the same wording,
otherwise ENGLISH below (INS publishes no English edition).

Geography (rows are named): ROMANIA -> NUTS0 RO; the counties (and the Municipality of Bucharest) -> NUTS 3 by name
without diacritics, as in 2021; the NUTS 2 development regions are the sums of their counties (confidential residuals
added up too). All counties must add up to the country. Municipalities, towns and communes are not used: without
2011 boundaries their changes since 2011 cannot be checked.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_ins_romania import CONFIDENTIAL, label, norm  # noqa: E402

SOURCE_ID = "romania/ins_census2011_timeline"
RAW = schema.RAW_DIR / "romania" / "ins_census2011_timeline"
OUT = schema.PROCESSED_DIR / "romania_ins_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "romania_ins_census2011_timeline.labels_en.json"
YEAR = 2011
TABLES = {"sR_Tab_8.xls": ("culture", "ethnicity", "8. POPULATIA STABILA DUPA ETNIE"),
          "sR_TAB_10.xls": ("language", "mother_tongue", "10. POPULATIA STABILA DUPA LIMBA MATERNA"),
          "sR_TAB_13.xls": ("religion", "religion", "13. POPULATIA  STABILA DUPA RELIGIE")}
HEADER_ROW, NUMBER_ROW = 3, 4
PLACE_FILE, PLACE_TITLE = "vol1_t8.xls", "8. POPULATIA PE SEXE, DUPA LOCUL NASTERII"
BIRTH_FILE, BIRTH_TITLE = "vol1_t9.xls", "9. POPULATIA PE SEXE, DUPA TARA DE NASTERE"
BOTH_SEXES, URBAN_BLOCK = "Ambele sexe", "MUNICIPII SI ORASE"
PLACE_GROUPS = ["LOCALITATEA DE RECENZARE", "ALTA LOCALITATE DIN JUDETUL DE RECENZARE", "ALT JUDET", "ALTA TARA"]
PLACE_SPLIT = ["Municipii si orase", "Comune"]          # sub-columns of the two middle groups, after their TOTAL
PLACE_ABROAD, BIRTH_HOME, BIRTH_HEADER = "ALTA TARA", "ROMANIA", "TARA DE NASTERE"
CIT_FILE, CIT_TITLE = "vol1_t22.xls", "22. POPULATIA PE SEXE, DUPA CETATENIE"
CIT_HOME, CIT_FOREIGN_TOTAL, CIT_NEXT_BLOCK = "CETATENI ROMANI", "TOTAL", "MASCULIN"
CIT_COUNTRIES = ["Republica Moldova", "Turcia", "Italia", "China", "Germania", "Franta", "Siria", "Grecia", "Tunisia",
                 "Serbia", "Israel", "Irak", "Ucraina", "S.U.A.", "Ungaria", "Iran", "Alte tari din Europa",
                 "Tari din alte continente"]
CIT_TAIL = ["Fara cetatenie", "Informatie nedisponibila"]      # columns after the countries, inside the subtotal
ENGLISH: dict[str, dict[str, str]] = {   # plain English names of the 2011 wordings not in the 2021 tables
    "ethnicity": {"Romani": "Romanians",              # "Romani" (without diacritics) = Romanians in this table
                  "Chinezi": "Chinese", "Ceangai": "Csángós"},
    "mother_tongue": {"Romana": "Romanian", "Poloneza": "Polish", "Chineza": "Chinese"},
    "religion": {
        "Ortodoxa": "Orthodox", "Romano-catolica": "Roman Catholic", "Penticostala": "Pentecostal",
        "Greco-catolica": "Greek Catholic", "Baptista": "Baptist", "Adventista de ziua a saptea": "Seventh-day Adventist",
        "Musulmana": "Muslim", "Unitariana": "Unitarian", "Crestina de rit vechi": "Old Rite Christian",
        "Evanghelica lutherana": "Evangelical Lutheran", "Ortodoxa sarba": "Serbian Orthodox",
        "Evanghelica": "Evangelical", "Evanghelica de confesiune augustana": "Evangelical Church of the Augsburg Confession",
        "Mozaica": "Jewish (Mosaic)", "Armeana": "Armenian", "Alta religie": "Other religion", "Atei": "Atheists"},
    "place_of_birth": {
        "LOCALITATEA DE RECENZARE": "Locality of enumeration",
        "ALTA LOCALITATE DIN JUDETUL DE RECENZARE: Municipii si orase":
            "Another locality in the county of enumeration: municipalities and towns",
        "ALTA LOCALITATE DIN JUDETUL DE RECENZARE: Comune": "Another locality in the county of enumeration: communes",
        "ALT JUDET: Municipii si orase": "Another county: municipalities and towns",
        "ALT JUDET: Comune": "Another county: communes", "ALTA TARA": "Another country"},
    "country_of_birth": {
        "ROMANIA": "Romania", "REPUBLICA MOLDOVA": "Republic of Moldova", "ITALIA": "Italy", "SPANIA": "Spain",
        "BULGARIA": "Bulgaria", "UCRAINA": "Ukraine", "UNGARIA": "Hungary", "FEDERATIA RUSA": "Russian Federation",
        "TURCIA": "Turkey", "GRECIA": "Greece", "GERMANIA": "Germany", "FRANTA": "France",
        "REGATUL UNIT AL MARII BRITANII SI IRLANDEI DE NORD": "United Kingdom",
        "STATELE UNITE ALE AMERICII": "United States", "CHINA": "China", "SIRIA": "Syria", "ISRAEL": "Israel",
        "SERBIA": "Serbia", "IRAK": "Iraq", "IRAN": "Iran", "TUNISIA": "Tunisia",
        "ALTE TARI DIN EUROPA": "Other European countries", "TARI DIN ALTE CONTINENTE": "Countries of other continents"},
    "citizenship_country": {
        "CETATENI ROMANI": "Romanian citizens", "Republica Moldova": "Republic of Moldova", "Turcia": "Turkey",
        "Italia": "Italy", "China": "China", "Germania": "Germany", "Franta": "France", "Siria": "Syria",
        "Grecia": "Greece", "Tunisia": "Tunisia", "Serbia": "Serbia", "Israel": "Israel", "Irak": "Iraq",
        "Ucraina": "Ukraine", "S.U.A.": "United States", "Ungaria": "Hungary", "Iran": "Iran",
        "Alte tari din Europa": "Other European countries", "Tari din alte continente": "Countries of other continents",
        "Fara cetatenie": "Stateless", "Informatie nedisponibila": "Information not available"},
}


def clean(c) -> str:
    """Header label: blanks normalised, line-break hyphens joined ("Romano- catolica"), footnote marks removed."""
    return re.sub(r"\d\)$", "", label(c).replace("- ", "-")).strip()


def number(v) -> int | None:
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, str) and v.strip() in (CONFIDENTIAL, CONFIDENTIAL * 2):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def read(path: Path, title: str) -> tuple[list[str], dict[str, tuple[int, list[int | None]]]]:
    """(category labels, {'ROMANIA' or county name: (total, values)})."""
    x = pd.read_excel(path, sheet_name=0, header=None, dtype=object)
    if not str(x.iat[0, 0]).startswith(title):
        raise ValueError(f"{path.name}: title {x.iat[0, 0]!r}")
    ncat = x.shape[1] - 3                                   # name | total | categories | name
    labels = [clean(c) for c in x.iloc[HEADER_ROW, 2:2 + ncat]]
    nums = [str(c) for c in x.iloc[NUMBER_ROW, 1:2 + ncat]]
    if nums != [str(i) for i in range(1, ncat + 2)] or any(not c or c == "nan" for c in labels):
        raise ValueError(f"{path.name}: header {labels} / {nums}")
    out = {}
    for _, r in x.iloc[NUMBER_ROW + 1:].iterrows():
        name = r[0]
        if not isinstance(name, str) or pd.isna(r[1]):
            continue
        indent = len(name) - len(name.lstrip(" "))
        if name.strip() == "ROMANIA" or (indent == 2 and not name.strip()[:3] in ("A. ", "B. ")):
            key = name.strip()
            if key in out:
                raise ValueError(f"{path.name}: duplicate {key}")
            out[key] = (number(r[1]), [number(v) for v in r[2:2 + ncat]])
    return labels, out


def count(v) -> int:
    """A cell of the volume I tables: figures are stored as text; "-" = zero."""
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, str) and v.strip().isdigit():
        return int(v.strip())
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def sheet(fname: str, title: str) -> list[list]:
    x = pd.read_excel(RAW / fname, sheet_name=0, header=None, dtype=object).fillna("")
    if not label(x.iat[0, 0]).startswith(title):
        raise ValueError(f"{fname}: title {x.iat[0, 0]!r}")
    return x.values.tolist()


def named_blocks(rows: list[list]) -> list[tuple[str, list]]:
    """(name, its "Ambele sexe" row) for the first block of a volume I table (all localities: up to the row
    "MUNICIPII SI ORASE"). A name is one or more consecutive rows with text in the first column only; the row of
    both sexes carries its label in the first (table 8) or second (table 9) column."""
    out, name = [], []
    for r in rows[NUMBER_ROW + 2:]:
        first, second = label(r[0]), label(r[1])
        if first == URBAN_BLOCK:
            return out
        if BOTH_SEXES in (first, second):
            if not name:
                raise ValueError("row of both sexes without a name")
            out.append((" ".join(name), r[1:] if first == BOTH_SEXES else r[2:]))
            name = []
        elif first and not second:
            name.append(first)
    raise ValueError(f"no {URBAN_BLOCK!r} row")


def place_of_birth() -> dict[str, tuple[int, dict[str, int]]]:
    """{'ROMANIA' or county name: (total, {place of birth: persons})} from table 8 of volume I."""
    rows = sheet(PLACE_FILE, PLACE_TITLE)
    groups = [label(c) for c in rows[3][2:10] if label(c)]
    subs = [label(c) for c in rows[4][3:9]]
    if groups != PLACE_GROUPS or subs != (["TOTAL"] + PLACE_SPLIT) * 2 or [c for c in rows[5][1:10]] != list(range(1, 10)):
        raise ValueError(f"{PLACE_FILE}: header {groups} / {subs}")
    cats = [PLACE_GROUPS[0]] + [f"{g}: {s}" for g in PLACE_GROUPS[1:3] for s in PLACE_SPLIT] + [PLACE_GROUPS[3]]
    out = {}
    for name, r in named_blocks(rows):
        total, here, t1, a1, b1, t2, a2, b2, abroad = (count(v) for v in r[:9])
        if (t1, t2) != (a1 + b1, a2 + b2):
            raise ValueError(f"{PLACE_FILE} {name}: sub-columns do not add up to their TOTAL")
        if name in out:
            raise ValueError(f"{PLACE_FILE}: duplicate {name}")
        out[name] = (total, dict(zip(cats, [here, a1, b1, a2, b2, abroad])))
    return out


def country_of_birth() -> tuple[int, dict[str, int]]:
    """(total, {country of birth: persons}) for Romania from table 9 of volume I."""
    blocks = [(re.sub(r"[¹²³⁴]", "", n).strip(), count(r[0])) for n, r in named_blocks(sheet(BIRTH_FILE, BIRTH_TITLE))]
    (head, total), rest = blocks[0], blocks[1:]
    if head != BIRTH_HOME or not rest or not rest[0][0].startswith(BIRTH_HEADER):
        raise ValueError(f"{BIRTH_FILE}: unexpected rows {[n for n, _ in blocks[:3]]}")
    rest[0] = (rest[0][0][len(BIRTH_HEADER):].strip(), rest[0][1])
    values = dict(rest)
    if len(values) != len(rest) or rest[0][0] != BIRTH_HOME:
        raise ValueError(f"{BIRTH_FILE}: duplicate or unexpected country rows")
    return total, values


def citizenship() -> tuple[list[str], dict[str, tuple[int, list[int | None]]]]:
    """(categories, {'ROMANIA', development region or county name: (total, values; None = confidential)}) from the
    block of both sexes of table 22 of volume I."""
    rows = sheet(CIT_FILE, CIT_TITLE)
    cats = [CIT_HOME] + CIT_COUNTRIES + CIT_TAIL
    n = len(cats)
    head = [label(rows[2][2]), label(rows[3][3])] + [re.sub(r" [0-9]$", "", label(c)) for c in rows[4][4:4 + len(CIT_COUNTRIES)]] \
        + [label(c) for c in rows[3][n + 1:n + 3]]
    expected = [CIT_HOME, CIT_FOREIGN_TOTAL] + CIT_COUNTRIES + CIT_TAIL
    if [norm(h) for h in head] != [norm(e) for e in expected] or [c for c in rows[5][1:n + 5]] != list(range(1, n + 5)):
        raise ValueError(f"{CIT_FILE}: header {head}")
    out = {}
    for r in rows[NUMBER_ROW + 2:]:
        name = label(r[0])
        if name == CIT_NEXT_BLOCK:
            return cats, out
        if not name or name.startswith("MACROREGIUNEA"):
            continue
        cells = [None if isinstance(v, str) and v.strip() == CONFIDENTIAL else count(v) for v in r[1:n + 3]]
        total, home, foreign, rest = cells[0], cells[1], cells[2], cells[3:]
        if None in (total, home, foreign) or home + foreign != total or name in out:
            raise ValueError(f"{CIT_FILE} {name}: total {total}, Romanian {home}, foreign {foreign}")
        out[name] = (total, [home] + rest)
    raise ValueError(f"{CIT_FILE}: no {CIT_NEXT_BLOCK!r} block")


def region_rows(values: dict[str, dict[str, int]], totals: dict[str, int], layer: str, variable: str) -> list[dict]:
    """Rows of the country and the counties, plus the NUTS 2 regions as the sums of their counties."""
    values, totals = dict(values), dict(totals)
    for r in [r for r in values if len(r) == 5]:
        acc = values.setdefault(r[:4], {})
        for c, v in values[r].items():
            acc[c] = acc.get(c, 0) + v
        totals[r[:4]] = totals.get(r[:4], 0) + totals[r]
    return [dict(region_id=rid, level="NUTS0" if rid == "RO" else "NUTS2" if len(rid) == 4 else "NUTS3",
                 boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable, category=c, value=v,
                 share=v / totals[rid], source_id=SOURCE_ID)
            for rid, d in values.items() for c, v in d.items()]


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    ro = reg[reg["region_id"].str.startswith("RO")]
    nuts3 = {norm(n): r for lv, n, r in zip(ro["level"], ro["name"], ro["region_id"]) if lv == "NUTS3"}
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2021 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("romania/ins_census2021") or {}).items()}
    rows, labels_en = [], {}
    for fname, (layer, variable, title) in TABLES.items():
        labels, data = read(RAW / fname, title)
        counties = {k: v for k, v in data.items() if k != "ROMANIA"}
        if len(counties) != 42 or "ROMANIA" not in data:
            raise ValueError(f"{fname}: {len(counties)} counties")
        values: dict[str, dict[str, int]] = {}
        totals: dict[str, int] = {}
        for name, (total, vals) in data.items():
            rid = "RO" if name == "ROMANIA" else nuts3.get(norm(name)) or nuts3.get(norm(name.replace("MUNICIPIUL ", "")))
            if rid is None:
                raise ValueError(f"{fname}: no NUTS 3 region named {name!r}")
            published = sum(v for v in vals if v)
            rest = total - published
            if rest < 0 or (rest and None not in vals):
                raise ValueError(f"{fname} {name}: categories {published} vs total {total}")
            d = {c: v for c, v in zip(labels, vals) if v}
            if rest:
                d[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
            values[rid], totals[rid] = d, total
        if sum(totals[r] for r in totals if r != "RO") != totals["RO"]:
            raise ValueError(f"{fname}: counties do not add up to the country")
        rows += region_rows(values, totals, layer, variable)
        names = list(labels) + [schema.NOT_PUBLISHED_CONFIDENTIAL]
        labels_en[variable] = {c: (c if c.startswith("Not published") else
                                   en2021.get(variable, {}).get(c) or ENGLISH[variable].get(c) or "") for c in names}
        print(fname, variable, len(values), "regions,", len(labels), "categories; without English:",
              [c for c, e in labels_en[variable].items() if not e])
    # Place of birth by county and country of birth of the whole country (volume I, tables 8 and 9)
    places = place_of_birth()
    if len(places) != 43 or "ROMANIA" not in places:
        raise ValueError(f"{PLACE_FILE}: {len(places)} rows")
    values, totals = {}, {}
    for name, (total, d) in places.items():
        rid = "RO" if name == "ROMANIA" else nuts3.get(norm(name))
        if rid is None or sum(d.values()) != total:
            raise ValueError(f"{PLACE_FILE}: {name!r}: no NUTS 3 region or categories {sum(d.values())} vs {total}")
        values[rid], totals[rid] = {c: v for c, v in d.items() if v}, total
    for c in places["ROMANIA"][1]:
        if sum(values[r].get(c, 0) for r in values if r != "RO") != values["RO"].get(c, 0):
            raise ValueError(f"{PLACE_FILE}: counties do not add up to the country ({c})")
    rows += region_rows(values, totals, "culture", "place_of_birth")
    labels_en["place_of_birth"] = dict(ENGLISH["place_of_birth"])
    birth_total, birth = country_of_birth()
    if birth_total != totals["RO"] or sum(birth.values()) != birth_total             or birth_total - birth[BIRTH_HOME] != places["ROMANIA"][1][PLACE_ABROAD]:
        raise ValueError(f"{BIRTH_FILE}: countries do not add up to the total or to 'ALTA TARA' of table 8")
    rows += region_rows({"RO": {c: v for c, v in birth.items() if v}}, {"RO": birth_total}, "culture",
                        "country_of_birth")
    labels_en["country_of_birth"] = {c: ENGLISH["country_of_birth"][c] for c in birth}
    print("place_of_birth", len(values), "regions; country_of_birth", len(birth), "categories, total", birth_total)
    # Citizenship: country, development regions (published) and counties (volume I, table 22)
    nuts2 = {norm(n): r for lv, n, r in zip(ro["level"], ro["name"], ro["region_id"]) if lv == "NUTS2"}
    cats, data = citizenship()
    if len(data) != 51:
        raise ValueError(f"{CIT_FILE}: {len(data)} rows")
    values, totals = {}, {}
    for name, (total, vals) in data.items():
        rid = "RO" if name == "ROMANIA" else nuts2.get(norm(name)) or nuts3.get(norm(name))
        published = sum(v for v in vals if v)
        rest = total - published
        if rid is None or rid in values or rest < 0 or (rest and None not in vals):
            raise ValueError(f"{CIT_FILE} {name!r}: region {rid}, categories {published} vs total {total}")
        d = {c: v for c, v in zip(cats, vals) if v}
        if rest:
            d[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
        values[rid], totals[rid] = d, total
    for size in (4, 5):                                          # regions and counties add up to the country
        if sum(t for r, t in totals.items() if len(r) == size) != totals["RO"]:
            raise ValueError(f"{CIT_FILE}: level of {size}-character codes does not add up to the country")
    rows += [dict(region_id=rid, level="NUTS0" if rid == "RO" else "NUTS2" if len(rid) == 4 else "NUTS3",
                  boundary_version="NUTS2024", year=YEAR, layer="culture", variable="citizenship_country", category=c,
                  value=v, share=v / totals[rid], source_id=SOURCE_ID) for rid, d in values.items() for c, v in d.items()]
    labels_en["citizenship_country"] = dict(ENGLISH["citizenship_country"]) | {
        schema.NOT_PUBLISHED_CONFIDENTIAL: schema.NOT_PUBLISHED_CONFIDENTIAL}
    print("citizenship_country", len(values), "regions,", len(cats), "categories")
    modes = [(layer, variable, ("NUTS0", "NUTS2", "NUTS3")) for layer, variable, _ in TABLES.values()] + [
        ("culture", "citizenship_country", ("NUTS0", "NUTS2", "NUTS3")),
        ("culture", "place_of_birth", ("NUTS0", "NUTS2", "NUTS3")), ("culture", "country_of_birth", ("NUTS0",))]
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, levels in modes
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in levels and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    missing = {v: [c for c, e in d.items() if not e] for v, d in labels.items()}
    if any(missing.values()):
        raise ValueError(f"categories without an English label: {missing}")
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
