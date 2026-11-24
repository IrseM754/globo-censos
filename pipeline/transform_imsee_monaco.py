"""Monaco residents by nationality (IMSEE, population census 2025) -> common format.

File: see data/raw/monaco/imsee_census2025/SOURCE.md (workbook "Répartition nationalités", whole Principality).

Mode (rule 3: categories as published, gaps never estimated):
  - culture/citizenship_country   the nationalities with a published figure (French labels as published, e.g.
                                  "Monégasque", "Français(e)"), Monaco drawn as one unit (QUESTIONS.md Q42 = B).

How the workbook counts (its own warning): residents with several nationalities are counted once in each of them
(Monegasques only as "Monégasque"), so the figures add up to more than the resident population; nationalities with
fewer than 10 residents are listed as "<10" with no figure (left out: nothing is estimated); figures are not whole
numbers because IMSEE itself estimates the children missing from the registers (kept as published, unrounded).
The workbook has no total. Shares are therefore over the sum of the published figures (declared nationalities), as
for the other multiple-response variables (Hungary, Q24), which keeps every share in [0, 1] and their sum at 1 for
the validator; the source note says so.

English labels: the usual English name of each nationality (EN_LABELS, written by us: plain demonyms, no sensitive
choice), written to the sidecar .labels_en.json for build_categories.py.

Writes data/processed/monaco_imsee_census2025.csv and .labels_en.json.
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
from transform_boundaries_monaco_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

RAW = schema.RAW_DIR / "monaco" / "imsee_census2025" / "nationalites.xlsx"
OUT = schema.PROCESSED_DIR / "monaco_imsee_census2025.csv"
LABELS_OUT = schema.PROCESSED_DIR / "monaco_imsee_census2025.labels_en.json"
SOURCE_ID = "monaco/imsee_census2025"
LAYER, VARIABLE = "culture", "citizenship_country"
TITLE = re.compile(r"Nombre de résidents selon la nationalité en (\d{4})")
SUPPRESSED = "<10"

EN_LABELS = {
    "Monégasque": "Monegasque", "Français(e)": "French", "Italien(ne)": "Italian", "Britannique": "British",
    "Suisse": "Swiss", "Russe": "Russian", "Belge": "Belgian", "Allemand(e)": "German", "Néerlandais(e)": "Dutch",
    "Portugais(e)": "Portuguese", "Américain(e)": "American", "Grec(que)": "Greek", "Canadien(ne)": "Canadian",
    "Espagnol(e)": "Spanish", "Ukrainien(ne)": "Ukrainian", "Suédois(e)": "Swedish", "Australien(ne)": "Australian",
    "Danois(e)": "Danish", "Roumain(e)": "Romanian", "Autrichien(ne)": "Austrian", "Chypriote": "Cypriot",
    "Irlandais(e)": "Irish", "Libanais(e)": "Lebanese", "Brésilien(ne)": "Brazilian", "Philippin(e)": "Filipino",
    "Israélien(ne)": "Israeli", "Polonais(e)": "Polish", "Turc(que)": "Turkish", "Marocain(e)": "Moroccan",
    "Maltais(e)": "Maltese", "Japonais(e)": "Japanese", "Finlandais(e)": "Finnish", "Tunisien(ne)": "Tunisian",
    "Bulgare": "Bulgarian", "Sud Africain(e)": "South African", "Mauricien(ne)": "Mauritian", "Letton(e)": "Latvian",
    "Lituanien(ne)": "Lithuanian", "Croate": "Croatian", "Norvégien(ne)": "Norwegian", "Algérien(ne)": "Algerian",
    "Kittitien(ne)": "Kittitian and Nevisian", "Luxembourgeois(e)": "Luxembourgish", "Iranien(ne)": "Iranian",
    "Argentin(e)": "Argentinian", "Tchèque": "Czech", "Hongrois(e)": "Hungarian", "Serbe": "Serbian",
    "Égyptien(ne)": "Egyptian", "Mexicain(e)": "Mexican", "Slovaque": "Slovak", "Kazakh": "Kazakh",
    "Saoudien(ne)": "Saudi", "Néo-Zélandais(e)": "New Zealander", "Indien(ne)": "Indian", "Estonien(ne)": "Estonian",
    "Slovène": "Slovenian", "Chinois(e)": "Chinese", "Colombien(ne)": "Colombian", "Biélorusse": "Belarusian",
    "Moldave": "Moldovan", "Thaïlandais(e)": "Thai", "Sénégalais(e)": "Senegalese", "Géorgien(ne)": "Georgian",
    "Arménien(ne)": "Armenian", "Vénézuélien(ne)": "Venezuelan", "Srilankais(e)": "Sri Lankan",
    "Ivoirien(ne)": "Ivorian", "Chilien(ne)": "Chilean", "Koweïtien(ne)": "Kuwaiti", "Monténégrin(e)": "Montenegrin",
    "Jordanien(ne)": "Jordanian", "Vietnamien(ne)": "Vietnamese", "Dominiquais(e)": "Dominican (Dominica)",
    "Camerounais(e)": "Cameroonian", "Syrien(ne)": "Syrian", "Antiguayen(ne)": "Antiguan and Barbudan",
    "Sud-Coréen(ne)": "South Korean", "Apatride": "Stateless", "Péruvien(ne)": "Peruvian",
    "Équatorien(ne)": "Ecuadorian", "Nigérian(e)": "Nigerian", "Uruguayen(ne)": "Uruguayan", "Albanais(e)": "Albanian",
    "Azerbaïdjanais(e)": "Azerbaijani", "Grenadien(ne)": "Grenadian", "Indonésien(ne)": "Indonesian",
    "Cubain(e)": "Cuban", "Libyen(ne)": "Libyan", "Malaisien(ne)": "Malaysian", "Irakien(ne)": "Iraqi",
    "Cap-Verdien(ne)": "Cape Verdean", "Gabonais(e)": "Gabonese", "Malgache": "Malagasy",
    "Dominicain(e)": "Dominican (Dominican Republic)", "Bosnien(ne)": "Bosnian", "Togolais(e)": "Togolese",
    "Saint-Lucien(ne)": "Saint Lucian", "Macédonien(ne)": "Macedonian", "Pakistanais(e)": "Pakistani",
    "Andorran(e)": "Andorran", "Bélizien(ne)/Béliztèque": "Belizean", "Ghanéen(ne)": "Ghanaian",
    "Guatémaltèque": "Guatemalan", "Émirien(ne)": "Emirati",
    "Congolais(e) (République démocratique du Congo)": "Congolese (Democratic Republic of the Congo)",
    "Tanzanien(ne)": "Tanzanian", "Congolais(e) (Congo)": "Congolese (Republic of the Congo)",
    "Seychellois(e)": "Seychellois", "Singapourien(ne)": "Singaporean", "Bahreïnien(ne)": "Bahraini",
    "Béninois(e)": "Beninese", "Paraguayen(ne)": "Paraguayan", "Ouzbèk(e)": "Uzbek", "Bahamien(ne)": "Bahamian",
    "Vanuatais(e)": "Ni-Vanuatu", "Hondurien(ne)": "Honduran", "Saint-Marinais(e)": "Sammarinese",
    "Bangladais(e)": "Bangladeshi", "Liechtensteinois(e)": "Liechtensteiner", "Salvadorien(ne)": "Salvadoran",
    "Burkinabé": "Burkinabe", "Costaricien(ne)": "Costa Rican", "Mongol(e)": "Mongolian", "Kosovar(e)": "Kosovar",
    "Sierra-Léonais(e)": "Sierra Leonean", "Haïtien(ne)": "Haitian", "Islandais(e)": "Icelandic",
    "Cambodgien(ne)": "Cambodian", "Fidjien(ne)": "Fijian", "Guinéen(ne)": "Guinean", "Guyanien(ne)": "Guyanese",
    "Jamaïcain(e)": "Jamaican", "Mozambicain(e)": "Mozambican", "Ougandais(e)": "Ugandan", "Panaméen(ne)": "Panamanian",
    "Somalien(ne)": "Somali", "Tadjik(e)": "Tajik", "Turkmène": "Turkmen", "Turkmèn(e)": "Turkmen",
    "Zimbabwéen(ne)": "Zimbabwean", "Angolais(e)": "Angolan", "Barbadien(ne)": "Barbadian",
    "Éthiopien(ne)": "Ethiopian", "Gambien(ne)": "Gambian", "Kényan(e)": "Kenyan",
}


def read(path: Path) -> tuple[int, list[tuple[str, object]]]:
    ws = openpyxl.load_workbook(path, data_only=True).active
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    m = TITLE.search(str(rows[0][0]))
    if not m:
        raise ValueError(f"unexpected title {rows[0][0]!r}")
    year = int(m.group(1))
    start = next(i for i, r in enumerate(rows) if str(r[1]).strip() == "Nombre de résidents") + 1
    out = []
    for r in rows[start:]:
        name, value = (str(r[0]).strip() if r[0] is not None else ""), r[1]
        if value is None:   # footnotes (unit, note, source)
            break
        out.append((name, value))
    return year, out


def transform() -> tuple[pd.DataFrame, dict, int, int]:
    year, items = read(RAW)
    published = {n: float(v) for n, v in items if v != SUPPRESSED}
    suppressed = [n for n, v in items if v == SUPPRESSED]
    bad = [n for n, v in published.items() if not v > 0]
    if bad or len(published) + len(suppressed) != len(items) or len(set(n for n, _ in items)) != len(items):
        raise ValueError(f"unexpected rows: {bad or items}")
    missing = sorted(set(published) - set(EN_LABELS))
    if missing:
        raise ValueError(f"no English label for {missing}")
    total = sum(published.values())
    df = pd.DataFrame([dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=year,
                            layer=LAYER, variable=VARIABLE, category=n, value=v, share=v / total, source_id=SOURCE_ID)
                       for n, v in published.items()], columns=schema.COLUMNS)
    labels = {VARIABLE: {n: EN_LABELS[n] for n in published}}
    return schema.coerce(df), labels, year, len(suppressed)


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_imsee_monaco.py first")
        return 1
    df, labels, year, n_suppressed = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Monaco {year}: {len(df)} nationalities with figures, {n_suppressed} listed as <10; "
          f"sum of figures {df['value'].sum():.1f}")
    print(f"Saved: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
