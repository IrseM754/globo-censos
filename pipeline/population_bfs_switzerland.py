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
in build_dev_geojson.load_population). The cantons (NUTS 3, labelled "- <name>" in the extract) are matched by name
with the NUTS 2024 catalogue (both use the official multilingual names, e.g. "Bern / Berne"), and the match is checked
against the GISCO LAU 2024 -> NUTS 2024 table: every unmutated commune listed under a canton must lie in that
canton's NUTS 3 region. NUTS 2 = sum of its cantons. Checks: the communes and the cantons each add up exactly to
Switzerland, and each canton to its communes.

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


def canton_rows(country: int, cantons: list[tuple[str, int, list[str]]], nuts3: dict[str, str],
                lau_nuts: dict[str, str], communes: dict[str, tuple[str, int]], mutated: set[str]) -> list[tuple]:
    """cantons: [(name, published total, [FSO numbers of its communes])]; nuts3: {name: NUTS 2024 code}."""
    if sum(t for _, t, _ in cantons) != country:
        raise SystemExit("cantons do not add up to Switzerland")
    rows, n2 = [], {}
    for name, total, nums in cantons:
        rid = nuts3.get(name)
        if rid is None:
            raise SystemExit(f"canton {name!r} not in NUTS 2024")
        if sum(communes[n][1] for n in nums) != total:
            raise SystemExit(f"canton {name}: communes do not add up")
        wrong = {lau_nuts[f"CH_CH{n}"] for n in nums if n not in mutated and f"CH_CH{n}" in lau_nuts} - {rid}
        if wrong:
            raise SystemExit(f"canton {name} ({rid}) holds communes of {wrong}")
        rows.append((rid, "NUTS3", "NUTS2024", total))
        n2[rid[:4]] = n2.get(rid[:4], 0) + total
    if len({r[0] for r in rows}) != len(rows) or len(rows) != len(nuts3):
        raise SystemExit("cantons and NUTS 3 regions are not one to one")
    return rows + [(r, "NUTS2", "NUTS2024", v) for r, v in sorted(n2.items())]


def build(year: int, country: int, communes: dict[str, tuple[str, int]], lau_names: dict[str, str],
          mutated: set[str], derived: list[tuple[str, list[str], str]], extra: list[tuple] = ()) -> pd.DataFrame:
    """communes: {FSO number: (name, published total)}; lau_names: {LAU 2024 region_id: name};
    mutated: FSO numbers touched by a mutation; derived: [(CHMERGE2025 id, [FSO numbers], name)];
    extra: further (region_id, level, boundary_version, value) rows (cantons, NUTS 2)."""
    if sum(t for _, t in communes.values()) != country:
        raise SystemExit(f"communes {sum(t for _, t in communes.values())} != Switzerland {country}")
    rows = [("CH", "NUTS0", "NUTS2024", country), *extra]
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
    cantons: list[tuple[str, int, list[str]]] = []
    for code, label in regions.items():   # extract order: canton, its districts, its communes, next canton...
        m = ch.COMMUNE_RE.match(label)
        if m:
            if m.group(1) != code.zfill(4)[-4:]:
                raise SystemExit(f"commune code {code} != label {label!r}")
            communes[m.group(1)] = (m.group(2), values[(code, ch.TOTAL)])
            cantons[-1][2].append(m.group(1))
        elif label.startswith("- "):
            cantons.append((label[2:].strip(), values[(code, ch.TOTAL)], []))
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_names = dict(zip(lau["region_id"], lau["name"]))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("CH")]
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    country, mutated = values[(ch.SWITZERLAND, ch.TOTAL)], ch.mutated_communes()
    extra = canton_rows(country, cantons, {n.strip(): r for r, n in zip(n3["region_id"], n3["name"])},
                        dict(zip(links["lau_id"], links["nuts3"])), communes, mutated)
    out = build(ch.YEAR, country, communes, lau_names, mutated, ch.derived_units(), extra)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {ch.YEAR}; by version "
          f"{out.groupby('boundary_version').size().to_dict()}; Switzerland {values[(ch.SWITZERLAND, ch.TOTAL)]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
