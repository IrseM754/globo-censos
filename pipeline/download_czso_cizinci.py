"""Download Czechia's foreign residents by citizenship (ČSÚ open dataset 290038) and the ČSÚ country code list.

Newest official figures for Czechia's nationality (QUESTIONS.md Q55 answered by Q58): the yearly open dataset
  290038  Cizinci podle státního občanství, věku a pohlaví (foreigners by citizenship, age and sex)
of the Czech Statistical Office (ČSÚ), stock at 31 December, from the Ministry of the Interior's foreign police
statistics: foreigners with temporary, long-term or permanent residence, long-term visas or temporary protection
(asylum holders excluded), for the 77 okresy and Czechia. FOREIGN RESIDENTS ONLY: Czech citizens are not in it.

The newest edition is found in ČSÚ's local open data catalogue (LKOD): the dataset with id 290038r<NN> of the
latest year. The country code list 3228 (citizenship, CZ and EN editions) comes from ČSÚ's classification system
(iSMS), joined on the code in the dataset (`stobcan_kod`).

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_cizinci.py
Writes data/raw/cesko/czso_cizinci/290038-<NN>data<year>.zip, <schema>.json, cis3228_{cs,en}.csv + SOURCE.md.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "cesko" / "czso_cizinci"
CATALOGUE = "https://vdb.czso.cz/pll/eweb/lkod_ld.seznam"
DATASET = "https://vdb.czso.cz/pll/eweb/lkod_ld.datova_sada?nazev={name}"
CODELIST = ("https://apl2.czso.cz/iSMS/do_cis_export?kodcis=3228&typdat=0&cisvaz=&datpohl=&cisjaz={lang}"
            "&format=2&separator=%2C")
LANGS = {"cs": 203, "en": 8260}
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# ČSÚ — Foreigners by citizenship, age and sex (open dataset 290038), 31 December {year}

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), aggregated from the statistics of the
  Directorate of the Alien Police Service, Ministry of the Interior.
- **Dataset**: {title} (id `{dsid}`, catalogue record {iri}, modified {modified});
  documentation {doc}.
- **URLs**:
  - data: {data_url}
  - schema: {schema_url}
  - country code list 3228 (ČSÚ classification system iSMS), Czech and English editions:
    {codelist}
- **Selection**: the whole dataset as published (Czechia and the 77 okresy, each okres with its kraj; every
  citizenship incl. stateless; totals and breakdowns by sex and five-year age group).
- **Universe**: FOREIGN RESIDENTS ONLY — persons who are not Czech citizens (EU citizens included) with temporary,
  long-term or permanent residence, a long-term visa or temporary protection; asylum holders are not included.
  Czech citizens are not in this dataset.
- **Download date**: {today}
- **Reference date**: 31 December {year} (stock).
- **Licence / terms of use** (catalogue record): no copyrighted work, not a database protected by copyright or by
  the sui generis right, no personal data (data.gov.cz terms "neobsahuje autorská díla", "není autorskoprávně
  chráněnou databází", "není chráněna zvláštním právem pořizovatele databáze") → free reuse; source cited as ČSÚ.
  Raw files versioned.
- **Files** (SHA-256):
{files}
- Transform: `pipeline/transform_czso_cizinci.py` (English names: the Eurostat CITIZEN code list saved with
  `data/raw/deutschland/destatis_azr2025/`, by the ISO code of the ČSÚ code list; else the ČSÚ English edition).
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.content


def newest() -> dict:
    """Catalogue row of the newest yearly edition of 290038."""
    rows = list(csv.DictReader(io.StringIO(get(CATALOGUE).decode("utf-8"))))
    eds = [r for r in rows if re.fullmatch(r"290038r\d+", r["dataset_id"])]
    if not eds:
        raise RuntimeError("290038 not in the ČSÚ catalogue")
    return max(eds, key=lambda r: r["end"])


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    row = newest()
    name = row["dataset_iri"].split("nazev=", 1)[1]
    ds = json.loads(get(DATASET.format(name=name)).decode("utf-8"))
    (dist,) = ds["distribuce"]
    data_url, schema_url = dist["soubor_ke_stažení"], dist["schéma"]
    year = ds["časové_pokrytí"]["konec"][:4]
    files = []
    for url in (data_url, schema_url):
        path = OUT / url.rsplit("/", 1)[1]
        path.write_bytes(get(url))
        files.append(path)
    for lang, code in LANGS.items():
        path = OUT / f"cis3228_{lang}.csv"
        path.write_bytes(get(CODELIST.format(lang=code)))
        files.append(path)
    # drop older editions of the data file
    for old in OUT.glob("290038-*data*.zip"):
        if old not in files:
            old.unlink()
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=year, title=row["title"], dsid=row["dataset_id"], iri=row["dataset_iri"],
                         modified=row["modified"], doc=row["page"], data_url=data_url, schema_url=schema_url,
                         codelist=CODELIST.format(lang="203|8260"), today=date.today().isoformat(),
                         files="\n".join(f"  - `{p.name}` — {hashlib.sha256(p.read_bytes()).hexdigest()}"
                                         for p in files)),
        encoding="utf-8")
    print(f"{row['dataset_id']}: {year}, {data_url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
