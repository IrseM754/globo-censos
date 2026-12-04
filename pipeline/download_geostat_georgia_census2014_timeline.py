"""Download Georgia 2014 General Population Census tables from the Geostat PxWeb API (National Statistics Office of
Georgia; no key).

Database "Database", folder "Population Census 2014 / Demographic And Social Characteristics", three tables by
region (the 9 regions, Tbilisi and the Autonomous Republic of Adjara; the census did not cover Abkhazia nor the
Tskhinvali region / South Ossetia):
  17  Total population by regions and ethnicity          (Regions x Urban/Rural x ethnicity)
  20  Population by region, by native languages and fluently speak Georgian language
                                                         (Regions x fluency in Georgian x native languages)
  22  Population by regions and religion                 (Regions x Urban/Rural x Religion)
and, from the folder "International Migration", two tables for the whole country:
  24  Population by country of birth, age and sex        (Country of Birth x Sex x Age)
  26  Population by citizenship country and age          (Citizenship x Sex x Age)

For each table: the metadata and a JSON-stat (v1) extract with every value of every dimension, in English (`en`)
and Georgian (`ka`). Cells of 10 or fewer persons are published as ".." / "..." (JSON-stat `status`). This PxWeb
answers a table only with a trailing slash after the table id and does not offer json-stat2.

Licence: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for any
purpose citing Geostat as the source, so the extracts (~100 KB) are versioned. Saved as-is to
data/raw/georgia/geostat_census2014_timeline/ with a SOURCE.md (SHA-256 recorded).

Usage: python download_geostat_georgia_census2014_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.parse
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://pc-axis.geostat.ge/PXWeb/api/v1/{lang}/Database/Population Census 2014/"
FOLDER = "Demographic And Social Characteristics/"
TABLES = {
    "17": "17_Total population by regions and ethnicity.px",
    "20": "20_Population_by_region,_by_native_languages_and_fluently_speak_Georgian....px",
    "22": "22_Population by regions and religion.px",
}
# folder "International Migration": whole country only (Country x Sex x Age)
MIGRATION_FOLDER = "International Migration/"
MIGRATION_TABLES = {
    "24": "24_Population by country of birth, age and sex.px",
    "26": "26_Population by citizenship country and age.px",
}
LANGS = ("en", "ka")
OUT_DIR = schema.RAW_DIR / "georgia" / "geostat_census2014_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
TERMS = "https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi"

SOURCE_MD = """# Geostat — 2014 General Population Census of Georgia: ethnicity, native language and religion by region; country of birth and citizenship

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **API**: Geostat PxWeb, {api} (database "Database", folder "Population Census 2014 / {folder}"); English (`en`)
  and Georgian (`ka`). Census page: https://www.geostat.ge/en/modules/categories/568/2014-general-population-census
- **Reference date**: 5 November 2014 (census day). Permanent population of the territory covered by the census:
  Abkhazia (Autonomous Republic of Abkhazia) and the Tskhinvali region (South Ossetia) were not enumerated.
- **Download date**: {date}
- **Licence**: Geostat terms of use ({terms}): Geostat allows downloading, using, adapting, modifying, creating
  derivative works of and sharing its statistical data for any purpose without prior permission; users should
  indicate Geostat as the source. Files versioned.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat extract with every
  value of every dimension):
{files}
- **Confidentiality**: cells of 10 or fewer persons are published as ".." or "..." (footnote value "… is less or
  equal to 10" of the Regions dimension; JSON-stat `status`). The transform shows the gap as an explicit residual
  "Not published (10 or fewer)" = published total − published categories (QUESTIONS.md Q16 = B).
- **Variables used** (transform: `pipeline/transform_geostat_georgia_census2014_timeline.py`, Urban/Rural = total and, in table 20,
  fluency in Georgian = total):
  - 17 ethnicity -> `ethnicity`
  - 20 native languages -> `mother_tongue`
  - 22 religion -> `religion`
  - 24 country of birth -> `country_of_birth` and 26 citizenship -> `citizenship_country` (folder "International
    Migration"; Sex = Both sexes, Age = Total; whole country only)
- **Geography**: the 9 regions (mkhare), the city of Tbilisi and the Autonomous Republic of Adjara, drawn on the
  OCHA COD-AB geometry of Geostat's administrative units (`data/raw/georgia/ocha_cod_ab/`, boundary version
  GEADM2019).
"""


def call(method: str, url: str, **kw) -> requests.Response:
    for attempt in range(4):
        try:
            r = requests.request(method, url, headers=HEADERS, timeout=120, **kw)
            if r.status_code == 429:
                raise requests.HTTPError("429 Too Many Requests")
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"  retry after {e}")
            time.sleep(10 * (attempt + 1))
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    tables = [(tid, FOLDER + name) for tid, name in TABLES.items()]
    tables += [(tid, MIGRATION_FOLDER + name) for tid, name in MIGRATION_TABLES.items()]
    for tid, name in tables:
        for lang in LANGS:
            url = urllib.parse.quote(API.format(lang=lang) + name, safe=":/") + "/"
            meta_raw = call("GET", url).content
            meta = json.loads(meta_raw.decode("utf-8-sig"))
            query = {"query": [{"code": v["code"], "selection": {"filter": "item", "values": v["values"]}}
                               for v in meta["variables"]],
                     "response": {"format": "json-stat"}}
            data_raw = call("POST", url, json=query).content
            json.loads(data_raw.decode("utf-8-sig"))  # must be valid JSON
            for path, content in ((OUT_DIR / f"{tid}.meta.{lang}.json", meta_raw),
                                  (OUT_DIR / f"{tid}.{lang}.json", data_raw)):
                path.write_bytes(content)
                sha = hashlib.sha256(content).hexdigest()
                lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
                print(path, len(content), "bytes")
            time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{lang}"), folder=FOLDER.rstrip("/"), date=dt.date.today().isoformat(),
                         terms=TERMS, files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
