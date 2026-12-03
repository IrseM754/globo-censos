r"""Download the 2010 and 2000 U.S. decennial census Summary File 1 (U.S. Census Bureau) for the timeline of the race
and Hispanic origin mode (QUESTIONS.md Q84).

The Census Data API (api.census.gov) now refuses data queries without a key, so the bulk Summary File 1 files on
www2.census.gov are used instead (no key). Only the files that hold the table and the geography are taken:
  2010  table P5 "Hispanic or Latino origin by race" (17 cells), in data segment 03 (the release's packing list:
        p3 8 cells, p4 3, p5 17, ...). The National file (us2010.sf1.zip, 900 MB) is a single zip archive with every
        segment; only three of its members are read, by HTTP range requests on the archive (the zip's central
        directory gives each member's position): the geographic header usgeo2010.sf1, segment us000032010.sf1 and
        the packing list. They are saved exactly as published (uncompressed members of the official archive).
  2000  table P8 "Hispanic or Latino by race" (17 cells), in data segment 02 (File 02 = matrices P6 to P18, per the
        release's README; P6 has 73 cells and P7 8). The final National file (0Final_National/) publishes one zip per
        segment: usgeo_uf1.zip + us00002_uf1.zip are saved as published (zips).
Both National files hold every state (50, DC and Puerto Rico) and every county / county equivalent (Puerto Rico's
municipios included; checked by the transform), so the per-state files are not needed.
2000 Summary File 3 (sample data; timeline start, QUESTIONS.md Q125): the 2000 equivalents of the ACS tables of the
other United States modes. Final National file (Summary_File_3/0_National/, one zip per segment, saved as published):
usgeo_uf3.zip and the segments 02 (matrices P15 to P24: P21 «Place of birth by citizenship status»), 20 (PCT9 to
PCT15: PCT10 «Age by language spoken at home for the population 5 years and over») and 22 (PCT18 «Ancestry (total
categories tallied) for people with one or more ancestry categories reported», PCT19 «Place of birth for the
foreign-born population»); segmentation from the release's README (Figure 2-2), saved too.
Also saved:
  - the table metadata of the Census Data API (groups P5 of 2010 SF1; P008, P006, P007 of 2000 SF1: labels as
    published and number of cells; metadata needs no key), used by the transform for category names and offsets;
  - the README of each release (data segments; 2000 File 02 starts at P6);
  - the Census Bureau's «Substantial Changes to Counties» pages for the 2000s, 2010s and 2020s, used by the
    transform to leave out counties whose territory changed between the census and today's boundaries.

Public domain (U.S. Government Work). The data files are large and are not versioned (.gitignore); this script
regenerates them. SOURCE.md lists each file with its SHA-256.

Usage:  .venv\Scripts\python.exe pipeline/download_census_us_decennial_timeline.py
Writes  data/raw/eeuu/census_decennial_timeline/{2010,2000,2000_sf3}/... , county-changes.*.html, SOURCE.md
"""
from __future__ import annotations

import hashlib
import io
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "eeuu" / "census_decennial_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
SF1_2010 = "https://www2.census.gov/census_2010/04-Summary_File_1"
SF1_2000 = "https://www2.census.gov/census_2000/datasets/Summary_File_1"
API_META = "https://api.census.gov/data/{year}/dec/sf1/groups/{group}.json"
CHANGES = "https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.{page}.html"
CHANGE_PAGES = ["2000", "2010", "January_2020"]
# 2010: (folder, archive, state abbreviation) -> members read from the archive
ARCHIVES_2010 = [("National", "us2010.sf1.zip", "us")]
SEGMENT_2010 = "00003"
# 2000: (folder, state abbreviation); geo header + segment 02
FOLDERS_2000 = [("0Final_National", "us")]
SEGMENT_2000 = "00002"
META = [(2010, "P5"), (2000, "P008"), (2000, "P006"), (2000, "P007")]
# 2000 Summary File 3: segments and the table groups whose metadata gives labels and offsets (segment -> tables in
# file order up to the last one used)
SF3_2000 = "https://www2.census.gov/census_2000/datasets/Summary_File_3"
SF3_FOLDER = "2000_sf3"
SF3_API_META = "https://api.census.gov/data/2000/dec/sf3/groups/{group}.json"
SF3_SEGMENTS = {"00002": ["P015", "P016", "P017", "P018", "P019", "P020", "P021"],
                "00020": ["PCT009", "PCT010"],
                "00022": ["PCT018", "PCT019"]}
SF3_README = f"{SF3_2000}/0README_SF3.txt"
READMES = [(2010, f"{SF1_2010}/0README_SF1_v2.pdf"), (2000, f"{SF1_2000}/0README_SF1.txt")]

