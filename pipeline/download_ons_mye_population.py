r"""Download the ONS mid-year population estimates for the UK (mid-2025) and write the region totals.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the
most recent official population statistic, as a separate field never mixed with the shares of the map
modes. For the United Kingdom that is "Population estimates for the UK, England, Wales, Scotland and
Northern Ireland: mid-2025" (ONS, 1 October 2026; it gathers the ONS, NRS and NISRA estimates).

Workbook `mye25tablesuk.xlsx`, sheet "MYE2 - Persons", column "All ages":
  - local authorities (E06/E07/E08/E09, W06, S12, N09) -> `UKLAD2023` `local_authority` (codes as published;
    the script fails if a catalogue authority is missing);
  - English regions (E12) and the countries Wales, Scotland, Northern Ireland (W92/S92/N92) -> `UKITL2021`
    `ITL1`: ITL1 units are exactly these 12 areas. The code correspondence below is checked against the
    official LAD -> ITL1 lookup: the published local authorities of each ITL1 unit must add up exactly to
    the published region/country total (a check only: the figure written is the published one);
  - the countries England, Wales, Scotland, Northern Ireland (E92/W92/S92/N92) -> `UKCTRY2023` `nation`
    (QUESTIONS.md Q122), the published country rows (England is not summed from its regions).

Writes:
  data/raw/uk/ons_mye2025/mye25tablesuk.xlsx (as downloaded, + SOURCE.md)
  data/processed/population/uk_ons_mye2025.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_ons_mye_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/ons_mye2025"
YEAR = 2025
URL = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/"
       "datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland/mid2025/mye25tablesuk.xlsx")
PAGE = ("https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/"
        "datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland")
SHEET = "MYE2 - Persons"
RAW = schema.RAW_DIR / "uk" / "ons_mye2025"
RAW_FILE = RAW / "mye25tablesuk.xlsx"
POPULATION_DIR = schema.PROCESSED_DIR / "population"
OUT = POPULATION_DIR / "uk_ons_mye2025.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
LAD_PREFIXES = ("E06", "E07", "E08", "E09", "W06", "S12", "N09")
# English regions and countries -> ITL1 (verified against the LAD -> ITL1 lookup in check_itl1()).
ITL1 = {"E12000001": "TLC", "E12000002": "TLD", "E12000003": "TLE", "E12000004": "TLF", "E12000005": "TLG",
        "E12000006": "TLH", "E12000007": "TLI", "E12000008": "TLJ", "E12000009": "TLK", "W92000004": "TLL",
        "S92000003": "TLM", "N92000002": "TLN"}

SOURCE_MD = """# Office for National Statistics — Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2025

- **URL**: {url} (dataset page: {page})
- **Download date**: {downloaded}
- **Licence**: Open Government Licence v3.0.
- **Reference date**: resident population at 30 June 2025 (mid-2025 estimates, published 1 October 2026; England
  and Wales by ONS, Scotland by NRS — rounded to the nearest 10 —, Northern Ireland by NISRA). Next release:
  summer 2027.
- **Variable**: total resident population, all ages (sheet "MYE2 - Persons", column "All ages"). Shown as the
  region's total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the
  shares of the map modes.
- **Geography**: local authorities (`UKLAD2023`), ITL1 = English regions, Wales, Scotland, Northern Ireland
  (`UKITL2021`) and the four countries (`UKCTRY2023` nation), codes as published.
- **File**: `mye25tablesuk.xlsx` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_ons_mye_population.py` → `data/processed/population/uk_ons_mye2025.csv`.
"""


def read_sheet(path: Path) -> pd.DataFrame:
    """Rows of MYE2 - Persons below the header row ("Code", "Name", "Geography", "All ages")."""
    wb = openpyxl.load_workbook(path, read_only=True)
    rows, header = [], None
    for r in wb[SHEET].iter_rows(max_col=4, values_only=True):
        if header is None:
            if r[0] == "Code" and r[3] == "All ages":
                header = r
            continue
        if r[0]:
            rows.append(r)
    if header is None:
        raise SystemExit(f"{SHEET}: header row not found")
    return pd.DataFrame(rows, columns=["code", "name", "geography", "all_ages"])


def parse(sheet: pd.DataFrame, lad_catalog: set[str], lad_itl1: dict[str, str]) -> pd.DataFrame:
    s = sheet.assign(code=sheet["code"].astype(str).str.strip())
    lad = s[s["code"].str[:3].isin(LAD_PREFIXES)]
    missing = lad_catalog - set(lad["code"])
    if missing:
        raise SystemExit(f"mid-{YEAR}: no estimate for local authorities {sorted(missing)[:10]}")
    lad = lad[lad["code"].isin(lad_catalog)]
    rows = [{"region_id": c, "level": "local_authority", "boundary_version": "UKLAD2023", "population": int(v)}
            for c, v in zip(lad["code"], lad["all_ages"])]
    reg = s[s["code"].isin(ITL1)]
    if len(reg) != len(ITL1):
        raise SystemExit(f"mid-{YEAR}: expected {len(ITL1)} regions/countries, found {len(reg)}")
    check_itl1(reg, lad, lad_itl1)
    rows += [{"region_id": ITL1[c], "level": "ITL1", "boundary_version": "UKITL2021", "population": int(v)}
             for c, v in zip(reg["code"], reg["all_ages"])]
    nat = s[s["code"].isin(uk_nation.NATIONS)]
    if len(nat) != len(uk_nation.NATIONS):
        raise SystemExit(f"mid-{YEAR}: expected the 4 UK countries, found {sorted(nat['code'])}")
    rows += [{"region_id": c, "level": uk_nation.LEVEL, "boundary_version": uk_nation.VERSION, "population": int(v)}
             for c, v in zip(nat["code"], nat["all_ages"])]
    df = pd.DataFrame(rows)
    df["year"] = YEAR
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS].sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def check_itl1(reg: pd.DataFrame, lad: pd.DataFrame, lad_itl1: dict[str, str]) -> None:
    sums: dict[str, int] = {}
    for c, v in zip(lad["code"], lad["all_ages"]):
        itl = lad_itl1.get(c)
        if itl is None:
            raise SystemExit(f"{c}: not in the LAD -> ITL1 lookup")
        sums[itl] = sums.get(itl, 0) + int(v)
    for c, v in zip(reg["code"], reg["all_ages"]):
        if sums.get(ITL1[c], 0) != int(v):
            raise SystemExit(f"{c} -> {ITL1[c]}: local authorities add up to {sums.get(ITL1[c])}, published {v}")


def catalogs() -> tuple[set[str], dict[str, str]]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "UKLAD2023.regions.csv", dtype=str)
    lk = pd.read_csv(schema.BOUNDARIES_DIR / "UKLAD2023.itl2021.csv", dtype=str)
    return set(cat["region_id"]), dict(zip(lk["region_id"], lk["itl1"]))


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        r = requests.get(URL, timeout=300, headers={"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"})
        r.raise_for_status()
        RAW.mkdir(parents=True, exist_ok=True)
        RAW_FILE.write_bytes(r.content)
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
            url=URL, page=PAGE, downloaded=dt.date.today().isoformat(), size=len(r.content),
            sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    df = parse(read_sheet(RAW_FILE), *catalogs())
    POPULATION_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} regions {df['level'].value_counts().to_dict()}, mid-{YEAR}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
