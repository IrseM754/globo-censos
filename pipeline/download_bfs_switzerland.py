"""Download Switzerland's population register statistics (STATPOP) of the Federal Statistical Office (FSO/BFS):
permanent resident population by commune, citizenship (country) and place of birth (Switzerland / abroad), from
the FSO PxWeb API (no key), plus the official list of commune mutations (FSO historicised commune register) needed
to match the communes of the table (state of the latest reference year) to the GISCO LAU 2024 communes.

Saved as-is to data/raw/switzerland/bfs_statpop/ with a SOURCE.md (SHA-256 recorded). Raw files are NOT versioned:
the FSO publishes its data tables under its terms of use (code OPEN-BY, "Open use. Must provide the source"), but no
terms are stated for this PxWeb table itself, so the raw files are kept local (regenerate with this script).

Usage: python download_bfs_switzerland.py [--resume]   (--resume keeps valid extracts of an interrupted run)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://www.pxweb.bfs.admin.ch/api/v1/{lang}/{table}/{table}.px"
TABLE = "px-x-0102010000_104"
YEAR = "2025"
MUTATIONS = ("https://www.agvchapp.bfs.admin.ch/api/communes/mutations?startPeriod=01-01-2024"
             "&endPeriod=31-12-{year}&includeTerritoryExchange=true")
OUT_DIR = schema.RAW_DIR / "switzerland" / "bfs_statpop"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# Dimension codes of the table (German, as in its metadata).
DIM_YEAR, DIM_REGION, DIM_POPTYPE, DIM_BIRTH, DIM_CITIZEN = (
    "Jahr", "Kanton (-) / Bezirk (>>) / Gemeinde (......)", "Bevölkerungstyp", "Geburtsort", "Staatsangehörigkeit")
TOTAL = "-99999"
MAX_CELLS = 80_000
PAUSE = 10  # seconds between extracts
PERMANENT = "1"
# extract name -> (dimension with every value, dimension fixed to its total)
EXTRACTS = {"citizenship": (DIM_CITIZEN, DIM_BIRTH), "birthplace": (DIM_BIRTH, DIM_CITIZEN)}

SOURCE_MD = """# FSO — Population and Households Statistics (STATPOP): permanent resident population by commune, citizenship and place of birth (Federal Statistical Office, Switzerland)

- **API**: FSO PxWeb, {api} (table `{table}`, "Permanent and non permanent resident population by Year, Canton (-) /
  District (>>) / Commune (......), Population type, Place of birth and Citizenship"); English (`en`) labels, German
  (`de`) metadata kept for the original category names.
- **Commune mutations**: {mutations} (FSO historicised commune register, CSV).
- **Download date**: {date}
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb table itself states no terms. Source to cite: Federal Statistical
  Office (FSO), Population and Households Statistics (STATPOP). Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland.py`).
- **Reference year**: {year} (permanent resident population on 31 December {year}; register-based, not a sample).
- **Extracts** (JSON-stat 2, year = {year}, population type = permanent resident population, every
  canton/district/commune, split into chunks of regions because the API refuses extracts above ~100 000 cells):
  - `citizenship.partNN.json`: every citizenship (203 values: Switzerland, each country, stateless, "not attributable
    according to current borders", "no indication"), place of birth = total.
  - `birthplace.partNN.json`: place of birth (In Switzerland / Abroad), citizenship = total.
- **Geography**: the region dimension mixes Switzerland (`8100`), cantons (two-letter code), districts (`>>`) and
  communes (`......<FSO number>`), in the commune state of the latest year in the table. GISCO LAU 2024 uses
  `CH_CH<FSO number zero-padded to 4>`; communes changed by mutations since 1 January 2024 (`mutations.csv`) do not
  match their LAU 2024 polygon; they are mapped on derived polygons (dissolved LAU 2024 communes of each mutation,
  boundary version CHMERGE2025, `pipeline/transform_boundaries_switzerland_mergers.py`).
- **Files**:
{files}
- Transform: `pipeline/transform_bfs_switzerland.py`.
"""


def save(name: str, content: bytes, files: list[str]) -> None:
    (OUT_DIR / name).write_bytes(content)
    files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    print(name, len(content), "bytes")


def valid_extract(content: bytes, expected: int, chunk: list[str]) -> bool:
    try:
        js = json.loads(content)
    except ValueError:
        return False
    return (js.get("class") == "dataset" and len(js["value"]) == expected
            and list(js["dimension"][DIM_REGION]["category"]["index"]) == chunk)


def post(url: str, body: bytes) -> bytes:
    """POST with retries: the API answers HTTP 429 when queried too often."""
    for attempt in range(4):
        r = requests.post(url, headers=HEADERS, timeout=900, data=body)
        if r.status_code == 429 and attempt < 3:
            time.sleep(60 * 2 ** attempt)
            continue
        r.raise_for_status()
        return r.content
    raise RuntimeError("unreachable")


def main() -> int:
    resume = "--resume" in sys.argv[1:]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files: list[str] = []
    meta = {}
    for lang in ("en", "de"):
        r = requests.get(API.format(lang=lang, table=TABLE), headers=HEADERS, timeout=300)
        r.raise_for_status()
        meta[lang] = r.json()
        save(f"{TABLE}.meta.{lang}.json", r.content, files)
        time.sleep(1)
    dims = {v["code"]: v for v in meta["en"]["variables"]}
    if set(dims) != {DIM_YEAR, DIM_REGION, DIM_POPTYPE, DIM_BIRTH, DIM_CITIZEN} or YEAR not in dims[DIM_YEAR]["values"]:
        raise ValueError(f"unexpected table layout: {list(dims)}")
    regions = dims[DIM_REGION]["values"]
    for name, (full_dim, total_dim) in EXTRACTS.items():
        # The API refuses (HTTP 403) extracts above ~100 000 cells: split the regions into chunks.
        step = max(1, MAX_CELLS // len(dims[full_dim]["values"]))
        for part, start in enumerate(range(0, len(regions), step), 1):
            chunk = regions[start:start + step]
            query = [
                {"code": DIM_YEAR, "selection": {"filter": "item", "values": [YEAR]}},
                {"code": DIM_REGION, "selection": {"filter": "item", "values": chunk}},
                {"code": DIM_POPTYPE, "selection": {"filter": "item", "values": [PERMANENT]}},
                {"code": full_dim, "selection": {"filter": "all", "values": ["*"]}},
                {"code": total_dim, "selection": {"filter": "item", "values": [TOTAL]}},
            ]
            out = OUT_DIR / f"{name}.part{part:02d}.json"
            expected = len(chunk) * len(dims[full_dim]["values"])
            if resume and out.is_file() and valid_extract(out.read_bytes(), expected, chunk):
                save(out.name, out.read_bytes(), files)   # same query, kept from an interrupted run
                continue
            body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
            content = post(API.format(lang="en", table=TABLE), body)
            if not valid_extract(content, expected, chunk):
                raise ValueError(f"{name} part {part}: unexpected extract")
            save(out.name, content, files)
            time.sleep(PAUSE)
    r = requests.get(MUTATIONS.format(year=YEAR), headers=HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.lstrip(b"\xef\xbb\xbf").startswith(b"MutationNumber,MutationDate,"):
        raise ValueError("mutations: unexpected content")
    save("mutations.csv", r.content, files)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{lang}", table=TABLE), table=TABLE, mutations=MUTATIONS.format(year=YEAR),
                         date=dt.date.today().isoformat(), year=YEAR, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
