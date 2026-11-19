"""Download the Czech 2021 census open data on nationality, mother tongue and religious belief (ČSÚ, no key).

The CSV files (and their CSVW JSON schemas) of the product "Výsledky sčítání 2021 - otevřená data" are saved
as-is to data/raw/cesko/czso_census2021/ with a SOURCE.md. Licence CC BY 4.0, but the CSVs are large
(~170 MB), so they are not versioned (.gitignore); their SHA-256 is recorded in SOURCE.md.

Usage: python download_czso_czechia.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://csu.gov.cz/produkty/vysledky-scitani-2021-otevrena-data"
LICENCE = "https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu"
BASE = "https://csu.gov.cz/docs/107508/"
FILES = {
    "sldb2021_narodnost.csv": "8c121222-8d78-85ed-95d8-dc86246c5ba0/sldb2021_narodnost.csv?version=1.0",
    "sldb2021_narodnost-metadata.json":
        "285b4b02-b8e0-9ea3-e754-1b3c4e171cd2/sldb2021_narodnost-metadata.json?version=1.0",
    "sldb2021_jazyk1.csv": "87997b45-9487-ccd0-980c-1b879f337058/sldb2021_jazyk1.csv?version=1.0",
    "sldb2021_jazyk1-metadata.json": "b8402eee-dc9b-c61b-b9c4-306b4cc6bc6d/sldb2021_jazyk1-metadata.json?version=1.0",
    "sldb2021_vira.csv": "4250766c-69e6-3845-0eb4-580f7a692558/sldb2021_vira.csv?version=2.0",
    "sldb2021_vira-metadata.json": "1fa30e44-fccb-f0f4-4e74-8d7f5efe8541/sldb2021_vira-metadata.json?version=1.0",
}
OUT_DIR = schema.RAW_DIR / "cesko" / "czso_census2021"

SOURCE_MD = """# ČSÚ — Census 2021 open data: nationality, mother tongue, religious belief (Czech Statistical Office)

- **Page**: {page} (product 170359-23 "Výsledky sčítání 2021 - otevřená data"; links "Obyvatelstvo podle
  národnosti", "Obyvatelstvo podle mateřského jazyka – s jedním mateřským jazykem", "Obyvatelstvo podle
  náboženské víry", data and schema).
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: CC BY 4.0 ({licence}): cite the Czech Statistical Office and the licence; modified or derived
  figures must be marked as such (shares computed here are derived). Raw CSVs **not versioned** because of their
  size (~170 MB); regenerate with the script.
- **Reference year**: 2021 (census reference moment 26 March 2021; population with usual residence,
  indicator 3162 "Počet obyvatel s obvyklým pobytem").
- **Layout** (long CSV, one row per value): `hodnota` value, `<var>_cis`/`<var>_kod`/`<var>_txt` category
  (empty = total), `uzemi_cis`/`uzemi_kod`/`uzemi_txt` territory. Territory code lists used: 97 state,
  99 cohesion region (= NUTS2), 100 kraj (= NUTS3), 43 obec (municipality = GISCO LAU `CZ_<code>`).
  Not used: 101 okres, 65 ORP, 72 Prague administrative districts, 44 city districts.
  - `sldb2021_narodnost.csv`: nationality; "<X> celkem" counts every person who declared X alone or together with a
    second nationality (multiple response), all 79 categories in every territory; persons who did not declare a
    nationality (voluntary question) are not in this file.
  - `sldb2021_jazyk1.csv`: mother tongue, persons with ONE mother tongue by language, "Osoby se dvěma mateřskými
    jazyky" (persons with two mother tongues) and "Nezjištěno" (not ascertained). The country, cohesion regions
    and kraje list every category (exact partition); municipalities only a selection of languages, and not the
    persons with two mother tongues.
  - `sldb2021_vira.csv`: religious belief, one answer per person, exact partition in every territory
    (including "Bez náboženské víry", believers not affiliated to a church and "Neuvedeno" = not stated).
- **Files** (not versioned):
{files}
- Transform: `pipeline/transform_czso_czechia.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, path in FILES.items():
        url = BASE + path
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=600)
        r.raise_for_status()
        head = r.content[:200].lstrip(b"\xef\xbb\xbf")
        if not (head.startswith(b'"idhod"') or head.startswith(b"{")):
            raise ValueError(f"{url}: unexpected content {head[:60]!r}")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, urls="\n".join(urls), licence=LICENCE, date=dt.date.today().isoformat(),
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
