r"""Total population of North Macedonia (SSO estimates, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives North Macedonia at 1 January 2025; the State Statistical Office (SSO, MakStat) publishes
its estimates at 31 December 2025 for the Republic, the 8 statistical regions and the 80 municipalities.

Source: MakStat tables 31122021_MKD_Za_PX, 31122021_Reg_Za_PX and 31122021_Ops_Za_PX (age total, sex total, newest
year), downloaded by pipeline/download_makstat_population.py (data/raw/severna_makedonija/makstat_population/,
SOURCE.md; raw not versioned, Q15).

Geography: every figure is published, nothing is summed except as a check.
  - NUTS 0 `MK` and NUTS 2 `MK00` = the published Republic total (same territory, as the census transform);
  - NUTS 3 MK001-MK008 = the published statistical regions (region code 00x -> MK00x; checked against the English
    NUTS names and against the sum of their municipalities by Eurostat's LAU 2024 -> NUTS 2024 table);
  - LAU 2024 = the published municipalities, matched by Macedonian name to the GISCO LAU catalogue (all 80 must
    match, same rule as transform_makstat_north_macedonia.py).
Checks: regions and municipalities each add up to the Republic exactly.

Writes:
  data/processed/population/severna_makedonija_makstat_population.csv   region_id, level, boundary_version, year,
                                                                         population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_makstat_north_macedonia.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_makstat_north_macedonia import clean  # noqa: E402

SOURCE_ID = "severna_makedonija/makstat_population"
RAW = schema.RAW_DIR / "severna_makedonija" / "makstat_population"
OUT = schema.PROCESSED_DIR / "population" / "severna_makedonija_makstat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
# MakStat region code -> (NUTS 3 code, word that must appear in the English NUTS name)
REGIONS = {"001": ("MK001", "Vardar"), "002": ("MK002", "Eastern"), "003": ("MK003", "Southwestern"),
           "004": ("MK004", "Southeastern"), "005": ("MK005", "Pelagonia"), "006": ("MK006", "Polog"),
           "007": ("MK007", "Northeastern"), "008": ("MK008", "Skopje")}


def extract(path: Path) -> tuple[int, dict[str, tuple[str, int]]]:
    """(year, {item code: (label, value)}) of a one-dimensional JSON-stat 2 extract (other dimensions size 1)."""
    js = json.loads(path.read_text(encoding="utf-8-sig"))
    big = [d for d, n in zip(js["id"], js["size"]) if n > 1]
    if len(big) > 1:
        raise SystemExit(f"{path.name}: more than one dimension with several items: {big}")
    time = (js.get("role", {}).get("time") or [None])[0]
    years = list(js["dimension"][time]["category"]["index"]) if time in js["dimension"] else []
    if len(years) != 1:
        raise SystemExit(f"{path.name}: expected one year, got {years}")
    if not big:
        return int(years[0]), {"": ("", int(js["value"][0]))}
    cat = js["dimension"][big[0]]["category"]
    items = sorted(cat["index"].items(), key=lambda kv: kv[1])
    return int(years[0]), {code: (clean(cat["label"][code]), int(js["value"][pos])) for code, pos in items}


def lau_catalogue() -> tuple[dict[str, str], dict[str, str]]:
    """({Macedonian name: LAU id}, {LAU id: NUTS 3}) for North Macedonia's LAU 2024 units."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    cat = cat[cat["country"] == "MK"]
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    return ({clean(n): rid for n, rid in zip(cat["name"], cat["region_id"])},
            dict(zip(links["lau_id"], links["nuts3"])))


def nuts3_names() -> dict[str, str]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    reg = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("MK")]
    return dict(zip(reg["region_id"], reg["name_en"]))


def build(year: int, total: int, regions: dict[str, tuple[str, int]], municipalities: dict[str, tuple[str, int]],
          names: dict[str, str], lau_ids: dict[str, str], lau_nuts3: dict[str, str]) -> pd.DataFrame:
    if set(regions) != set(REGIONS):
        raise SystemExit(f"unexpected region codes: {sorted(regions)}")
    n3 = {}
    for code, (_, value) in regions.items():
        nuts, word = REGIONS[code]
        if word not in names.get(nuts, ""):
            raise SystemExit(f"region {code} -> {nuts}: NUTS name {names.get(nuts)!r} lacks {word!r}")
        n3[nuts] = value
    if sum(n3.values()) != total:
        raise SystemExit(f"regions add up to {sum(n3.values())}, not the Republic {total}")
    lau: dict[str, int] = {}
    for label, value in municipalities.values():
        if label not in lau_ids:
            raise SystemExit(f"municipality {label!r} not in the LAU 2024 catalogue")
        lau[lau_ids[label]] = value
    if len(lau) != len(lau_ids):
        raise SystemExit(f"{len(lau)} municipalities matched, the LAU catalogue has {len(lau_ids)}")
    if sum(lau.values()) != total:
        raise SystemExit(f"municipalities add up to {sum(lau.values())}, not the Republic {total}")
    by_region: dict[str, int] = {}
    for rid, v in lau.items():
        by_region[lau_nuts3[rid]] = by_region.get(lau_nuts3[rid], 0) + v
    if by_region != n3:
        raise SystemExit(f"municipal sums by NUTS 3 {by_region} differ from the published regions {n3}")
    rows = ([("MK", "NUTS0", total), ("MK00", "NUTS2", total)] + [(r, "NUTS3", v) for r, v in sorted(n3.items())])
    out = [{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year, "population": pop,
            "source_id": SOURCE_ID} for rid, level, pop in rows]
    out += [{"region_id": rid, "level": "LAU", "boundary_version": "LAU2024", "year": year, "population": pop,
             "source_id": SOURCE_ID} for rid, pop in sorted(lau.items())]
    return pd.DataFrame(out, columns=POP_COLUMNS)


def main() -> int:
    year, rep = extract(RAW / "MKD.en.json")
    y2, regions = extract(RAW / "Reg.en.json")
    y3, municipalities = extract(RAW / "Ops.mk.json")
    if len({year, y2, y3}) != 1:
        raise SystemExit(f"tables of different years: {year}, {y2}, {y3}")
    total = rep[""][1]
    lau_ids, lau_nuts3 = lau_catalogue()
    out = build(year, total, regions, municipalities, nuts3_names(), lau_ids, lau_nuts3)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; North Macedonia {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
