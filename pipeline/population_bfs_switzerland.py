r"""Total population of Switzerland and its communes (FSO STATPOP, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Switzerland's NUTS regions at 1 January 2025; the communes (LAU 2024 and the derived
CHMERGE2025 units) had no population.

Source: the STATPOP citizenship extract (table px-x-0102010000_104, permanent resident population on 31 December,
population register, full count), already downloaded and versioned by pipeline/download_bfs_switzerland.py
(data/raw/switzerland/bfs_statpop/, SOURCE.md). Its citizenship item "Total" (-99999) is the total population of each
region. Nothing new is downloaded: re-run download_bfs_switzerland.py first to refresh the year.

Geography: exactly the mapping of transform_bfs_switzerland.py — communes untouched by a mutation since 1 January
2024 -> LAU 2024 CH_CH<number> (name checked); mutated communes -> their CHMERGE2025 derived unit (the published totals
of the one or two current communes it holds, summed; the derived boundary is exactly their union); LAU 2024 units
without residents (lakes, communal forests) and pre-merger communes get no population. Switzerland itself (NUTS 0 CH)
gets the published total, newer than Eurostat's 1 January of the same year (national files win over the Eurostat ones
in build_dev_geojson.load_population). The cantons (NUTS 3) keep Eurostat for now: the extract labels them by name
only. Check: the communes add up exactly to Switzerland.

Writes:
  data/processed/population/switzerland_bfs_statpop.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_bfs_switzerland.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_bfs_switzerland as ch  # noqa: E402

SOURCE_ID = ch.SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "switzerland_bfs_statpop.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, country: int, communes: dict[str, tuple[str, int]], lau_names: dict[str, str],
          mutated: set[str], derived: list[tuple[str, list[str], str]]) -> pd.DataFrame:
    """communes: {FSO number: (name, published total)}; lau_names: {LAU 2024 region_id: name};
    mutated: FSO numbers touched by a mutation; derived: [(CHMERGE2025 id, [FSO numbers], name)]."""
    if sum(t for _, t in communes.values()) != country:
        raise SystemExit(f"communes {sum(t for _, t in communes.values())} != Switzerland {country}")
    rows = [("CH", "NUTS0", "NUTS2024", country)]
    for number, (name, total) in communes.items():
        rid = f"CH_CH{number}"
        if rid not in lau_names or number in mutated:
            continue
        if ch.norm(lau_names[rid]) != ch.norm(name):
            raise SystemExit(f"commune {number} {name!r} != LAU {lau_names[rid]!r}")
        rows.append((rid, "LAU", "LAU2024", total))
    for rid, nums, uname in derived:
        if any(n not in communes for n in nums) or " + ".join(communes[n][0] for n in nums) != uname:
            raise SystemExit(f"{rid}: communes {nums} / {uname!r} not in the table as such")
        rows.append((rid, "LAU", ch.DERIVED_VERSION, sum(communes[n][1] for n in nums)))
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(v), "source_id": SOURCE_ID} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    if df["region_id"].duplicated().any():
        raise SystemExit("a region is given twice")
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def main() -> int:
    name, cat_dim = ch.TABLES["citizenship_country"]
    values, regions, _ = ch.read_extract(name, cat_dim)
    communes = {}
    for code, label in regions.items():
        m = ch.COMMUNE_RE.match(label)
        if m:
            if m.group(1) != code.zfill(4)[-4:]:
                raise SystemExit(f"commune code {code} != label {label!r}")
            communes[m.group(1)] = (m.group(2), values[(code, ch.TOTAL)])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_names = dict(zip(lau["region_id"], lau["name"]))
    out = build(ch.YEAR, values[(ch.SWITZERLAND, ch.TOTAL)], communes, lau_names, ch.mutated_communes(),
                ch.derived_units())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {ch.YEAR}; by version "
          f"{out.groupby('boundary_version').size().to_dict()}; Switzerland {values[(ch.SWITZERLAND, ch.TOTAL)]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
