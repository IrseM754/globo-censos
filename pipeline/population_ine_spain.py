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

Geography: INE five-digit municipality code -> LAU 2024 ES_<code> (checked one to one). Spain itself (NUTS 0 ES)
gets the published national total. NUTS 3 regions (provinces, and the islands of the Balearic and Canary provinces)
= sum of their municipalities through the GISCO LAU 2024 -> NUTS 2024 table (LAU units nest exactly in NUTS 3, so
nothing is split); NUTS 2 = sum of its NUTS 3 regions. These are newer (1 January 2026) than Eurostat's 1 January
2025, and national files win over the Eurostat ones in build_dev_geojson.load_population. Checks: the municipalities
add up exactly to their provinces and to Spain, as published; every NUTS 3 lies within one province, and a NUTS 3
that is a whole province equals the published province total.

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


def nuts_rows(munis: dict[str, float], provs: dict[str, float], lau_nuts3: dict[str, str]) -> list[dict]:
    """NUTS 3 = sum of its municipalities (lau_nuts3: {LAU id: NUTS 3}), NUTS 2 = sum of its NUTS 3 regions."""
    n3: dict[str, float] = {}
    n3_provs: dict[str, set[str]] = {}
    for k, v in munis.items():
        nid = lau_nuts3.get(f"ES_{k}")
        if nid is None:
            raise SystemExit(f"municipality {k} has no NUTS 3 region")
        n3[nid] = n3.get(nid, 0.0) + v
        n3_provs.setdefault(nid, set()).add(k[:2])
    prov_n3: dict[str, set[str]] = {}
    for nid, ps in n3_provs.items():
        if len(ps) != 1:
            raise SystemExit(f"NUTS 3 {nid} spans provinces {sorted(ps)}")
        prov_n3.setdefault(next(iter(ps)), set()).add(nid)
    for p, nids in prov_n3.items():
        if len(nids) == 1 and abs(n3[next(iter(nids))] - provs[p]) > 0.5:
            raise SystemExit(f"NUTS 3 {nids} != province {p}")
    n2: dict[str, float] = {}
    for nid, v in n3.items():
        n2[nid[:4]] = n2.get(nid[:4], 0.0) + v
    return ([{"region_id": r, "level": "NUTS3", "value": v} for r, v in n3.items()]
            + [{"region_id": r, "level": "NUTS2", "value": v} for r, v in n2.items()])


def build(year: int, totals: dict[str, float], lau_ids: set[str],
          lau_nuts3: dict[str, str] | None = None) -> pd.DataFrame:
    """totals: {INE code: published Total} ("00" = Spain, two digits = provinces, five digits = municipalities);
    lau_nuts3: {LAU 2024 id: NUTS 2024 NUTS 3 code} (None = municipalities only)."""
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
    if lau_nuts3 is not None:
        nuts = [{"region_id": "ES", "level": "NUTS0", "value": totals["00"]}, *nuts_rows(munis, provs, lau_nuts3)]
        rows += [{"region_id": r["region_id"], "level": r["level"], "boundary_version": "NUTS2024", "year": year,
                  "population": int(r["value"]), "source_id": SOURCE_ID} for r in nuts]
    return (pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
            .reset_index(drop=True))


def totals_es(out: pd.DataFrame) -> float:
    return out.loc[out["region_id"] == "ES", "population"].sum()


def main() -> int:
    df, year = ca.read_table(TABLE)
    t = df[df["category"] == "Total"].copy()
    geo = t["municipality"].where(t["municipality"] != "", t["province"]).where(
        (t["municipality"] != "") | (t["province"] != ""), "00")
    t["geo"] = geo.str.split(" ", n=1).str[0]
    if t["geo"].duplicated().any():
        raise SystemExit(f"table {TABLE}: a region has two totals")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    links = links[links["lau_id"].str.startswith("ES_")]
    out = build(year, dict(zip(t["geo"], t["value"])),
                set(lau.loc[lau["region_id"].str.startswith("ES_"), "region_id"]),
                dict(zip(links["lau_id"], links["nuts3"])))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, year {year}, by level "
          f"{out.groupby('level').size().to_dict()}; Spain {int(totals_es(out))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
