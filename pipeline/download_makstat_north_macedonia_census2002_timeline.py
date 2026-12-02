"""Download the 2002 Census of North Macedonia (State Statistical Office, SSO) for the timeline (QUESTIONS.md Q84).

What is published for 2002 and where (checked 2026-12-02):
- MakStat PxWeb, "Census of population 2002 by municipality" (Popisi/PopisNaNaselenie/PopisOpstini): table 03 =
  total population by ethnic affiliation for the Republic, the City of Skopje and the 84 municipalities of the 2004
  territorial organisation (the SSO's second edition of the 2002 census, Book XIII). English (`_ang`) and Macedonian
  (`_mk`) tables: metadata + JSON-stat 2 extract (every municipality, every category).
  No other 2002 ethno-cultural table is in PxWeb (mother tongue, religion and citizenship are not there).
- Census 2002 final-data books (PDF, bilingual Macedonian/English, https://www.stat.gov.mk/Publikacii/kniga<N>.pdf):
  Book X (ethnic affiliation, mother tongue and religion, by settlements of the 1996 territorial organisation, with
  the Republic row first) and Book IX (Table 13: ethnic affiliation and citizenship, by 1996 municipality, Republic
  row first). Each PDF is converted to text with `pdftotext -table -enc UTF-8` (Xpdf 4; Git for Windows ships it in
  /mingw64/bin), which keeps the table columns aligned. The Macedonian text uses the legacy MAC C fonts (Latin codes
  drawn as Cyrillic letters, e.g. "DR@AVEN" = ДРЖАВЕН); the transform decodes it.
- MakStat PxWeb population estimates based on the 2002 census (Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva)
  tables 174 (84 municipalities of 2004) and 124 (80 municipalities after the 2013 merger), total sex and age: NOT
  used as data, only to check that today's Kičevo is exactly the union of the 2004 municipalities Kičevo, Drugovo,
  Zajas, Oslomej and Vraneštica (transform).

Licence: no reuse licence found for SSO data (QUESTIONS.md Q15, as for the 2021 census): shown citing the SSO; the
raw files (*.json, *.pdf, *.txt) are NOT versioned; regenerate with this script. SHA-256 recorded in SOURCE.md.

Saves to data/raw/severna_makedonija/makstat_census2002_timeline/.

Usage: .venv\\Scripts\\python.exe pipeline/download_makstat_north_macedonia_census2002_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://makstat.stat.gov.mk/PXWeb/api/v1/{lang}/MakStat/"
OUT_DIR = schema.RAW_DIR / "severna_makedonija" / "makstat_census2002_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# saved name -> (language, path under API); every value of every variable is selected
ETHNICITY = {
    "eth2002.en": ("en", "Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_ang.px"),
    "eth2002.mk": ("mk", "Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_mk.px"),
}
# saved name -> path (English); every municipality and year, sex and age fixed to their first value (total)
ESTIMATES = {
    "est_ops84": "Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/174_Popis_Ops84_NasPolStar3006_eng.px",
    "est_ops80": "Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/124_Popis_Ops80_NasPolStar3006_eng.px",
}
ALL_VALUES = ("Municipality", "Year")
BOOKS = {"knigaX": "https://www.stat.gov.mk/Publikacii/knigaX.pdf",
         "knigaIX": "https://www.stat.gov.mk/Publikacii/knigaIX.pdf"}

SOURCE_MD = """# SSO — Census of Population, Households and Dwellings in the Republic of Macedonia, 2002 (timeline)

- **Publisher**: State Statistical Office of the Republic of North Macedonia (SSO; then "of the Republic of Macedonia").
- **Reference date**: 31 October 2002, 24:00 (census moment); reference year 2002.
- **Download date**: {date}
- **Licence**: no reuse licence found (as for the 2021 census, QUESTIONS.md Q15): shown citing the SSO ("Census of
  Population, Households and Dwellings in the Republic of Macedonia, 2002"); **raw files not versioned**
  (`*.json`, `*.pdf`, `*.txt`); regenerate with `pipeline/download_makstat_north_macedonia_census2002_timeline.py`.
- **Sources**:
  - MakStat PxWeb {api} (`en`/`mk`), "Census of population 2002 by municipality", table 03 "Total population according
    the ethnic affiliation, Census 2002": Republic, City of Skopje and the 84 municipalities of the 2004 territorial
    organisation (second edition of the census, Book XIII). `<name>.meta.json` = metadata, `<name>.json` = JSON-stat 2
    extract with every item.
  - Census 2002 final data, Book X "Total population according to the ethnic affiliation, mother tongue and religion"
    (by settlements, 1996 territorial organisation) and Book IX "Total population in the country according to the
    migrational, vital and ethnic characteristics" (Table 13: ethnic affiliation and citizenship, by municipality of
    1996): bilingual PDFs, converted with `pdftotext -table -enc UTF-8` ({tool}). Only the Republic rows are used.
  - MakStat PxWeb population estimates based on the 2002 census, tables 174 (84 municipalities) and 124 (80
    municipalities, territorial division after 2013), total sex and age: only used to check that today's Kičevo is the
    union of the 2004 municipalities Kičevo, Drugovo, Zajas, Oslomej and Vraneštica; no figure is taken from them.
- **Files** (not versioned):
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_makstat_north_macedonia_census2002_timeline.py`.
"""


def call(method: str, url: str, **kw) -> requests.Response:
    """PxWeb allows ~10 calls per 10 s: pace calls and retry on 429."""
    for attempt in range(5):
        time.sleep(1.5)
        r = requests.request(method, url, headers=HEADERS, timeout=300, **kw)
        if r.status_code != 429:
            r.raise_for_status()
            return r
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    print(path.name, len(content), "bytes")


def query(meta: dict, all_codes: tuple[str, ...] | None) -> dict:
    """JSON-stat 2 query: every value of the variables in `all_codes` (all of them if None), else the first one."""
    q = [{"code": v["code"], "selection": {"filter": "item", "values": (
        v["values"] if all_codes is None or v["code"] in all_codes else v["values"][:1])}}
         for v in meta["variables"]]
    return {"query": q, "response": {"format": "json-stat2"}}


def pxweb(name: str, url: str, all_codes: tuple[str, ...] | None, lines: list[str]) -> None:
    r = call("GET", url)
    save(OUT_DIR / f"{name}.meta.json", r.content, lines, url)
    meta = json.loads(r.content.decode("utf-8-sig"))
    r = call("POST", url, json=query(meta, all_codes))
    save(OUT_DIR / f"{name}.json", r.content, lines, url + " (POST, json-stat2)")


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for name, (lang, path) in ETHNICITY.items():
        pxweb(name, API.format(lang=lang) + path, None, lines)
    for name, path in ESTIMATES.items():
        pxweb(name, API.format(lang="en") + path, ALL_VALUES, lines)
    for name, url in BOOKS.items():
        r = call("GET", url)
        if not r.content.startswith(b"%PDF"):
            raise ValueError(f"{url} did not return a PDF")
        pdf = OUT_DIR / f"{name}.pdf"
        save(pdf, r.content, lines, url)
        subprocess.run([tool, "-table", "-enc", "UTF-8", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|mk}"), date=dt.date.today().isoformat(), tool=tool_version,
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
