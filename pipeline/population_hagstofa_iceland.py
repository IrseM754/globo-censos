r"""Total population of Iceland and its NUTS regions (Hagstofa, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Iceland's NUTS regions at 1 January 2025; Statistics Iceland publishes 1 January 2026.

Source: table MAN04203 "Population by sex, municipality and citizenship 1 January" of Hagstofa Íslands (National
Registry), already downloaded and versioned by pipeline/download_hagstofa_iceland.py (data/raw/island/hagstofa/,
SOURCE.md). Its citizenship item "Total" (sex = Total) is the total population of each municipality and of Iceland
("Total" region). Nothing new is downloaded: re-run download_hagstofa_iceland.py first to refresh the year.

Geography, as in transform_hagstofa_iceland.py (there are no Icelandic municipalities in the LAU 2024 geometry, so
no municipality row is written): NUTS 0 IS and its single NUTS 2 region IS00 (same territory) get the published
national total; IS001 Höfuðborgarsvæði = sum of the municipalities whose Statistics Iceland number starts with 0 or 1
(the capital-region block), IS002 Landsbyggð = sum of all the others. Municipalities nest in the two regions, so
nothing is split or estimated. Check: the municipalities add up exactly to Iceland. Newer than Eurostat (national
files win in build_dev_geojson.load_population).

Writes:
  data/processed/population/island_hagstofa_man04203.csv   region_id, level, boundary_version, year, population,
                                                            source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_hagstofa_iceland.py
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "island/hagstofa"
RAW = schema.RAW_DIR / "island" / "hagstofa"
TABLE = "MAN04203"
OUT = schema.PROCESSED_DIR / "population" / "island_hagstofa_man04203.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY = "IS"
CAPITAL_PREFIXES = ("0", "1")


def read() -> tuple[int, dict[str, int]]:
    """(year, {region code: total population}) from the citizenship "Total" item, sex Total."""
    j = json.loads((RAW / f"{TABLE}.json").read_text(encoding="utf-8"))
    dims = j["id"]
    if len(dims) != 4 or j["size"][2:] != [1, 1]:
        raise SystemExit(f"{TABLE}: unexpected dimensions {dims} {j['size']}")
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    reg, cit, sex, time = dims
    labels = j["dimension"][cit]["category"]["label"]
    (total,) = [c for c in cats[1] if labels[c].strip().lower() == "total"]
    sex_label = j["dimension"][sex]["category"]["label"][cats[2][0]].strip().lower()
    if sex_label != "total":
        raise SystemExit(f"{TABLE}: sex item is {sex_label!r}, expected 'total'")
    (year,) = cats[3]
    t = df[df[cit] == total].set_index(reg)["value"]
    return int(year), {k: int(v) for k, v in t.items() if pd.notna(v)}


def build(year: int, pops: dict[str, int]) -> pd.DataFrame:
    total = pops[COUNTRY]
    munis = {k: v for k, v in pops.items() if k != COUNTRY}
    if not munis or any(not (len(k) == 4 and k.isdigit()) for k in munis):
        raise SystemExit(f"unexpected municipality codes: {sorted(k for k in munis if not k.isdigit())}")
    if sum(munis.values()) != total:
        raise SystemExit(f"municipalities {sum(munis.values())} != Iceland {total}")
    capital = sum(v for k, v in munis.items() if k.startswith(CAPITAL_PREFIXES))
    rows = [("IS", "NUTS0", total), ("IS00", "NUTS2", total), ("IS001", "NUTS3", capital),
            ("IS002", "NUTS3", total - capital)]
    return pd.DataFrame([{"region_id": r, "level": lvl, "boundary_version": "NUTS2024", "year": year,
                          "population": int(v), "source_id": SOURCE_ID} for r, lvl, v in rows], columns=POP_COLUMNS)


def main() -> int:
    year, pops = read()
    out = build(year, pops)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}; "
          f"{dict(zip(out['region_id'], out['population']))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
