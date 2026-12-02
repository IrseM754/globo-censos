r"""Download older INSEE population census tables on nationality and immigration (France), for the timeline (Q84).

The newest figures are the census RP 2023 (download_insee_rp2023.py, source france/insee_rp2023). This script fetches
the same variables for the census reference years 2008, 2013 and 2018 from INSEE's "bases tableaux détaillés"
("Nationalité et immigration en <year>", France hors Mayotte):

  TD_NAT1_V2_<year>    whole population by sex, age and nationality in 13 groups (NAT13: French by birth / by
                       acquisition + 11 foreign groups); departments, regions, France (CSV re-edition 2026)
  TD_NAT1_V3_<year>    same, nationality in 48 groups (NATE49_B); departments of 500 000 inhabitants or more
  TD_IMG1B_V1_<year>   IMMIGRANTS ONLY by sex, age and country of birth in 11 groups (PNAI12_A)
  TD_IMG1B_V2_<year>   IMMIGRANTS ONLY by country of birth in 47 groups (PNAI48_A); departments of 500 000+
  BTT_TD_NAT1_<year>   every commune: French / foreign (INATC) by sex and age
  BTT_TD_IMG1A_<year>  every commune: immigrant / non-immigrant (IMMI) by sex and age (gives the non-immigrants)

These are the same INSEE tables (same code lists) as the RP 2023 datasets used for france/insee_rp2023. Values are
weighted census estimates (non-integer). Each year is published in the geography of its own release (stated on
each page): 2008 -> communes of 1 January 2010, 2013 -> 1 January 2015, 2018 -> 1 January 2021. INSEE publishes no
re-edition of these tables in today's geography (the "séries historiques" only carry total population), so the
transform keeps departments (unchanged since 1976) and only the communes untouched by any change up to LAU 2024.
The HTML pages are saved too: they hold the code lists of the commune files (BTT) and the geography statement.

Licence: Licence Ouverte / Open Licence 2.0 (Etalab). Every file is < 50 MB: all are versioned.

Writes  data/raw/france/insee_rp_timeline/<year>/*.zip, *.html + SOURCE.md
Usage:  .venv\Scripts\python.exe pipeline/download_insee_rp_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.insee.fr/fr/statistiques"
RAW = schema.RAW_DIR / "france" / "insee_rp_timeline"
UA = {"User-Agent": "Mozilla/5.0 (data pipeline)"}
# year -> (summary page, nationality page, immigration page, geography date stated on the summary page)
PAGES = {
    2008: ("2403497", "2119925", "2119920", "1 January 2010"),
    2013: ("2044955", "2044953", "2044951", "1 January 2015"),
    2018: ("5395920", "5395867", "5395871", "1 January 2021"),
}
NAT_FILES = ("TD_NAT1_V2", "TD_NAT1_V3", "BTT_TD_NAT1")
IMMI_FILES = ("TD_IMG1B_V1", "TD_IMG1B_V2", "BTT_TD_IMG1A")

SOURCE_MD = """# INSEE — Recensement de la population 2008, 2013 and 2018: nationality and immigration (timeline)

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), «Bases tableaux détaillés»
  «Nationalité et immigration en <year>», France hors Mayotte. Files: `{base}/fichier/<page id>/<file>`.
- **Pages**:
{pages}
- **Download date**: {downloaded}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Recensement de la population 2008, 2013,
  2018, exploitation principale.
- **Reference years**: 1 January 2008, 2013 and 2018 (each census = the five annual surveys centred on that year;
  weighted estimates, not integers). Geography: the one stated on each page (communes of 1 January 2010, 2015 and
  2021 respectively); departments are unchanged.
- **Tables** (same code lists every year, `meta_*.csv` inside each zip):
  - `TD_NAT1_V2` (NAT13): whole population by current nationality, 13 groups; France (FE), metropolitan
    departments and regions (the overseas departments are only in the France total).
  - `TD_NAT1_V3` (NATE49_B): same, 48 groups; departments of 500 000 inhabitants or more.
  - `TD_IMG1B_V1` (PNAI12_A) / `TD_IMG1B_V2` (PNAI48_A): **immigrants only** (born abroad as foreigners, INSEE
    definition) by country of birth, 11 / 47 groups, same territories.
  - `BTT_TD_NAT1` (INATC: 1 Français, 2 Étrangers) and `BTT_TD_IMG1A` (IMMI: 1 immigrés, 2 non immigrés): every
    commune and municipal arrondissement, by sex and age; code lists on the nationality / immigration pages
    (saved as `page_<id>.html`).
- **Files** (SHA-256):
{files}
- **Versioned**: all (every file < 50 MB).
- **Reproduce**: `pipeline/download_insee_rp_timeline.py`; transform: `pipeline/transform_insee_rp_timeline.py`.
"""


def fetch(url: str, dest: Path) -> tuple[int, str]:
    with requests.get(url, timeout=600, headers=UA, stream=True) as r:
        r.raise_for_status()
        h = hashlib.sha256()
        size = 0
        tmp = dest.with_suffix(dest.suffix + ".part")
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                h.update(chunk)
                size += len(chunk)
        tmp.replace(dest)
    if size < 1000:
        raise RuntimeError(f"{url}: suspiciously small download ({size} bytes)")
    return size, h.hexdigest()


def main() -> int:
    pages, files = [], []
    for year, (summary, nat, immi, geo) in PAGES.items():
        d = RAW / str(year)
        d.mkdir(parents=True, exist_ok=True)
        pages.append(f"  - {year}: {BASE}/{summary} (summary; geography of {geo}), {BASE}/{nat}?sommaire={summary} "
                     f"(nationality), {BASE}/{immi}?sommaire={summary} (immigration)")
        for page, url in ((summary, f"{BASE}/{summary}"), (nat, f"{BASE}/{nat}?sommaire={summary}"),
                          (immi, f"{BASE}/{immi}?sommaire={summary}")):
            name = f"page_{page}.html"
            size, sha = fetch(url, d / name)
            files.append(f"  - `{year}/{name}` — {url} ({size} bytes, {sha})")
        for page, stems in ((nat, NAT_FILES), (immi, IMMI_FILES)):
            for stem in stems:
                name = f"{stem}_{year}.zip"
                url = f"{BASE}/fichier/{page}/{name}"
                size, sha = fetch(url, d / name)
                files.append(f"  - `{year}/{name}` — {url} ({size} bytes, {sha})")
                print(f"{year}/{name}: {size} bytes")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(base=BASE, pages="\n".join(pages), files="\n".join(files),
                                                    downloaded=dt.date.today().isoformat()), encoding="utf-8")
    print(f"wrote {RAW / 'SOURCE.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
