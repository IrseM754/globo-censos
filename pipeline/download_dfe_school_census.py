r"""Download the ethnicity and first language of pupils by local authority from the Department for Education's
spring school census for England ("Schools, pupils and their characteristics", Explore Education Statistics).

QUESTIONS.md Q83 (user, 2026-11-30): yes to the school census as a "pupils only" variant of the UK ethnicity and
language modes. It is official, yearly and newer than the 2021 census: the 2025/26 edition (published 4 June
2026) counts the pupils on roll on the January 2026 census day.

Data file "Pupil characteristics - number of pupils by ethnicity and language" (spc_pupils_ethnicity_and_language
.csv, 2015/16 to 2025/26, ~60 MB). Pupils in state-funded nursery, primary, secondary, special and alternative
provision schools and non-maintained special schools; independent and hospital schools are not included (their
census has no pupil characteristics). Filters: ethnicity_minor (19 published groups + "Unclassified" + "Total"),
language (first language known or believed to be English / other than English / unclassified + "Total"),
phase_type_grouping (school type + "Total"). Headcounts, no suppression applied (data guidance).

How: the content API of Explore Education Statistics lists the data files of the publication's latest release
(`data-set-files?publicationId=...&latestOnly=true`); the file is fetched as the release's zip download
(`releases/<release id>/files?fileIds=<file id>`; the plain file URL answers with an empty body). Only the rows
of the newest academic year at local-authority, regional and national level are kept (the full file is not versioned).

Writes:
  data/raw/uk/dfe_spc/spc_pupils_ethnicity_and_language_<year>.csv   (extract, Open Government Licence v3.0)
  data/raw/uk/dfe_spc/data-guidance.txt                               (as published in the zip)
  data/raw/uk/dfe_spc/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_dfe_school_census.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://content.explore-education-statistics.service.gov.uk/api"
PUBLICATION_ID = "a91d9e05-be82-474c-85ae-4913158406d0"   # Schools, pupils and their characteristics
PUBLICATION_URL = "https://explore-education-statistics.service.gov.uk/find-statistics/school-pupils-and-their-characteristics"
TITLE = "Pupil characteristics - number of pupils by ethnicity and language"
FILENAME = "spc_pupils_ethnicity_and_language.csv"
RAW = schema.RAW_DIR / "uk" / "dfe_spc"
LEVELS = {"Local authority", "Regional", "National"}

SOURCE_MD = """# Department for Education, school census (England): pupils by ethnicity and first language

- **Publication**: Schools, pupils and their characteristics, {release} ({publication_url}/{release_slug}),
  published {published}. Accredited official statistics.
- **Data file**: "{title}" (`{filename}`, file id `{file_id}`), fetched as the release zip
  {zip_url}
  (zip: {zip_size} bytes, SHA-256 {zip_sha}).
- **Download date**: {today}
- **Licence**: Open Government Licence v3.0 (stated in the data guidance); source: Department for Education.
- **Reference date**: spring school census day, January {year} (academic year {period}).
- **Coverage**: pupils in state-funded nursery, primary, secondary, special and alternative provision schools and
  non-maintained special schools in England. Independent and hospital schools are **not** included (their census
  has no pupil characteristics). Pupils of all ages on roll (since 2017/18).
- **Geography**: `new_la_code` = upper-tier local authorities (unitary authorities, metropolitan districts, London
  boroughs and the 21 two-tier counties, E10...). Counties are not areas of the UKLAD2023 geometry (their districts
  are): the transform leaves them out, never spreading a county figure over its districts.
- **Kept** (extract): academic year {period}, geographic levels Local authority, Regional and National, all school types
  ("Total" and each phase), every ethnicity x first language row. Headcounts and percentages as published; no
  suppression applied by DfE ("x" not applicable, "z" unknown).
- **Files**:
  - `{extract}` ({extract_size} bytes, SHA-256 {extract_sha})
  - `data-guidance.txt` (as in the zip)
- **Reproduce**: `pipeline/download_dfe_school_census.py`; transform: `pipeline/transform_dfe_school_census.py`.
"""


def latest_file(session: requests.Session) -> dict:
    r = session.get(f"{API}/data-set-files", params={"publicationId": PUBLICATION_ID, "latestOnly": "true",
                                                    "pageSize": 40}, timeout=60)
    r.raise_for_status()
    hits = [x for x in r.json()["results"] if x["title"].strip() == TITLE and x["filename"] == FILENAME]
    if len(hits) != 1:
        raise RuntimeError(f"expected one '{TITLE}' file in the latest release, found {len(hits)}")
    return hits[0]


def main() -> int:
    session = requests.Session()
    session.headers["User-Agent"] = "globo-censos data pipeline"
    meta = latest_file(session)
    release = meta["release"]
    zip_url = f"{API}/releases/{release['id']}/files?fileIds={meta['fileId']}"
    r = session.get(zip_url, timeout=600)
    r.raise_for_status()
    blob = r.content
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        data_name = next(n for n in names if n.endswith("/" + FILENAME))
        guidance = z.read(next(n for n in names if n.endswith("data-guidance.txt")))
        with z.open(data_name) as f:
            d = pd.read_csv(f, dtype=str, encoding="utf-8-sig")
    period = d["time_period"].max()                      # "202526"
    d = d[(d["time_period"] == period) & d["geographic_level"].isin(LEVELS)]
    if d.empty:
        raise RuntimeError("no local-authority rows in the newest academic year")
    year = int(period[:4]) + 1                           # census day in January of the second calendar year
    RAW.mkdir(parents=True, exist_ok=True)
    extract = RAW / f"spc_pupils_ethnicity_and_language_{year}.csv"
    d.to_csv(extract, index=False, lineterminator="\n")
    (RAW / "data-guidance.txt").write_bytes(guidance)
    ext = extract.read_bytes()
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        release=release["title"], release_slug=release["slug"], publication_url=PUBLICATION_URL,
        published=meta["published"][:10], title=TITLE, filename=FILENAME, file_id=meta["fileId"], zip_url=zip_url,
        zip_size=len(blob), zip_sha=hashlib.sha256(blob).hexdigest(), today=dt.date.today().isoformat(), year=year,
        period=f"{period[:4]}/{period[4:]}", extract=extract.name, extract_size=len(ext),
        extract_sha=hashlib.sha256(ext).hexdigest()), encoding="utf-8")
    print(extract, len(d), "rows;", d["new_la_code"].nunique(), "local authorities")
    return 0


if __name__ == "__main__":
    sys.exit(main())
