"""Germany, Central Register of Foreigners (AZR) on 31 December 2025 -> common format.

Reads   data/raw/deutschland/destatis_azr2025/  (download_destatis_azr.py): the statistical report workbook
        "Ausländische Bevölkerung 2025" plus the Destatis country code list and the Eurostat CITIZEN code list
Writes  data/processed/deutschland_destatis_azr.csv and the .labels_en.json sidecar

Newest official citizenship figures for Germany (QUESTIONS.md Q58). The register only counts foreign residents
(persons without German citizenship): variable `foreign_citizenship_country`, base = foreign residents, labelled
"foreign residents only" in the web; nothing is subtracted from another source to obtain the German citizens.

Levels:
  NUTS0  Germany, every citizenship as published (table 12521-10; values "." = no figure are left out; the
         continent subtotals are not categories).
  NUTS2  the regions of table 12521-13 that are exactly one NUTS 2 2024 unit (Regierungsbezirke, statistical regions,
         former Regierungsbezirke/Direktionsbezirke, and the Länder that are a single NUTS 2 unit), checked by their
         Kreise: the Kreise listed under the region are exactly the Kreise of that NUTS 2 unit.
  NUTS3  the Kreise / kreisfreie Städte (AGS of 5 digits = first 5 digits of the LAU 2024 code; 1:1 with NUTS 3 2024).
  Table 12521-13 only publishes the 5 most frequent citizenships of each region and its total: the rest is shown as
  "Übrige Staatsangehörigkeiten (nicht unter den 5 häufigsten)" = total minus the five (two published figures of the
  same table). Shares are of the published total.
Kreise published only together (Kassel city + district; Cottbus + Spree-Neiße; the whole Saarland, also = NUTS 2
DEC0) keep 'no data' as single Kreise (a figure is never split between units); QUESTIONS.md Q65 = B: each group's
published row is a NUTS3-level unit of the derived boundary version DEAZR2025 (the union of its Kreise,
transform_boundaries_germany_azr.py), region_id DEAZR-<NUTS 3 codes>. The Länder that consist of several NUTS 2
units (NUTS 1) are not drawn.

Names: German as published in the layout sheet 12521-10 (with umlauts); the Kreis table's ISO alpha-2 codes are
joined to the Destatis country keys of 12521-10 through the Destatis "Codeliste Staat". English names: the Eurostat
CITIZEN label of the same ISO code (Eurostat writes EL/UK for GR/GB); the few rows without one code are in EN_EXTRA.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/destatis_azr2025"
RAW = schema.RAW_DIR / "deutschland" / "destatis_azr2025"
WORKBOOK = RAW / "statistischer-bericht-auslaend-bevoelkerung-2010200257005.xlsx"
OUT = schema.PROCESSED_DIR / "deutschland_destatis_azr.csv"
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_destatis_azr.labels_en.json"
LAYER = "culture"
VARIABLE = "foreign_citizenship_country"
YEAR = 2025
OTHER = "Übrige Staatsangehörigkeiten (nicht unter den 5 häufigsten)"
OTHER_EN = "Other citizenships (not among the 5 most frequent)"
NO_KEY = "Kein_Staatsangehoerigkeitsschluessel"
# Rows of 12521-10 without one Destatis key that are categories (not continent subtotals), English names
EN_EXTRA = {
    "staatenlos": "Stateless",
    "Britische Überseegebiete": "British Overseas Territories",
    "Ungeklärt und ohne Angabe": "Unclear and not stated",
    "Sudan (mit und ohne Südsudan)": "Sudan (with and without South Sudan)",
}
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}
DERIVED_VERSION = "DEAZR2025"   # unions of the Kreise published together (Q65 = B)


def derived_id(members) -> str:
    return "DEAZR-" + "-".join(sorted(members))
# Territories that are not in the Destatis list of states (Codeliste Staat): their ISO alpha-2 code, used only to
# take the English label from the Eurostat CITIZEN list
ISO_EXTRA = {"Hong Kong": "HK", "Macau": "MO", "Taiwan": "TW", "Palästinensische Gebiete": "PS"}


def _rows(sheet: str) -> list[tuple]:
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True)
    return [tuple(x.strip() if isinstance(x, str) else x for x in r) for r in wb[sheet].iter_rows(values_only=True)]


def germany() -> tuple[dict[str, float], dict[str, str], dict[str, str]]:
    """({German name: count}, {Destatis key: German name}, {German name: English name}) from table 12521-10."""
    csv = [r for r in _rows("csv-12521-10")[1:] if r[4]]
    layout = _rows("12521-10")
    start = next(i for i, r in enumerate(layout) if r[0] == "Insgesamt")
    layout = [r for r in layout[start:] if r[0] and r[1] is not None][:len(csv)]   # drop "nachrichtlich:" etc.
    codes = json.loads((RAW / "staat_codelist.json").read_text(encoding="utf-8"))["daten"]
    key_iso = {d[0]: d[7] for d in codes}
    key_short = {d[0]: d[2] for d in codes}
    citizen = pd.read_csv(RAW / "eurostat_citizen_en.tsv", sep="\t", header=None, dtype=str,
                          keep_default_na=False, names=["code", "label"])
    iso_en = dict(zip(citizen["code"], citizen["label"]))
    values, key_name, en, missing = {}, {}, {}, []
    for c, lay in zip(csv, layout):
        if c[6] != lay[1]:
            raise ValueError(f"layout and csv sheets of 12521-10 differ: {c} / {lay}")
        name = lay[0]
        keys = [k for k in re.split(r"[,_\s]+", c[5]) if k] if c[5] != NO_KEY else []
        if not keys and name not in EN_EXTRA:
            continue          # continent and group subtotals
        if c[6] in (".", "-", None):
            continue          # no figure published
        values[name] = float(c[6])
        isos = [key_iso[k] for k in keys if k in key_iso]
        if len(set(isos)) > 1:   # e.g. New Zealand with the Cook Islands and Niue (one citizenship): the key named alike
            isos = [key_iso[k] for k in keys if key_short.get(k) == name]
        if not isos and name in ISO_EXTRA:
            isos = [ISO_EXTRA[name]]
        for k in keys:
            key_name[k] = name
        if name in EN_EXTRA:
            en[name] = EN_EXTRA[name]
        elif len(set(isos)) == 1:
            en[name] = iso_en[EUROSTAT_CODE.get(isos[0], isos[0])]
        else:
            missing.append(name)
    if missing:
        raise ValueError(f"no single ISO code for {missing}")
    iso_name = {key_iso[k]: n for k, n in key_name.items() if k in key_iso}
    iso_name.update({iso: n for n, iso in ISO_EXTRA.items()})
    return values, iso_name, en


def regions(iso_name: dict[str, str]) -> tuple[dict[str, dict], dict[str, dict], dict[tuple, dict]]:
    """Top-5 rows of table 12521-13 -> ({NUTS 2: counts}, {NUTS 3: counts}, {NUTS 3 group published together: counts})."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    kreis_nuts3 = dict(zip(lau["lau_id"].str[3:8], lau["nuts3"]))
    if len(set(kreis_nuts3.values())) != len(kreis_nuts3):
        raise ValueError("Kreise and NUTS 3 units are not 1:1")
    nuts2_kreise: dict[str, set[str]] = {}
    for k, n3 in kreis_nuts3.items():
        nuts2_kreise.setdefault(n3[:4], set()).add(k)

    rows = [r for r in _rows("csv-12521-13")[1:] if r[5] == "Insgesamt" and r[3] != "Deutschland"]

    def counts(r: tuple) -> dict[str, float]:
        out = {}
        for i in range(7, 17, 2):
            out[iso_name[r[i]]] = out.get(iso_name[r[i]], 0.0) + float(r[i + 1])
        rest = float(r[6]) - sum(out.values())
        if rest < 0:
            raise ValueError(f"top 5 exceed the total: {r}")
        if rest > 0:
            out[OTHER] = rest
        return out

    def ags(r: tuple) -> list[str]:
        parts = [p for p in re.split(r"[,\s]+", r[4]) if p]
        return parts if all(p.isdigit() and len(p) == 5 for p in parts) else []

    n2, n3, merged = {}, {}, {}
    for i, r in enumerate(rows):
        members = ags(r)
        if len(members) == 1:
            if members[0] not in kreis_nuts3:
                raise ValueError(f"unknown Kreis {members[0]}")
            n3[kreis_nuts3[members[0]]] = counts(r)
        elif len(members) > 1:    # Kreise published together
            merged[tuple(sorted(kreis_nuts3[m] for m in members))] = counts(r)
        else:                     # aggregate row: its Kreise are the Kreis rows until the next aggregate row or Land
            for nxt in rows[i + 1:]:
                if not ags(nxt) or (members and ags(nxt)[0][:2] != members[0][:2]):
                    break
                members += ags(nxt)
        # a single Kreis or merged row can also be a whole NUTS 2 unit (Berlin, Hamburg, Saarland)
        units = [u for u, ks in nuts2_kreise.items() if ks == set(members)]
        if units:
            n2[units[0]] = counts(r)
    if any(set(g) & set(n3) for g in merged):
        raise ValueError("a Kreis is published both alone and in a group")
    return n2, n3, merged


