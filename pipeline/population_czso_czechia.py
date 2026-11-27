r"""Total population of Czechia, its NUTS regions and municipalities (ČSÚ DataStat OBY02A, 1 January) for F2.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Czechia's NUTS regions at 1 January 2025; the 6258 municipalities (LAU 2024) had no
population.

Source: ČSÚ DataStat open dataset OBY02A (population by sex), downloaded by pipeline/download_czso_population.py
(data/raw/cesko/czso_population/, SOURCE.md; the CSV is not versioned): indicator 2406P "Počet obyvatel k 1. 1.
(počáteční stav)", sex 0 "Celkem", newest year.

Geography (codes as published, column UZ01234596C): "CZ" -> NUTS 0; the cohesion regions CZ01..CZ08 -> NUTS 2 and the
kraje CZ010..CZ080 -> NUTS 3 (NUTS 2024 codes, each must be in the NUTS 2024 catalogue and vice versa); the
municipalities (six-digit ČSÚ codes) -> LAU 2024 CZ_<code>, name checked (DataStat adds " (okr. <okres>)" to
municipality names; the name without it must equal the LAU name). Okresy (CZ0xxx) and ORP (four-digit codes) are not
drawn on the map and are skipped. All are newer than Eurostat (national files win in
build_dev_geojson.load_population). Checks: the municipalities, the kraje and the cohesion regions each add up
exactly to Czechia.

Writes:
  data/processed/population/cesko_czso_oby02a.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_czso_czechia.py
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cesko/czso_population"
RAW = schema.RAW_DIR / "cesko" / "czso_population" / "OBY02A.csv.gz"
INDICATOR = "2406P"   # population at 1 January
SEX_TOTAL = "0"
CODE, NAME = "UZ01234596C", "Všechna území"
OUT = schema.PROCESSED_DIR / "population" / "cesko_czso_oby02a.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(s)).casefold().split())


def same_name(czso: str, lau: str) -> bool:
    return norm(re.sub(r"\s*\(okr\. [^)]*\)$", "", czso)) == norm(lau)


def read() -> tuple[int, pd.DataFrame]:
    """(newest year, rows code/name/population at 1 January of that year, sex total)."""
    df = pd.read_csv(RAW, dtype=str, compression="gzip")
    df = df[(df["IndicatorType"] == INDICATOR) & (df["POHL2"] == SEX_TOTAL)]
    year = df["Roky"].astype(int).max()
    df = df[df["Roky"] == str(year)]
    if df[CODE].duplicated().any():
        raise SystemExit("duplicate territory codes")
    out = pd.DataFrame({"code": df[CODE], "name": df[NAME], "population": df["Hodnota"].astype(int)})
    return int(year), out.reset_index(drop=True)


def build(year: int, rows: pd.DataFrame, lau: dict[str, str], nuts: dict[str, str]) -> pd.DataFrame:
    """rows: code, name, population; lau: {LAU 2024 region_id: name} of Czechia; nuts: {NUTS 2024 id: level}."""
    pop = rows.set_index("code")["population"]
    names = rows.set_index("code")["name"]
    total = int(pop["CZ"])
    munis = [c for c in pop.index if re.fullmatch(r"\d{6}", c)]
    nuts_rows = {c: lvl for c, lvl in nuts.items() if lvl in ("NUTS2", "NUTS3")}
    missing = sorted(c for c in [*nuts_rows, "CZ"] if c not in pop.index)
    if missing:
        raise SystemExit(f"NUTS 2024 units missing from the table: {missing}")
    ids = {f"CZ_{c}": c for c in munis}
    if set(ids) != set(lau):
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(set(ids) ^ set(lau))[:20]}")
    bad = [(rid, names[c], lau[rid]) for rid, c in ids.items() if not same_name(names[c], lau[rid])]
    if bad:
        raise SystemExit(f"names differ: {bad[:20]}")
    parts = {"municipalities": munis, "NUTS 2": [c for c, lvl in nuts_rows.items() if lvl == "NUTS2"],
             "NUTS 3": [c for c, lvl in nuts_rows.items() if lvl == "NUTS3"]}
    for label, codes in parts.items():
        if int(pop[codes].sum()) != total:
            raise SystemExit(f"{label} {int(pop[codes].sum())} != Czechia {total}")
    out = [("CZ", "NUTS0", "NUTS2024", total)]
    out += [(c, lvl, "NUTS2024", int(pop[c])) for c, lvl in nuts_rows.items()]
    out += [(rid, "LAU", "LAU2024", int(pop[c])) for rid, c in ids.items()]
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": v, "source_id": SOURCE_ID} for rid, lvl, bv, v in out], columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def main() -> int:
    year, rows = read()
    lau_cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = lau_cat[lau_cat["region_id"].str.startswith("CZ_")].set_index("region_id")["name"].to_dict()
    nuts_cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts_cat[nuts_cat["region_id"].str.startswith("CZ")].set_index("region_id")["level"].to_dict()
    out = build(year, rows, lau, nuts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}; Czechia {int(rows.set_index('code').loc['CZ', 'population'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
