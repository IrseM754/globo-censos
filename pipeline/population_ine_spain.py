r"""Total population of Spain's municipalities (INE annual Population Census, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Spain's NUTS regions; the 8132 municipalities
(LAU 2024) had no population.

Source: INE operation 463 "Censo de Población" (yearly census built from the municipal registers), table 66323
"population by sex and country of nationality", already downloaded by pipeline/download_ine_spain_censo_anual.py
(data/raw/espana/ine_censo_anual/, SOURCE.md; the CSV is git-ignored, so run the download script first). Its row
"Total" (sex Total) is the total resident population of each municipality. The same reader as
transform_ine_spain_censo_anual.py is used.

Geography: INE five-digit municipality code -> LAU 2024 ES_<code> (checked one to one). Checks: the municipalities
add up exactly to their provinces and to Spain, as published.

Writes:
  data/processed/population/espana_ine_censo_anual.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_ine_spain.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ine_spain_censo_anual as ca  # noqa: E402

SOURCE_ID = ca.SOURCE_ID
TABLE = ca.TABLES["citizenship_country"]
OUT = schema.PROCESSED_DIR / "population" / "espana_ine_censo_anual.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, float], lau_ids: set[str]) -> pd.DataFrame:
    """totals: {INE code: published Total} ("00" = Spain, two digits = provinces, five digits = municipalities)."""
    munis = {k: v for k, v in totals.items() if len(k) == 5}
    provs = {k: v for k, v in totals.items() if len(k) == 2 and k != "00"}
    ids = {f"ES_{k}" for k in munis}
    if ids != lau_ids:
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(ids ^ lau_ids)[:10]}")
    by_prov: dict[str, float] = {}
    for k, v in munis.items():
        by_prov[k[:2]] = by_prov.get(k[:2], 0.0) + v
    if set(by_prov) != set(provs) or any(abs(by_prov[p] - provs[p]) > 0.5 for p in provs):
        raise SystemExit("municipalities do not add up to their provinces")
    if abs(sum(munis.values()) - totals["00"]) > 0.5:
        raise SystemExit(f"municipalities {sum(munis.values())} != Spain {totals['00']}")
    rows = [{"region_id": f"ES_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": int(v), "source_id": SOURCE_ID} for k, v in munis.items()]
    return pd.DataFrame(rows, columns=POP_COLUMNS).sort_values("region_id").reset_index(drop=True)


def main() -> int:
    df, year = ca.read_table(TABLE)
    t = df[df["category"] == "Total"].copy()
    geo = t["municipality"].where(t["municipality"] != "", t["province"]).where(
        (t["municipality"] != "") | (t["province"] != ""), "00")
    t["geo"] = geo.str.split(" ", n=1).str[0]
    if t["geo"].duplicated().any():
        raise SystemExit(f"table {TABLE}: a region has two totals")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(year, dict(zip(t["geo"], t["value"])),
                set(lau.loc[lau["region_id"].str.startswith("ES_"), "region_id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} municipalities, year {year}, "
          f"total {out['population'].sum()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
