r"""Total population of Austria's municipalities (Statistik Austria, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Austria's NUTS regions; the municipalities
(LAU 2024, and the derived unit of ATMERGE2026) had no population.

Source: the Statistik Austria workbook "Bevölkerung am 01.01.<year> nach Staatsangehörigkeit, Geburtsland ... und
administrativen Gebietseinheiten" (population register statistics, ZMR), already downloaded and versioned by
pipeline/download_statistik_austria.py (data/raw/osterreich/statistik_austria_bevstand/, SOURCE.md). Its column
"Bevölkerung zusammen" of the sheet "Staatsangehörigkeit" (headings checked as in transform_statistik_austria.py) is
the total population of each municipality. Nothing new is downloaded: re-run download_statistik_austria.py first to
refresh the year.

Geography: Gemeindekennziffer xxxxx -> LAU 2024 AT_xxxxx, or the derived unit of ATMERGE2026 when the municipality
was merged after LAU 2024 (Fürstenfeld 62280), the same mapping as the transform; every code must exist in its
catalogue. Check: the municipalities add up exactly to the published total of Austria.

Writes:
  data/processed/population/osterreich_statistik_austria.csv   region_id, level, boundary_version, year, population,
                                                               source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_statistik_austria.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statistik_austria as at  # noqa: E402

SOURCE_ID = at.SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "osterreich_statistik_austria.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, float], lau_ids: set[str], derived: set[str]) -> pd.DataFrame:
    """totals: {code: published total} with "AT" (Austria) and 5-digit municipality codes; other codes ignored."""
    munis = {k: v for k, v in totals.items() if len(k) == 5 and k.isdigit()}
    rows = []
    for k, v in munis.items():
        rid = f"AT_{k}"
        if rid in derived:
            bv = at.DERIVED_VERSION
        elif rid in lau_ids:
            bv = "LAU2024"
        else:
            raise SystemExit(f"municipality {k} not in LAU 2024 nor {at.DERIVED_VERSION}")
        rows.append({"region_id": rid, "level": "LAU", "boundary_version": bv, "year": year,
                     "population": int(v), "source_id": SOURCE_ID})
    if abs(sum(munis.values()) - totals["AT"]) > 0.5:
        raise SystemExit(f"municipalities {sum(munis.values())} != Austria {totals['AT']}")
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
    return df.reset_index(drop=True)


def main() -> int:
    path, year = at.workbook()
    sheet = at.SHEETS["citizenship_country"]
    df = pd.read_excel(path, sheet_name=sheet, header=None, engine="odf")
    at.check_headings(df, "citizenship_country")
    code = df[0].astype(str).str.strip()
    data = df[code.str.fullmatch(r"AT|\d{5}")]
    codes = data[0].astype(str).str.strip()
    if codes.duplicated().any():
        raise SystemExit(f"{sheet}: a code appears twice")
    totals = dict(zip(codes, pd.to_numeric(data[at.TOTAL])))
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("LAU2024.regions.csv", f"{at.DERIVED_VERSION}.regions.csv")])
    lau = set(cat.loc[cat["boundary_version"] == "LAU2024", "region_id"])
    derived = set(cat.loc[cat["boundary_version"] == at.DERIVED_VERSION, "region_id"])
    out = build(year, totals, lau, derived)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} municipalities, 1 Jan {year}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
