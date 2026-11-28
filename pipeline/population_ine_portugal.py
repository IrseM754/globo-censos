r"""Total population of Portugal and its NUTS 2 regions (INE annual estimates, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Portugal at 1 January 2025; Statistics Portugal (INE) publishes its annual estimates of
resident population (administrative sources, series revised in June 2026) at 31 December 2025.

Source: INE indicator 0012903 "Resident population (No.) by Place of residence (NUTS - 2024), Sex and Age; Annual",
both sexes, all ages, downloaded and versioned by pipeline/download_ine_portugal.py
(data/raw/portugal/ine_estimativas/, SOURCE.md). Re-run that script first to refresh the year.

Geography: INE publishes this stock for Portugal, NUTS 1 and the 9 NUTS 2 regions of NUTS 2024 only (no NUTS 3 or
municipalities; its NUTS 3 / municipal tables are annual *averages*, a different concept, not used). INE place
codes map to NUTS by prefixing "PT" (11 -> PT11, 1A -> PT1A, 20 -> PT20, ...). Written:
  - NUTS 0 `PT` = the published total;
  - NUTS 2 = the published regional figures (checked: they add up to Portugal exactly);
  - NUTS 3 only where the NUTS 2 region is a single NUTS 3 region of NUTS 2024 (Algarve PT150, Grande Lisboa PT1A0,
    Península de Setúbal PT1B0, Açores PT200, Madeira PT300): same territory, same published figure (as
    Luxembourg). Nothing is summed or split; the other NUTS 3 keep Eurostat (1 Jan 2025) with their own year.
NUTS 1 is not written (no NUTS 1 geometry in the map).

Writes:
  data/processed/population/portugal_ine_0012903.csv   region_id, level, boundary_version, year, population,
                                                        source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_ine_portugal.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_estimativas"
RAW = schema.RAW_DIR / "portugal" / "ine_estimativas" / "0012903.PT.json"
OUT = schema.PROCESSED_DIR / "population" / "portugal_ine_0012903.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

NUTS2 = {"11", "15", "19", "1A", "1B", "1C", "1D", "20", "30"}
NUTS1 = {"1", "2", "3"}
# NUTS 2 regions of NUTS 2024 made of a single NUTS 3 region (same territory).
SINGLE_NUTS3 = {"PT15": "PT150", "PT1A": "PT1A0", "PT1B": "PT1B0", "PT20": "PT200", "PT30": "PT300"}


def read(path: Path = RAW) -> tuple[int, dict[str, int]]:
    """(year, INE place code -> population) for both sexes and all ages."""
    data = json.loads(path.read_text(encoding="utf-8"))[0]
    if not data.get("Sucesso") or "Verdadeiro" not in data["Sucesso"]:
        raise SystemExit(f"{path.name}: unsuccessful extraction: {str(data)[:300]}")
    (year, rows), = data["Dados"].items()
    values: dict[str, int] = {}
    for r in rows:
        if r.get("dim_3") != "T" or r.get("dim_4") != "T":
            raise SystemExit(f"{path.name}: unexpected sex/age cell {r}")
        if r["geocod"] in values:
            raise SystemExit(f"{path.name}: place {r['geocod']} given twice")
        values[r["geocod"]] = int(r["valor"])
    return int(year), values


def build(year: int, values: dict[str, int]) -> pd.DataFrame:
    expected = {"PT"} | NUTS1 | NUTS2
    if set(values) != expected:
        raise SystemExit(f"unexpected places: missing {sorted(expected - set(values))}, "
                         f"extra {sorted(set(values) - expected)}")
    total = values["PT"]
    if sum(values[c] for c in NUTS2) != total:
        raise SystemExit(f"NUTS 2 regions add up to {sum(values[c] for c in NUTS2)}, not Portugal {total}")
    if sum(values[c] for c in NUTS1) != total:
        raise SystemExit("NUTS 1 regions do not add up to Portugal")
    rows = [("PT", "NUTS0", total)]
    for code in sorted(NUTS2):
        rows.append((f"PT{code}", "NUTS2", values[code]))
    for nuts2, nuts3 in sorted(SINGLE_NUTS3.items()):
        rows.append((nuts3, "NUTS3", values[nuts2[2:]]))
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                          "population": pop, "source_id": SOURCE_ID} for rid, level, pop in rows],
                        columns=POP_COLUMNS)


def main() -> int:
    year, values = read()
    out = build(year, values)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Portugal {values['PT']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
