r"""Download Spain's municipal register (INE, Padrón municipal) series since 1998 by nationality and country of birth,
for the first step of the timeline (QUESTIONS.md Q125: the last official figures up to 2000).

INEbase, "Estadística del Padrón continuo. Principales series de población desde 1998", section "Comunidades
autónomas y provincias" (PC-Axis files, Spanish and English editions):
  04004  population (Spaniards / foreigners) by community and province, sex and year
  04005  foreign population by nationality, community and province, sex and year
  04006  population (Spaniards / foreigners) by country of birth, community and province, sex and year
Each file holds every year 1998-2022 (1 January); the transform uses 1 January 2000. The files are saved gzipped
(byte-identical content; they are 3-10 MB of text each).

Usage:  .venv\Scripts\python.exe pipeline/download_ine_spain_padron2000_timeline.py
Writes data/raw/espana/ine_padron2000_timeline/<table>_<es|en>.px.gz + SOURCE.md.
"""
from __future__ import annotations

import gzip
import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_ine_spain_censo2001_timeline import HEADERS, ca_bundle  # noqa: E402  (FNMT intermediate, verified TLS)

OUT = schema.RAW_DIR / "espana" / "ine_padron2000_timeline"
URL = "https://www.ine.es/jaxi/files/_px/{lang}/px/t20/e245/p08/{folder}/{table}.px"
TABLES = ("04004", "04005", "04006")
EDITIONS = (("es", "l0"), ("en", "l1"))

SOURCE_MD = """# INE (Spain) — Padrón municipal, main series since 1998: nationality and country of birth (timeline, 1 Jan 2000)

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **Statistic**: Estadística del Padrón continuo (municipal register), "Principales series de población desde 1998",
  section "Comunidades autónomas y provincias" (INEbase).
- **Tables** (PC-Axis; `_es` = Spanish edition, labels kept as published; `_en` = INE's English edition, labels only):
  - 04004: population and year-on-year change (Spaniards / foreigners) by community and province, sex and year
  - 04005: foreign population by nationality, community and province, sex and year
  - 04006: population (Spaniards / foreigners) by country of birth, community and province, sex and year
- **URLs**: {urls}
- **Reference date used**: 1 January 2000 (the files hold every 1 January from 1998 to 2022).
- **Download date**: {today}
- **Licence / reuse**: INE open data, free reuse citing INE as the source (https://www.ine.es/dyngs/AYU/index.htm?cid=1304).
- **Storage**: saved gzipped (`.px.gz`); the SHA-256 below is of the PC-Axis file as served.
- **Not available**: country detail by municipality for 2000 (the 2000 municipal tables give only continents and
  EU countries); municipalities are not used.
- **Use**: first step of the timeline (QUESTIONS.md Q125).
- **Reproduce**: `pipeline/download_ine_spain_padron2000_timeline.py`, then
  `pipeline/transform_ine_spain_padron2000_timeline.py`.
- **Files** (SHA-256 of the uncompressed file):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(HEADERS)
    s.verify = ca_bundle()
    files, urls = [], []
    for table in TABLES:
        for lang, folder in EDITIONS:
            url = URL.format(lang=lang, folder=folder, table=table)
            r = s.get(url, timeout=600)
            r.raise_for_status()
            if not (r.content.startswith(b"AXIS-VERSION") and b"DATA=" in r.content):
                raise RuntimeError(f"{url}: not a PC-Axis file")
            path = OUT / f"{table}_{lang}.px.gz"
            with gzip.GzipFile(path, "wb", mtime=0) as f:
                f.write(r.content)
            files.append(f"  - `{path.name}` — {len(r.content)} bytes, {hashlib.sha256(r.content).hexdigest()}")
            urls.append(url)
            print(path.name, len(r.content), "->", path.stat().st_size)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(urls=", ".join(urls), today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
