r"""Total population of Canada, its provinces and territories and its census divisions (2021 Census) for the F2 field.

The register-like modes of Canada that count only part of the people (place of birth of the immigrant population,
config/natives.yaml `foreign_only`) need the total population of each census division, so that their shares are of
the whole population (user correction 2026-11-30). StatCan's newer population estimates (table 17-10-0152-01,
QUESTIONS.md Q60 = A) need a manual download that is not in data/raw yet; until then the official total is the
census count itself: characteristic 1 "Population, 2021" of the Census Profile already downloaded for the map modes
(data/raw/canada/census2021_profile/, SOURCE.md; Census day 11 May 2021): the census-division file and the
Canada/provinces/territories file, each geography with its own published count (never summed). Nothing new is downloaded; when the
17-10-0152-01 file arrives, its own script writes a newer table and this one should be dropped.

Checks: one value per region of the CA2021 geometry at each level (country, province, census_division), every one a
plain integer (no suppression symbol).

Writes:
  data/processed/population/canada_statcan_census2021_population.csv   region_id, level, boundary_version, year,
                                                                       population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_statcan_census2021.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statcan_profile2021 as profile  # noqa: E402

OUT = schema.PROCESSED_DIR / "population" / "canada_statcan_census2021_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
POPULATION_ID, POPULATION_NAME = 1, "Population, 2021"


def build(path: Path = profile.ZIP, path_pr: Path | None = profile.ZIP_PR) -> pd.DataFrame:
    df = profile.read_profile(path, path_pr)
    rows = df[df["cid"] == POPULATION_ID]
    if set(rows["CHARACTERISTIC_NAME"].str.strip()) != {POPULATION_NAME}:
        raise SystemExit(f"characteristic {POPULATION_ID} is not {POPULATION_NAME!r}")
    if not rows["C1_COUNT_TOTAL"].str.fullmatch(r"\d+").all():
        raise SystemExit("a region has no published population")
    if rows["ALT_GEO_CODE"].duplicated().any():
        raise SystemExit("a region has two populations")
    for level, g in rows.groupby("level"):
        if set(g["ALT_GEO_CODE"]) != set(profile.catalog(level)):
            raise SystemExit(f"{level} regions differ from the CA2021 geometry")
    return pd.DataFrame({
        "region_id": rows["ALT_GEO_CODE"].values, "level": rows["level"].values, "boundary_version": profile.VERSION,
        "year": profile.YEAR, "population": rows["C1_COUNT_TOTAL"].astype(int).values, "source_id": profile.SOURCE_ID,
    })[POP_COLUMNS]


def main() -> int:
    out = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "regions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
