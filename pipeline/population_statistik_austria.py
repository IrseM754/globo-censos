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

NUTS 2024: the same sheet publishes Austria ("AT") and its NUTS 2 and NUTS 3 regions (codes AT11, AT111...), which
are written as published (NUTS 0/2/3; the codes must exist in data/boundaries/NUTS2024.regions.csv). Check: every
published NUTS 3 total equals the sum of its municipalities through the GISCO LAU 2024 -> NUTS 2024 table (the merged
Fürstenfeld through its former LAU 2024 units, all in one NUTS 3), and every NUTS 2 the sum of its NUTS 3. These are
newer than Eurostat's NUTS figures (1 January 2025), and national files win over the Eurostat ones in
build_dev_geojson.load_population.

Writes:
  data/processed/population/osterreich_statistik_austria.csv   region_id, level, boundary_version, year, population,
                                                               source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_statistik_austria.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import population_nuts  # noqa: E402
import schema  # noqa: E402
import transform_statistik_austria as at  # noqa: E402

SOURCE_ID = at.SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "osterreich_statistik_austria.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def merged_nuts3(links: dict[str, str]) -> dict[str, str]:
    """{derived unit id: NUTS 3} from the `nuts3` property of ATMERGE2026.geojson (written by
    transform_boundaries_austria_mergers.py from the NUTS 3 of the dissolved LAU 2024 units)."""
    gj = json.loads((schema.BOUNDARIES_DIR / f"{at.DERIVED_VERSION}.geojson").read_text(encoding="utf-8"))
    out = {f["properties"]["region_id"]: f["properties"]["nuts3"] for f in gj["features"]}
    if not set(out.values()) <= set(links.values()):
        raise SystemExit(f"{at.DERIVED_VERSION}: unknown NUTS 3 {out}")
    return out


def build(year: int, totals: dict[str, float], lau_ids: set[str], derived: set[str],
          links: dict[str, str] | None = None, nuts_ids: set[str] | None = None) -> pd.DataFrame:
    """totals: {code: published total} with "AT" (Austria), NUTS codes (AT11, AT111...) and 5-digit municipality
    codes; links: {LAU id (or derived unit id): NUTS 3} and nuts_ids: NUTS 2024 codes (None = municipalities only)."""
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
    if links is not None and nuts_ids is not None:
        sums = {r: v for r, _, v in population_nuts.nuts_sums({f"AT_{k}": v for k, v in munis.items()}, links)}
        published = {k: v for k, v in totals.items() if len(k) in (4, 5) and k[:2] == "AT" and not k.isdigit()}
        if set(published) != set(sums) or any(abs(published[k] - sums[k]) > 0.5 for k in sums):
            raise SystemExit("published NUTS 2/3 totals differ from the sums of their municipalities")
        nuts = {"AT": totals["AT"], **published}
        unknown = sorted(set(nuts) - nuts_ids)
        if unknown:
            raise SystemExit(f"codes not in NUTS 2024: {unknown}")
        rows += [{"region_id": r, "level": f"NUTS{len(r) - 2}", "boundary_version": "NUTS2024", "year": year,
                  "population": int(v), "source_id": SOURCE_ID} for r, v in nuts.items()]
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
    return df.reset_index(drop=True)


def main() -> int:
    path, year = at.workbook()
    sheet = at.SHEETS["citizenship_country"]
    df = pd.read_excel(path, sheet_name=sheet, header=None, engine="odf")
    at.check_headings(df, "citizenship_country")
    code = df[0].astype(str).str.strip()
    data = df[code.str.fullmatch(r"AT(\d{2,3})?|\d{5}")]
    codes = data[0].astype(str).str.strip()
    if codes.duplicated().any():
        raise SystemExit(f"{sheet}: a code appears twice")
    totals = dict(zip(codes, pd.to_numeric(data[at.TOTAL])))
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("LAU2024.regions.csv", f"{at.DERIVED_VERSION}.regions.csv")])
    lau = set(cat.loc[cat["boundary_version"] == "LAU2024", "region_id"])
    derived = set(cat.loc[cat["boundary_version"] == at.DERIVED_VERSION, "region_id"])
    links = population_nuts.lau_nuts3("AT_")
    links.update(merged_nuts3(links))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(year, totals, lau, derived, links, set(nuts["region_id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}, "
          f"by level {out.groupby('level').size().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
