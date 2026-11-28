r"""Total population of Serbia and its NUTS regions (SORS estimates, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Serbia's NUTS regions at 1 January 2025 (and demo_gind the country at 1 January 2026);
SORS publishes its estimates by NSTJ region at 31 December 2025.

Source: SORS table 18010403 "Estimates of population by age and sex (beginning, middle and end of year)", age and
sex Total, downloaded and versioned by pipeline/download_rzs_population.py (data/raw/srbija/rzs_population/,
SOURCE.md). Indicator "Population estimates on 31 December" is written; "on 1 January" of the same year is only
used to check that the NSTJ codes and figures match Eurostat's NUTS 2024 ones (Eurostat 1 January = SORS 1 January,
region by region; tests).

Geography: NSTJ codes are the NUTS 2024 codes of Serbia (without AP Kosovo and Metohija, as in NUTS). Written as
published: NUTS 0 `RS`, the 4 NUTS 2 and the 25 NUTS 3 regions (RS1/RS2 are NUTS 1, not drawn). Checks: NUTS 3 add
up to their NUTS 2, NUTS 2 to Serbia; every code exists in data/boundaries/NUTS2024.regions.csv. The date is shown
as published, 31 December (tooltip text popsource.srbija/rzs_population). After running this, re-run
pipeline/population_eurostat_national.py so that Serbia is dropped from the Eurostat national file.

Writes:
  data/processed/population/srbija_rzs_population.csv   region_id, level, boundary_version, year, population,
                                                        source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_rzs_serbia.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "srbija/rzs_population"
RAW = schema.RAW_DIR / "srbija" / "rzs_population"
OUT = schema.PROCESSED_DIR / "population" / "srbija_rzs_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
END = "Population estimates on 31 December"
START = "Population estimates on 1 January"
LEVELS = {2: "NUTS0", 4: "NUTS2", 5: "NUTS3"}


def values(recs: list[dict], indicator: str) -> dict[str, int]:
    """{NSTJ code: value} of one indicator (labels end with " [number]")."""
    out: dict[str, int] = {}
    for r in recs:
        if r["Indicator"].strip().startswith(indicator):
            code = r["Territory - NSTJ"].strip()
            if code in out:
                raise SystemExit(f"{indicator}: {code} given twice")
            out[code] = int(r["Vrednost"])
    if not out:
        raise SystemExit(f"no records of {indicator!r}")
    return out


def build(year: int, end: dict[str, int]) -> pd.DataFrame:
    rows = [{"region_id": c, "level": LEVELS[len(c)], "boundary_version": "NUTS2024", "year": year,
             "population": v, "source_id": SOURCE_ID} for c, v in end.items() if len(c) in LEVELS]
    df = pd.DataFrame(rows, columns=POP_COLUMNS)
    n3, n2 = df[df["level"] == "NUTS3"], df[df["level"] == "NUTS2"]
    by2 = n3.groupby(n3["region_id"].str[:4])["population"].sum()
    if set(by2.index) != set(n2["region_id"]) or any(by2[r] != v for r, v in zip(n2["region_id"], n2["population"])):
        raise SystemExit("NUTS 3 regions do not add up to their NUTS 2")
    if "RS" not in end or n2["population"].sum() != end["RS"]:
        raise SystemExit("NUTS 2 regions do not add up to Serbia")
    return df.sort_values(["level", "region_id"]).reset_index(drop=True)


def main() -> int:
    files = sorted(RAW.glob("18010403_*.json"))
    if len(files) != 1:
        raise SystemExit(f"expected one 18010403_<year>.json in {RAW}, found {[f.name for f in files]}")
    year = int(files[0].stem.split("_")[1])
    recs = json.loads(files[0].read_text(encoding="utf-8"))["records"]
    out = build(year, values(recs, END))
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    bad = set(out["region_id"]) - set(cat.loc[cat["boundary_version"] == "NUTS2024", "region_id"])
    if bad:
        raise SystemExit(f"codes not in NUTS 2024: {sorted(bad)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}, by level "
          f"{out.groupby('level').size().to_dict()}; Serbia {int(out.loc[out['region_id'] == 'RS', 'population'].sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
