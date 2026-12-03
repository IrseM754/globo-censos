"""Austria, census 2001 (Volkszählung 2001, Statistik Austria; download_statistik_austria_vz2001_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/osterreich/statistik_austria_vz2001_timeline/{Religion,Umgangssprache,Bevoelkerung}.ods
        (and the Eurostat CITIZEN code list in German and English saved by download_statistik_austria_timeline.py,
        for the English country names, as transform_statistik_austria_timeline.py)
Writes  data/processed/osterreich_statistik_austria_vz2001_timeline.parquet and the .labels_en.json sidecar

Resident population on 15 May 2001:
  religion             (layer religion)  Religion.ods A1, block 2001: Austria (NUTS 0) and the nine Bundesländer
                                         (NUTS 2, unchanged since 1995); the Bundesländer are checked to add up to
                                         Austria for every religion.
  citizenship_country  (layer culture)   Bevoelkerung.ods STAATB, column 2001: Austria only.
  language_usually_spoken  (layer language)  Umgangssprache.ods A2, column "Insgesamt": Austria only. Each person has
                                         one category: "Ausschließlich Deutsch" (German only) or the other language
                                         stated (with or without German).
Census of 15 May 1991 (the last official figures up to 2000: first step of the timeline, QUESTIONS.md Q125), from the
same workbooks: religion (Religion.ods A1, block 1991: Austria and the nine Bundesländer) and citizenship_country
(Bevoelkerung.ods STAATB, column 1991: Austria only), with the same rules and checks. The page has no 1991 table of
the whole population by colloquial language (A1 covers Austrian citizens only, A2 is 2001) or by country of birth.

The page publishes the colloquial language by Bundesland only for Austrian citizens (Umgangssprache.ods A1) and no
2001 table of citizenship or country of birth by Bundesland: those are not used ('no data' at NUTS 2).

Categories as published (German; footnote markers such as " 1)" dropped). Group rows (a row equal to the sum of the
rows that follow it: "Europa", "Sprachen des ehem. Jugoslawien und der Türkei", ...) are left out and their members
kept; a group labelled "darunter" («of which», "Amerika, darunter") lists only some members, so its unlisted rest is
the residual "<group> (sonstige)" = group - listed members (difference of published figures). The leaves must add
up exactly to the published total (checked); share = value / total; zeros not written.
Umgangssprache.ods A2: by its footnotes the row "Sprachen der anerkannten österr. Volksgruppen" also counts the 568
answers "Windisch", which "Slowenisch" excludes; they are counted among the rows of "Sonstige europäische Sprachen"
(whose own row leaves them out: the two group rows are 568 above / below the sum of their rows, while the leaves add
up exactly to the total). No "Windisch" category is published, so none is written.
English names: countries from Eurostat's CITIZEN code list (German label -> English label of the same code, aliases
of transform_statistik_austria_timeline.py), the rest translated word for word (LABELS_EN).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statistik_austria_timeline as at_tl  # noqa: E402

SOURCE_ID = "osterreich/statistik_austria_vz2001_timeline"
RAW = schema.RAW_DIR / "osterreich" / "statistik_austria_vz2001_timeline"
OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria_vz2001_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria_vz2001_timeline.labels_en.json"
YEAR = 2001
EARLIER = 1991                 # census of 15 May 1991: religion and citizenship only (QUESTIONS.md Q125)
TOTAL = "Insgesamt"
RESIDUAL = " (sonstige)"
GAP_LEVELS = ("NUTS0", "NUTS2")
# rows that are neither items nor groups (shares, headings, the complement of Austria)
SKIP = {"Nicht-Österreich", "Ausländeranteil, %", "Nach Kontinenten (ohne Österreich)"}
GROUPS = {
    "citizenship_country": {"Europa", "Amerika, darunter"},
    "language_usually_spoken": {"Sprachen der anerkannten österr. Volksgruppen",
                            "Sprachen des ehem. Jugoslawien und der Türkei", "Englisch, Französisch, Italienisch",
                            "Sonstige europäische Sprachen", "Afrikanische Sprachen", "Asiatische Sprachen"},
    "religion": set(),
}
LABELS_EN = {
    "religion": {
        "Römisch-katholisch": "Roman Catholic", "Evangelisch": "Protestant (Lutheran and Reformed)",
        "Altkatholisch": "Old Catholic", "Israelitisch": "Jewish", "Islamisch": "Islamic", "Sonstiges": "Other",
        "Ohne Bekenntnis": "No religious affiliation", "Ohne Angabe": "Not stated", "Unbekannt": "Unknown",
    },
    "language_usually_spoken": {
        "Ausschließlich Deutsch": "German only", "Burgenland-Kroatisch": "Burgenland Croatian",
        "Romanes": "Romani", "Slowakisch": "Slovak", "Slowenisch": "Slovenian", "Tschechisch": "Czech",
        "Ungarisch": "Hungarian", "Bosnisch": "Bosnian", "Kroatisch": "Croatian", "Mazedonisch": "Macedonian",
        "Serbisch": "Serbian", "Türkisch": "Turkish", "Kurdisch": "Kurdish", "Englisch": "English",
        "Französisch": "French", "Italienisch": "Italian", "Albanisch": "Albanian", "Bulgarisch": "Bulgarian",
        "Dänisch": "Danish", "Finnisch": "Finnish", "Griechisch": "Greek", "Holländisch/Flämisch": "Dutch/Flemish",
        "Norwegisch": "Norwegian", "Polnisch": "Polish", "Portugiesisch": "Portuguese", "Rumänisch": "Romanian",
        "Russisch, Ukrainisch, Weißrussisch": "Russian, Ukrainian, Belarusian", "Schwedisch": "Swedish",
        "Spanisch": "Spanish", "sonstige europäische Sprachen": "Other European languages", "Arabisch": "Arabic",
        "sonstige afrikanische Sprachen": "Other African languages", "Chinesisch": "Chinese",
        "Hebräisch": "Hebrew", "Indisch": "Indian languages", "Indonesisch": "Indonesian", "Japanisch": "Japanese",
        "Koreanisch": "Korean", "Persisch": "Persian", "Philippinisch": "Philippine languages",
        "Thailändisch": "Thai", "Vietnamesisch": "Vietnamese", "andere asiatische Sprachen": "Other Asian languages",
        "Andere Sprachen, unbekannt": "Other languages, unknown",
    },
    "citizenship_country": {
        "Ehem. Jugoslawien (einschl. Slowenien)": "Former Yugoslavia (including Slovenia)",
        "Ehem. Sowjetunion": "Former Soviet Union", "Ehem. Tschechoslowakei": "Former Czechoslovakia",
        "Sonstige europäische Staaten": "Other European countries", "Afrika": "Africa", "Asien": "Asia",
        "Ozeanien": "Oceania", "Amerika (sonstige)": "America (not listed separately)",
        "Staatenlos, ungeklärt, unbekannt": "Stateless, unclear, unknown",
    },
}


def clean(label) -> str:
    return re.sub(r"\s+\d+\)$", "", re.sub(r"\s+", " ", str(label)).strip())


def num(v) -> float:
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    if str(v).strip() in ("-", "–"):
        return 0.0
    raise ValueError(f"not a number: {v!r}")


def leaves(rows: list[tuple[str, list[float]]], groups: set[str], what: str) -> list[tuple[str, list[float]]]:
    """Published items without the group rows. A "darunter" group lists only its first member(s) right after it:
    its rest becomes the residual "<group> (sonstige)" (checked >= 0). The other groups are only dropped: the leaves
    are checked against the published total by the caller (in Umgangssprache.ods A2 two group rows do not equal
    their own rows, see the module docstring, while the leaves add up exactly)."""
    out, i = [], 0
    while i < len(rows):
        label, vec = rows[i]
        i += 1
        if label not in groups:
            out.append((label, vec))
        elif label.endswith("darunter"):
            member = rows[i]
            if member[0] in groups:
                raise ValueError(f"{what}: {label!r} is followed by a group")
            rest = [v - m for v, m in zip(vec, member[1])]
            if any(r < 0 for r in rest):
                raise ValueError(f"{what}: {label!r} smaller than {member[0]!r}")
            out.append(member)
            i += 1
            if any(rest):
                out.append((re.sub(r",?\s*darunter:?$", "", label) + RESIDUAL, rest))
    return out


def religion(year: int = YEAR) -> tuple[list[str], list[tuple[str, list[float]]]]:
    df = pd.read_excel(RAW / "Religion.ods", sheet_name="A1", header=None, engine="odf")
    heads = [clean(h) for h in df.iloc[1, 1:11]]
    start = next(i for i in range(len(df)) if pd.isna(df.iat[i, 0]) and str(df.iat[i, 1]).strip().split(".")[0] == str(year))
    rows = []
    for i in range(start + 1, len(df)):
        label = df.iat[i, 0]
        if pd.isna(label) or str(label).startswith("Q:"):
            break
        rows.append((clean(label), [num(v) for v in df.iloc[i, 1:11]]))
    return heads, rows


def citizenship(year: int = YEAR) -> list[tuple[str, list[float]]]:
    df = pd.read_excel(RAW / "Bevoelkerung.ods", sheet_name="STAATB", header=None, engine="odf")
    (col,) = [j for j in range(1, df.shape[1]) if str(df.iat[1, j]).startswith(str(year))]
    rows = []
    for i in range(3, len(df)):
        label = df.iat[i, 0]
        if pd.isna(label):
            break                    # end of the both-sexes block (next: "Männer")
        if clean(label) in SKIP:
            continue
        rows.append((clean(label), [num(df.iat[i, col])]))
    return rows


def language() -> list[tuple[str, list[float]]]:
    df = pd.read_excel(RAW / "Umgangssprache.ods", sheet_name="A2", header=None, engine="odf")
    if clean(df.iat[1, 1]) != TOTAL:
        raise ValueError(f"Umgangssprache A2: column 1 is {df.iat[1, 1]!r}")
    rows = []
    for i in range(3, len(df)):
        label = df.iat[i, 0]
        if pd.isna(label) or str(label).startswith("Q:"):
            break
        rows.append((clean(label), [num(df.iat[i, 1])]))
    return rows


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    at2 = nuts[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("AT")]
    by_name = {at_tl.key(n): r for r, n in zip(at2["region_id"], at2["name"])}
    en_countries = at_tl.eurostat_names("migr_pop1ctz")
    heads, rel = religion()
    if at_tl.key(heads[0]) != at_tl.key("Österreich"):
        raise ValueError(f"Religion A1: first column {heads[0]!r}")
    regions = ["AT"] + [by_name[at_tl.key(h)] for h in heads[1:]]
    if len(set(regions)) != 10:
        raise ValueError(f"Religion A1: Bundesländer {heads}")
    tables = {"religion": ("religion", regions, rel), "citizenship_country": ("culture", ["AT"], citizenship()),
              "language_usually_spoken": ("language", ["AT"], language())}
    heads_e, rel_e = religion(EARLIER)
    if heads_e != heads:
        raise ValueError("Religion A1: the 1991 block has other columns")
    earlier = {"religion": ("religion", regions, rel_e),
               "citizenship_country": ("culture", ["AT"], citizenship(EARLIER))}
    rows, labels, gaps = [], {}, []
    for year, variable, (layer, regs, published) in [(YEAR, v, x) for v, x in tables.items()] +             [(EARLIER, v, x) for v, x in earlier.items()]:
        if published[0][0] != TOTAL:
            raise ValueError(f"{variable}: first row {published[0][0]!r}")
        total, items = published[0][1], leaves(published[1:], GROUPS[variable], variable)
        names = [n for n, _ in items]
        if len(set(names)) != len(names):
            raise ValueError(f"{variable}: duplicated categories")
        sums = [sum(v[c] for _, v in items) for c in range(len(regs))]
        if sums != total:
            raise ValueError(f"{variable}: items {sums} != total {total}")
        if len(regs) > 1 and any(sum(v[1:]) != v[0] for _, v in items):
            raise ValueError(f"{variable}: Bundesländer do not add up to Austria")
        for col, rid in enumerate(regs):
            level = "NUTS0" if rid == "AT" else "NUTS2"
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=layer,
                          variable=variable, category=c, value=v[col], share=v[col] / total[col], source_id=SOURCE_ID)
                     for c, v in items if v[col] > 0]
        lab, missing = {}, []
        for c in names:
            if c in LABELS_EN[variable]:
                lab[c] = LABELS_EN[variable][c]
            elif variable == "citizenship_country" and at_tl.key(c) in en_countries:
                lab[c] = en_countries[at_tl.key(c)]
            else:
                missing.append(c)
        if missing:
            raise ValueError(f"{variable}: no English name for {missing}")
        labels.setdefault(variable, {}).update(lab)
        print(year, variable, len(items), "categories; Austria", int(total[0]), "; regions", regs)
        gaps += [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=year, layer=layer,
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for lvl, rid in zip(nuts["level"], nuts["region_id"]) if lvl in GAP_LEVELS and rid not in regs]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in ("Religion.ods", "Umgangssprache.ods", "Bevoelkerung.ods"))


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