SOURCE_MD = """# U.S. Census Bureau — 2010 and 2000 Census Summary File 1 (timeline, race and Hispanic origin)

- **Tables**: 2010 SF1 **P5** «Hispanic or Latino Origin by Race» (segment 03); 2000 SF1 **P8** (P008) «Hispanic or
  Latino by Race» (segment 02). Universe: total population. Reference date: **1 April 2010** / **1 April 2000**
  (census day).
- **Files** (bulk Summary File 1, no API key):
  - 2010: {sf2010}/National/us2010.sf1.zip — only the members `usgeo2010.sf1` (geographic header),
    `us000032010.sf1` (segment 03) and `us2010.sf1.prd.packinglist.txt` are saved, read from the archive by HTTP
    range requests, byte-identical to the archive's members (CRC checked on extraction).
  - 2000: {sf2000}/0Final_National/{{usgeo_uf1.zip,us00002_uf1.zip}}, saved as published.
  - The National files hold every state (50, DC, Puerto Rico) and every county or county equivalent.
  - Table metadata (labels as published, cells): {meta}
  - Release READMEs: {readmes}
- **2000 Summary File 3** (sample data, reference date 1 April 2000; folder `2000_sf3/`): tables **P21** «Place of
  Birth by Citizenship Status» (segment 02), **PCT10** «Age by Language Spoken at Home for the Population 5 Years
  and Over» (segment 20), **PCT18** «Ancestry (Total Categories Tallied) for People with One or More Ancestry
  Categories Reported» and **PCT19** «Place of Birth for the Foreign-Born Population» (segment 22). Files:
  {sf3}/0_National/{{usgeo_uf3.zip,us00002_uf3.zip,us00020_uf3.zip,us00022_uf3.zip}}, saved as published; README
  with the segmentation: {sf3_readme}; table metadata: {sf3_meta}. Transform:
  `pipeline/transform_census_us_sf3_timeline.py` (timeline start, QUESTIONS.md Q125).
- **County changes**: «Substantial Changes to Counties and County Equivalent Entities: 1970-Present», U.S. Census
  Bureau: {changes}
- **Download date**: {today}
- **Licence**: public domain (U.S. Government Work). Data files not versioned (large); regenerated by
  `pipeline/download_census_us_decennial_timeline.py`.
- **Use**: older figures for the timeline of the race and Hispanic origin mode (QUESTIONS.md Q84); transform:
  `pipeline/transform_census_us_decennial_timeline.py`.
- **Files and SHA-256**:
{files}
"""


class RangeFile(io.RawIOBase):
    """Read-only, seekable view of a remote file through HTTP range requests (for zipfile)."""

    def __init__(self, url: str):
        self.url, self.pos = url, 0
        r = requests.head(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        if r.headers.get("Accept-Ranges") != "bytes":
            raise ValueError(f"{url}: no range requests")
        self.size = int(r.headers["Content-Length"])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def readinto(self, b) -> int:
        if self.pos >= self.size or not len(b):
            return 0
        end = min(self.size, self.pos + len(b)) - 1
        for attempt in range(3):
            try:
                r = requests.get(self.url, headers={**HEADERS, "Range": f"bytes={self.pos}-{end}"}, timeout=300)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 2:
                    raise
                time.sleep(10)
        if r.status_code != 206 or len(r.content) != end - self.pos + 1:
            raise ValueError(f"{self.url}: unexpected range response {r.status_code}")
        b[:len(r.content)] = r.content
        self.pos += len(r.content)
        return len(r.content)


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=600)
    r.raise_for_status()
    return r.content


def save(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    print(path.relative_to(OUT).as_posix(), len(content), "bytes")


def main() -> int:
    for folder, archive, st in ARCHIVES_2010:
        members = [f"{st}geo2010.sf1", f"{st}{SEGMENT_2010}2010.sf1", f"{st}2010.sf1.prd.packinglist.txt"]
        if all((OUT / "2010" / m).is_file() for m in members):
            continue
        with zipfile.ZipFile(io.BufferedReader(RangeFile(f"{SF1_2010}/{folder}/{archive}"), 8 << 20)) as z:
            for m in members:
                save(OUT / "2010" / m, z.read(m))
    for folder, st in FOLDERS_2000:
        for name in (f"{st}geo_uf1.zip", f"{st}{SEGMENT_2000}_uf1.zip"):
            if not (OUT / "2000" / name).is_file():
                content = get(f"{SF1_2000}/{folder}/{name}")
                if not content.startswith(b"PK"):
                    raise ValueError(f"{name}: not a zip archive")
                save(OUT / "2000" / name, content)
    for name in ["usgeo_uf3.zip", *(f"us{seg}_uf3.zip" for seg in SF3_SEGMENTS)]:
        if not (OUT / SF3_FOLDER / name).is_file():
            content = get(f"{SF3_2000}/0_National/{name}")
            if not content.startswith(b"PK"):
                raise ValueError(f"{name}: not a zip archive")
            save(OUT / SF3_FOLDER / name, content)
    for group in [g for groups in SF3_SEGMENTS.values() for g in groups]:
        save(OUT / SF3_FOLDER / f"api_groups_{group}.json", get(SF3_API_META.format(group=group)))
    save(OUT / SF3_FOLDER / "0README_SF3.txt", get(SF3_README))
    for year, group in META:
        save(OUT / str(year) / f"api_groups_{group}.json", get(API_META.format(year=year, group=group)))
    for year, url in READMES:
        save(OUT / str(year) / url.rsplit("/", 1)[1], get(url))
    for page in CHANGE_PAGES:
        save(OUT / f"county-changes.{page}.html", get(CHANGES.format(page=page)))
    on_disk = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "SOURCE.md")
    files = "\n".join(f"  - `{p.relative_to(OUT).as_posix()}` ({p.stat().st_size} bytes) — "
                      f"{hashlib.sha256(p.read_bytes()).hexdigest()}" for p in on_disk)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        sf2010=SF1_2010, sf2000=SF1_2000, sf3=SF3_2000, sf3_readme=SF3_README,
        sf3_meta=", ".join(SF3_API_META.format(group=g) for groups in SF3_SEGMENTS.values() for g in groups),
        meta=", ".join(API_META.format(year=y, group=g) for y, g in META),
        readmes=", ".join(u for _, u in READMES),
        changes=", ".join(CHANGES.format(page=p) for p in CHANGE_PAGES),
        today=date.today().isoformat(), files=files), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
