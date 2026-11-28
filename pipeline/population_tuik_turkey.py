r"""Total population of Turkey's European regions (TurkStat ADNKS register, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Turkey at 1 January 2025; TurkStat's Address Based Population Registration System
(ADNKS) already has its 2025 results.

Source: the "Total" row of TurkStat dataflow DF_ADNKS_T4 (population by province of residence and place of birth
status), the same extract the place-of-birth mode uses (pipeline/download_tuik_turkey.py ->
data/raw/turkey/tuik_adnks_t4/, SOURCE.md; not versioned). Indicator "Population", newest year.

Reference date: ADNKS year Y = 31 December Y. Checked on the extract itself: the ADNKS 2024 totals equal the
Eurostat figures at 1 January 2025 for Turkey, Istanbul and the three Thrace provinces (see the test).

Geography (NUTS 2024; TurkStat's province codes are the NUTS 3 codes). Written:
  - NUTS 3 TR211 Tekirdağ, TR212 Edirne, TR213 Kırklareli and TR100 İstanbul = the published province totals
    (İstanbul is the whole province, which is the TR100 polygon; its map modes stay "no data", CLAUDE.md);
  - NUTS 2 TR10 = İstanbul (one province) and TR21 = the sum of its three published provinces (nothing split);
  - NUTS 0 TR = the published total of Turkey.
No other Turkish region is drawn on the map (only Eastern Thrace is covered).

Writes:
  data/processed/population/turkey_tuik_adnks_population.csv   region_id, level, boundary_version, year,
                                                               population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_tuik_turkey.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_tuik_turkey as tk  # noqa: E402

SOURCE_ID = tk.SOURCE_ID
RAW = tk.RAW / "DF_ADNKS_T4.data.json"
OUT = schema.PROCESSED_DIR / "population" / "turkey_tuik_adnks_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY = "_T"
PROVINCES = ("TR100",) + tk.THRACE


def totals(ds: dict, year: str | None = None) -> tuple[int, dict[str, int]]:
    """(year, {unit code: published total}) for Turkey (COUNTRY) and PROVINCES; newest year by default."""
    year = year or max(tk.codes(ds, tk.TIME_DIM), key=int)
    out = {}
    for unit in (COUNTRY,) + PROVINCES:
        v = tk.value(ds, {tk.IND_DIM: tk.COUNT_INDICATOR, tk.TIME_DIM: year, tk.UNIT_DIM: unit,
                          tk.CAT_DIM: tk.TOTAL})
        if v is None or v <= 0 or v != int(v):
            raise SystemExit(f"{unit} {year}: no usable total ({v})")
        out[unit] = int(v)
    return int(year), out


def build(year: int, values: dict[str, int]) -> pd.DataFrame:
    missing = [u for u in (COUNTRY,) + PROVINCES if u not in values]
    if missing:
        raise SystemExit(f"totals missing for {missing}")
    rows = ([("TR", "NUTS0", values[COUNTRY]),
             ("TR10", "NUTS2", values["TR100"]),
             ("TR21", "NUTS2", sum(values[r] for r in tk.THRACE))]
            + [(r, "NUTS3", values[r]) for r in sorted(PROVINCES)])
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": tk.VERSION, "year": year,
                          "population": pop, "source_id": SOURCE_ID} for rid, level, pop in rows],
                        columns=POP_COLUMNS)


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_tuik_turkey.py first")
        return 1
    year, values = totals(json.loads(RAW.read_bytes().decode("utf-8-sig")))
    out = build(year, values)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Turkey {values[COUNTRY]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
