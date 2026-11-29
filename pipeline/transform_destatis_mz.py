"""Germany, Microcensus 2025 first results (Destatis report series 12211) -> common format, whole country.

Reads   data/raw/deutschland/destatis_mz2025/<workbook>.xlsx   (download_destatis_mz.py)
Writes  data/processed/deutschland_destatis_mz.csv and the .labels_en.json sidecar

Newest official figures for Germany (QUESTIONS.md Q58) on two variables, national level only (the report has no
regional breakdown of them). Persons in main-residence households, annual average 2025, published in thousands
(values are stored as persons = thousands x 1000; shares are of the sum of the published categories, which equals
the published total up to rounding).

  language_at_home              table csv-12211-47, whole population: "nur Deutsch" (only German), "vorwiegend
                                deutsch" (mainly German) and the languages of the persons who mainly speak another
                                language at home, as published ("vorwiegend nicht-deutsch" is their sum, not a
                                category). The layout's "vorwiegend " before the first language is dropped.
  country_of_birth_migration_status
                                whole population (user request 2026-11-29: "put Germans in the first place... the
                                entirety of the population"), from two tables of the same report:
                                - csv-12211-01 (population by migration status, Germany, all persons): the three
                                  published groups of people who did not immigrate themselves, as published:
                                  "ohne Migrationshintergrund", "Deutsche ohne eigene Migrationserfahrung" and
                                  "Ausländer ohne eigene Migrationserfahrung" (the last two: born in Germany);
                                - csv-12211-50: persons with their own migration experience (born abroad, all
                                  immigration motives) by country of birth. Their total equals the table-01 groups
                                  "Deutsche/Ausländer mit eigener Migrationserfahrung" (checked, up to rounding), so
                                  both tables partition the same population and nothing is subtracted.
                                Table 50 lists selected countries under continent groups; each group's countries
                                not listed separately are its published total minus its listed members (the same
                                table), e.g. "Übriges Afrika" = "Afrika" minus the listed African countries.

Names as published (German); English names in EN (plain translations of language and country names).
Every other region of the NUTS 2024 catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/destatis_mz2025"
RAW = schema.RAW_DIR / "deutschland" / "destatis_mz2025"
WORKBOOK = RAW / "statistischer-bericht-migrationshintergrund-erst-2010220257005.xlsx"
OUT = schema.PROCESSED_DIR / "deutschland_destatis_mz.csv"
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_destatis_mz.labels_en.json"
YEAR = 2025

LANG_TOTAL = "Zu Hause vorwiegend gesprochene Sprache Insgesamt"
LANG_NOT_GERMAN = "vorwiegend nicht-deutsch"
LANG_MEMO = ("Nachrichtlich Deutsch und mindestens eine andere Sprache", "kein Deutsch, nur andere Sprache(n)")

BIRTH_TOTAL = "Nach Geburtsland zusammen"
# csv-12211-01: migration status groups without own migration experience (categories), and with it (= table 50 total)
STATUS_NOT_IMMIGRATED = ["ohne Migrationshintergrund", "Deutsche ohne eigene Migrationserfahrung",
                         "Ausländer ohne eigene Migrationserfahrung"]
STATUS_IMMIGRATED = ["Deutsche mit eigener Migrationserfahrung", "Ausländer mit eigener Migrationserfahrung"]
STATUS_TOTAL = "Bevölkerung Insgesamt"
# group -> (members listed in the table, name of the rest). Members may be groups themselves.
BIRTH_GROUPS = {
    "Europa": (["EU-27", "Sonstiges Europa"], None),
    "EU-27": (["Bulgarien", "Frankreich", "Griechenland", "Italien", "Kroatien", "Niederlande, Königreich der",
               "Österreich", "Polen", "Portugal", "Rumänien", "Spanien", "Tschechien", "Ungarn"],
              "Übrige EU-27-Staaten"),
    "Sonstiges Europa": (["Bosnien und Herzegowina", "Kosovo", "Moldau, Republik", "Nordmazedonien",
                          "Russische Föderation", "Schweiz", "Serbien", "Türkei", "Ukraine", "Vereinigtes Königreich"],
                         "Übriges sonstiges Europa"),
    "Afrika": (["Ägypten, Algerien, Libyen", "Eritrea", "Marokko", "Nigeria", "Tunesien"], "Übriges Afrika"),
    "Amerika": (["Nordamerika", "Mittel- und Südamerika"], None),
    "Nordamerika": (["Vereinigte Staaten"], "Übriges Nordamerika"),
    "Mittel- und Südamerika": (["Brasilien"], "Übriges Mittel- und Südamerika"),
    "Asien": (["Naher und Mittlerer Osten", "Sonstiges Asien"], None),
    "Naher und Mittlerer Osten": (["Irak", "Iran, Islamische Republik", "Kasachstan", "Kigisistan", "Libanon",
                                   "Syrien, Arabische Republik"], "Übriger Naher und Mittlerer Osten"),
    "Sonstiges Asien": (["Afghanistan", "China", "Indien", "Pakistan", "Thailand", "Vietnam"], "Übriges sonstiges Asien"),
}
BIRTH_TOP = ["Europa", "Afrika", "Amerika", "Asien", "Australien und Ozeanien"]

EN = {
    # language_at_home
    "nur Deutsch": "Only German", "vorwiegend deutsch": "Mainly German", "Albanisch": "Albanian",
    "Arabisch": "Arabic", "Bosnisch": "Bosnian", "Bulgarisch": "Bulgarian", "Chinesisch": "Chinese",
    "Dänisch": "Danish", "Englisch": "English", "Französisch": "French", "Griechisch": "Greek", "Hindi": "Hindi",
    "Italienisch": "Italian", "Kroatisch": "Croatian", "Kurdisch": "Kurdish", "Mazedonisch": "Macedonian",
    "Niederländisch": "Dutch", "Paschtu": "Pashto", "Persisch": "Persian", "Polnisch": "Polish",
    "Portugiesisch": "Portuguese", "Rumänisch": "Romanian", "Russisch": "Russian", "Serbisch": "Serbian",
    "Spanisch": "Spanish", "Türkisch": "Turkish", "Ukrainisch": "Ukrainian", "Ungarisch": "Hungarian",
    "Urdu": "Urdu", "Vietnamesisch": "Vietnamese",
    "Eine andere in Europa gesprochene Sprache": "Another language spoken in Europe",
    "Eine andere in Afrika gesprochene Sprache": "Another language spoken in Africa",
    "Eine andere in Asien gesprochene Sprache": "Another language spoken in Asia",
    "Eine sonstige Sprache": "Another language",
    # country_of_birth_migration_status
    "ohne Migrationshintergrund": "No migration background (German citizens by birth whose parents both are too)",
    "Deutsche ohne eigene Migrationserfahrung": "Born in Germany with a migration background: German citizens",
    "Ausländer ohne eigene Migrationserfahrung": "Born in Germany with a migration background: foreign citizens",
    "Bulgarien": "Bulgaria", "Frankreich": "France", "Griechenland": "Greece", "Italien": "Italy",
    "Kroatien": "Croatia", "Niederlande, Königreich der": "Netherlands", "Österreich": "Austria",
    "Polen": "Poland", "Portugal": "Portugal", "Rumänien": "Romania", "Spanien": "Spain", "Tschechien": "Czechia",
    "Ungarn": "Hungary", "Übrige EU-27-Staaten": "Other EU-27 countries (not listed separately)",
    "Bosnien und Herzegowina": "Bosnia and Herzegovina", "Kosovo": "Kosovo", "Moldau, Republik": "Moldova",
    "Nordmazedonien": "North Macedonia", "Russische Föderation": "Russia", "Schweiz": "Switzerland",
    "Serbien": "Serbia", "Türkei": "Türkiye", "Ukraine": "Ukraine", "Vereinigtes Königreich": "United Kingdom",
    "Übriges sonstiges Europa": "Other European countries outside the EU (not listed separately)",
    "Ägypten, Algerien, Libyen": "Egypt, Algeria, Libya", "Eritrea": "Eritrea", "Marokko": "Morocco",
    "Nigeria": "Nigeria", "Tunesien": "Tunisia", "Übriges Afrika": "Other African countries (not listed separately)",
    "Vereinigte Staaten": "United States", "Übriges Nordamerika": "Other North American countries (not listed separately)",
    "Brasilien": "Brazil",
    "Übriges Mittel- und Südamerika": "Other Central and South American countries (not listed separately)",
    "Irak": "Iraq", "Iran, Islamische Republik": "Iran", "Kasachstan": "Kazakhstan", "Kigisistan": "Kyrgyzstan",
    "Libanon": "Lebanon", "Syrien, Arabische Republik": "Syria",
    "Übriger Naher und Mittlerer Osten": "Other Near and Middle East countries (not listed separately)",
    "Afghanistan": "Afghanistan", "China": "China", "Indien": "India", "Pakistan": "Pakistan",
    "Thailand": "Thailand", "Vietnam": "Viet Nam",
    "Übriges sonstiges Asien": "Other Asian countries (not listed separately)",
    "Australien und Ozeanien": "Australia and Oceania",
}


def _sheet(name: str) -> list[tuple]:
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True)
    rows = list(wb[name].iter_rows(values_only=True))
    wb.close()
    return rows[1:]


def _number(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    raise ValueError(f"no figure ({v!r}) where one is needed")


def language() -> dict[str, float]:
    rows = [r for r in _sheet("csv-12211-47")
            if r[7] == "Bevölkerung insgesamt" and r[9] == "Nach Migrationsstatus insgesamt"]
    vals = {" ".join(str(r[5]).split()): r[10] for r in rows}
    vals = {k.removeprefix("vorwiegend ") if k not in ("vorwiegend deutsch", LANG_NOT_GERMAN) else k: v
            for k, v in vals.items()}
    total, not_german = _number(vals.pop(LANG_TOTAL)), _number(vals.pop(LANG_NOT_GERMAN))
    for k in LANG_MEMO:
        vals.pop(k)
    leaves = {k: _number(v) for k, v in vals.items()}
    langs = sum(v for k, v in leaves.items() if k not in ("nur Deutsch", "vorwiegend deutsch"))
    if abs(langs - not_german) > 0.02 * not_german or abs(sum(leaves.values()) - total) > 0.01 * total:
        raise ValueError("language categories do not add up to the published totals")
    return leaves


def birth() -> dict[str, float]:
    rows = [r for r in _sheet("csv-12211-50")
            if r[5] == "Hauptmotiv für die Zuwanderung Insgesamt" and r[6] == "Geburtsland"]
    vals = {str(r[7]).strip(): r[8] for r in rows}
    leaves: dict[str, float] = {}

    def expand(group: str) -> float:
        members, rest = BIRTH_GROUPS[group]
        listed = 0.0
        for m in members:
            listed += expand(m) if m in BIRTH_GROUPS else leaves.setdefault(m, _number(vals[m]))
        gap = _number(vals[group]) - listed
        if rest is None:
            if abs(gap) > 2:   # rounding of figures in thousands
                raise ValueError(f"{group}: its members do not add up to it")
        elif gap < 0:
            raise ValueError(f"{group}: listed members exceed the group")
        elif gap > 0:
            leaves[rest] = gap
        return _number(vals[group])

    top = sum(expand(g) if g in BIRTH_GROUPS else leaves.setdefault(g, _number(vals[g])) for g in BIRTH_TOP)
    if abs(top - _number(vals[BIRTH_TOTAL])) > 2:
        raise ValueError("continents do not add up to the total")
    status = migration_status()
    if abs(sum(status[k] for k in STATUS_IMMIGRATED) - _number(vals[BIRTH_TOTAL])) > 3:
        raise ValueError("table 50 does not cover the persons with own migration experience of table 01")
    not_immigrated = {k: status[k] for k in STATUS_NOT_IMMIGRATED}
    if abs(sum(not_immigrated.values()) + top - status[STATUS_TOTAL]) > 5:
        raise ValueError("migration status groups and immigrants do not add up to the population")
    return {**not_immigrated, **leaves}


def migration_status() -> dict[str, float]:
    """Germany, all persons in main-residence households, by migration status (csv-12211-01)."""
    rows = [r for r in _sheet("csv-12211-01")
            if r[3] == YEAR and r[6] == "Geschlecht" and r[7] == "Nach Privathaushalten insgesamt"]
    vals = {" ".join(str(r[5]).split()): r[8] for r in rows}
    return {k: _number(vals[k]) for k in [STATUS_TOTAL, *STATUS_NOT_IMMIGRATED, *STATUS_IMMIGRATED]}


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == "NUTS2024"]
    rows, labels = [], {}
    for layer, variable, leaves in (("language", "language_at_home", language()),
                                    ("culture", "country_of_birth_migration_status", birth())):
        missing = sorted(set(leaves) - set(EN))
        if missing:
            raise ValueError(f"no English name for {missing}")
        tot = sum(leaves.values())
        labels[variable] = {k: EN[k] for k in leaves}
        rows += [dict(region_id="DE", level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer=layer,
                      variable=variable, category=k, value=v * 1000, share=v / tot, source_id=SOURCE_ID)
                 for k, v in leaves.items()]
        rows += [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=YEAR, layer=layer,
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for rid, lvl in nuts[["region_id", "level"]].itertuples(index=False) if rid != "DE"]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; categories", d.groupby("variable")["category"].nunique().to_dict())
    for v, g in d.groupby("variable"):
        print(" ", v, [(c, round(s, 3)) for c, s in g.nlargest(5, "share")[["category", "share"]].values])
    return 0


if __name__ == "__main__":
    sys.exit(main())
