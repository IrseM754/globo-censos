r"""Usually resident population of Romania's municipalities, towns and communes (LAU 2024) from the 2021 census, for
the F2 field (QUESTIONS.md Q73 = A).

INS publishes the usually resident population on 1 January 2026 only for the country, the development regions and
the counties (TEMPO POP105A, download_ins_population.py); for municipalities TEMPO has only the population by
domicile (POP107D), a different concept that also counts residents living abroad. The only usually resident figure
per municipality is that of the 2021 census (RPL 2021 final results), so the LAU units get it, with year 2021 shown;
counties and higher levels keep 1 January 2026.

Source: the published total column ("Total", column 1) of sheet 2.2.2 of census table 2.02 (resident population by
ethnicity), already downloaded by download_ins_romania.py (data/raw/romania/ins_census2021/, SOURCE.md; raw files
not versioned). Rows matched to LAU 2024 exactly as in transform_ins_romania.py (name within the county, ALIASES);
every LAU unit of Romania must be matched once, and the units of each county must add up to the county's published
total in the same sheet.

Writes data/processed/population/romania_ins_census2021.csv  region_id, level, boundary_version, year, population,
source_id.
Usage:  .venv\Scripts\python.exe pipeline/population_ins_romania_census.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ins_romania as ro  # noqa: E402

OUT = schema.PROCESSED_DIR / "population" / "romania_ins_census2021.csv"
BOOK = "Tabel-2.02.1-si-Tabel-2.02.2.xlsx"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def lau_totals(local: list[tuple], by_name: dict, lau_by_name: dict, ro_lau: set[str]) -> dict[str, int]:
    """Rows of sheet x.2 (county rows unindented, their units indented) -> {LAU id: published total}."""
    out: dict[str, int] = {}
    county, county_total, sums = None, {}, {}
    for r in local:
        name, total = ro.norm(r[0]), ro.cells(r)[0]
        if name == "ROMANIA":
            continue
        if not r[0].startswith(" "):
            county = by_name.get(("NUTS3", name))
            if county is None:
                raise ValueError(f"county row {r[0]!r} not in NUTS 2024")
            county_total[county] = total
            continue
        rid = lau_by_name.get((county, name))
        if rid is None or rid in out:
            raise ValueError(f"{r[0]!r} ({county}) not matched to a single LAU unit")
        out[rid] = total
        sums[county] = sums.get(county, 0) + total
    if set(out) != ro_lau:
        raise ValueError(f"LAU units without census row: {sorted(ro_lau - set(out))[:5]}")
    bad = {c: (sums.get(c), t) for c, t in county_total.items() if sums.get(c) != t}
    if bad or len(county_total) != 42:
        raise ValueError(f"{len(county_total)} counties; units do not add up to: {bad}")
    return out


def build() -> pd.DataFrame:
    _, by_name, lau_by_name, ro_lau = ro.catalog()
    wb = openpyxl.load_workbook(ro.RAW / BOOK, read_only=True)
    try:
        _, local = ro.read_sheet(wb.worksheets[1], None)
    finally:
        wb.close()
    totals = lau_totals(local, by_name, lau_by_name, ro_lau)
    return pd.DataFrame([{"region_id": rid, "level": "LAU", "boundary_version": "LAU2024", "year": ro.YEAR,
                          "population": v, "source_id": ro.SOURCE_ID} for rid, v in sorted(totals.items())],
                        columns=POP_COLUMNS)


def main() -> int:
    df = build()
    df.to_csv(OUT, index=False)
    print(OUT, len(df), "LAU units; total", int(df["population"].sum()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