def merged_groups() -> list[list[str]]:
    """NUTS 3 codes of each group of Kreise published together (for transform_boundaries_germany_azr.py)."""
    _, iso_name, _ = germany()
    return [list(g) for g in regions(iso_name)[2]]


def transform() -> tuple[pd.DataFrame, dict]:
    de, iso_name, en = germany()
    n2, n3, merged = regions(iso_name)
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows = []
    derived = pd.read_csv(schema.BOUNDARIES_DIR / f"{DERIVED_VERSION}.regions.csv", dtype=str)
    if sorted(derived["region_id"]) != sorted(derived_id(g) for g in merged):
        raise ValueError(f"{DERIVED_VERSION} is out of date: run transform_boundaries_germany_azr.py")
    for g, s in merged.items():
        tot = sum(s.values())
        rows += [dict(region_id=derived_id(g), level="NUTS3", boundary_version=DERIVED_VERSION, year=YEAR,
                      layer=LAYER, variable=VARIABLE, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                 for c, v in s.items()]
    for level, series in (("NUTS0", {"DE": de}), ("NUTS2", n2), ("NUTS3", n3)):
        for rid, s in series.items():
            tot = sum(s.values())
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                          variable=VARIABLE, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                     for c, v in s.items()]
        ids = cat.loc[cat["level"] == level, "region_id"]   # every other region of the catalogue: explicit no data
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in ids if rid not in series]
    used = {r["category"] for r in rows} - {schema.NO_DATA_CATEGORY}
    labels = {c: (OTHER_EN if c == OTHER else en[c]) for c in used}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict(), "; no data", df[df["category"] == schema.NO_DATA_CATEGORY].groupby("level").size().to_dict(),
          "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
