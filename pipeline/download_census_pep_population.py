r"""Download the U.S. Census Bureau Population Estimates (PEP, Vintage 2025) and write the region totals.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the
most recent official population statistic, as a separate field never mixed with the shares of the map
modes. For the United States that is the Population Estimates Program, Vintage 2025 (resident population
on 1 July 2025, released March 2026 for states and counties).

Files (all from https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/):
  state/totals/NST-EST2025-ALLDATA.csv           United States (SUMLEV 010: 50 states and DC, region_id `US`, level
                                                  `nation`), states, DC and Puerto Rico (SUMLEV 040), POPESTIMATE2025
  counties/totals/co-est2025-alldata.csv          counties of the 50 states and DC (SUMLEV 050), POPESTIMATE2025
  puerto-rico/asrh/cc-est2025-agesex-72.csv       Puerto Rico municipios, POPESTIMATE of YEAR = 7
                                                  (YEAR 1 = 1 April 2020 base, 2-7 = 1 July 2020-2025;
                                                  checked: the 78 municipios add up to Puerto Rico's
                                                  POPESTIMATE2025 in the state file)

Region codes: state FIPS (2 digits) and county FIPS (state + county, 5 digits), joined to the Cartographic
Boundary 2024 catalogues (`boundary_version` `CB2024`, which already has the nine Connecticut planning
regions used by PEP since Vintage 2023). Codes outside the catalogues are dropped; the script fails if a
catalogue region has no estimate (except the island areas, which PEP does not cover).

Writes:
  data/raw/eeuu/census_pep2025/*.csv (as downloaded, + SOURCE.md)
  data/processed/population/eeuu_census_pep2025.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_census_pep_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eeuu/census_pep2025"
YEAR = 2025
BASE = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/"
FILES = {
    "state": "state/totals/NST-EST2025-ALLDATA.csv",
    "county": "counties/totals/co-est2025-alldata.csv",
    "pr_municipio": "puerto-rico/asrh/cc-est2025-agesex-72.csv",
}
# Island areas in the CB2024 catalogues for which PEP publishes no estimates (American Samoa, Guam,
# Northern Mariana Islands, U.S. Virgin Islands): they simply get no population.
NO_PEP_STATES = {"60", "66", "69", "78"}
NATION_ID = "US"   # region_id of the CB2024 nation geometry (50 states + DC, as the PEP United States record)
PR_YEAR_CODE = "7"  # 1 July 2025 in the cc-est2025 files
RAW = schema.RAW_DIR / "eeuu" / "census_pep2025"
POPULATION_DIR = schema.PROCESSED_DIR / "population"
OUT = POPULATION_DIR / "eeuu_census_pep2025.csv"
BOUNDARY_VERSION = "CB2024"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# U.S. Census Bureau — Population Estimates Program (PEP), Vintage 2025

- **URL**: {base} (files below)
- **Download date**: {downloaded}
- **Licence**: public domain (U.S. Government Work).
- **Reference date**: resident population on 1 July 2025 (Vintage 2025, released March 2026 for states and
  counties). The next vintage (2026) is expected in March 2027.
- **Variable**: total resident population. Shown as the region's total population in the tooltip and panel
  (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the United States (SUMLEV 010, 50 states and DC; region_id `US`, level `nation`), states, DC and Puerto Rico (state FIPS) and counties / county equivalents (5-digit FIPS,
  Connecticut planning regions), joined to the Cartographic Boundary 2024 catalogues (`CB2024`).
- **Files** (bytes, SHA-256):
{files}
- **Reproduce**: `pipeline/download_census_pep_population.py` → `data/processed/population/eeuu_census_pep2025.csv`.
"""


def raw_path(key: str) -> Path:
    return RAW / Path(FILES[key]).name


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for key, rel in FILES.items():
        r = requests.get(BASE + rel, timeout=300)
        r.raise_for_status()
        raw_path(key).write_bytes(r.content)


def read(key: str) -> pd.DataFrame:
    # The Census CSVs are Latin-1 (Spanish names of Puerto Rico).
    return pd.read_csv(raw_path(key), dtype=str, encoding="latin-1")


def parse(state: pd.DataFrame, county: pd.DataFrame, pr: pd.DataFrame) -> pd.DataFrame:
    col = f"POPESTIMATE{YEAR}"
    s = state[state["SUMLEV"] == "040"]
    n = state[state["SUMLEV"] == "010"]
    if len(n) != 1:
        raise SystemExit("PEP state file: expected one United States record (SUMLEV 010)")
    rows = [{"region_id": NATION_ID, "level": "nation", "population": int(n[col].iloc[0])}]
    rows += [{"region_id": r.STATE, "level": "state", "population": int(r[col])} for _, r in s.iterrows()]
    c = county[county["SUMLEV"] == "050"]
    rows += [{"region_id": r.STATE + r.COUNTY, "level": "county", "population": int(r[col])} for _, r in c.iterrows()]
    p = pr[(pr["SUMLEV"] == "050") & (pr["YEAR"] == PR_YEAR_CODE)]
    rows += [{"region_id": "72" + r.MUNICIPIO, "level": "county", "population": int(r.POPESTIMATE)}
             for _, r in p.iterrows()]
    df = pd.DataFrame(rows)
    pr_state = s.loc[s["STATE"] == "72", col]
    if len(pr_state) == 1 and int(pr_state.iloc[0]) != int(p["POPESTIMATE"].astype(int).sum()):
        raise SystemExit("Puerto Rico municipios do not add up to the state total: wrong YEAR code?")
    if df.duplicated(["level", "region_id"]).any():
        raise SystemExit("duplicate regions in the PEP files")
    df["year"] = YEAR
    df["boundary_version"] = BOUNDARY_VERSION
    df["source_id"] = SOURCE_ID
    return df


def restrict_to_catalog(df: pd.DataFrame, catalog: dict[str, set[str]]) -> pd.DataFrame:
    """Keep the regions of the CB2024 catalogues; every catalogue region must have an estimate."""
    keep = df[[rid in catalog.get(lvl, set()) for lvl, rid in zip(df["level"], df["region_id"])]]
    for lvl, ids in catalog.items():
        missing = {i for i in ids if i[:2] not in NO_PEP_STATES} - set(keep.loc[keep["level"] == lvl, "region_id"])
        if missing:
            raise SystemExit(f"PEP {YEAR}: no estimate for {lvl} {sorted(missing)[:10]}")
    return keep[POP_COLUMNS].sort_values(["level", "region_id"]).reset_index(drop=True)


def cb2024_catalog() -> dict[str, set[str]]:
    out = {}
    for lvl in ("nation", "state", "county"):
        cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{lvl}.regions.csv", dtype=str)
        out[lvl] = set(cat["region_id"])
    return out


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        download()
        lines = []
        for key in FILES:
            b = raw_path(key).read_bytes()
            lines.append(f"  - `{raw_path(key).name}` ({FILES[key]}): {len(b)} bytes, {hashlib.sha256(b).hexdigest()}")
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(base=BASE, downloaded=dt.date.today().isoformat(),
                                                        files="\n".join(lines)), encoding="utf-8")
    df = restrict_to_catalog(parse(read("state"), read("county"), read("pr_municipio")), cb2024_catalog())
    POPULATION_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} regions {df['level'].value_counts().to_dict()}, year {YEAR}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
