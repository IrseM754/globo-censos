r"""Ireland's total population per region (Phase 0c F2), each level with its newest official figure:

- the State and the 8 regions (NUTS 3) from the CSO Population and Migration Estimates, table PEA04 "Estimated
  Population (Persons in April)" (PxStat REST API, JSON-stat 2.0, no key; newest year, both sexes, all ages),
  published in thousands with one decimal and stored in persons (x 1000, i.e. to the nearest 100). NUTS 2 = sum of its
  NUTS 3 regions. Newer than Eurostat demo_r_pjanaggr3 (1 January 2025).
- the 166 local electoral areas (LAU 2024 `IE_<code zero-padded to 8>`) from Census 2022: column T1_1AGETT (total
  population, Theme 1 Table 1) of the SAPS file already downloaded by download_cso_ireland.py (source
  eire/cso_saps2022); the CSO publishes no newer population for them. Never scaled to the estimates.

Regions matched by name with the NUTS 2024 catalogue (the CSO and GISCO use the same names: Border, West, Mid-West,
South-East, South-West, Dublin, Mid-East, Midland); the regions must add up to the State.

Licence: CSO, CC BY 4.0 -> the JSON-stat file is versioned.

Writes:
  data/raw/eire/cso_pea04/PEA04.json + SOURCE.md
  data/processed/population/eire_cso_population.csv
Usage:
  .venv\Scripts\python.exe pipeline/download_cso_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

TABLE = "PEA04"
SOURCE_ID = "eire/cso_pea04"
SAPS_SOURCE_ID = "eire/cso_saps2022"
API = f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{TABLE}/JSON-stat/2.0/en"
RAW = schema.RAW_DIR / "eire" / "cso_pea04"
SAPS = schema.RAW_DIR / "eire" / "cso_saps2022" / "SAPS_2022_CSOLEA270923.csv"
OUT = schema.PROCESSED_DIR / "population" / "eire_cso_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
LICENCE = ("https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (\"Statistical information on this website "
           "is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)\")")

SOURCE_MD = """# CSO — Population and Migration Estimates: estimated population by region, April {year} (Central Statistics Office, Ireland)

- **Publisher**: Central Statistics Office (CSO), Ireland — annual Population and Migration Estimates.
- **Table**: {table} — {label} (https://data.cso.ie/table/{table}), last updated {updated}.
- **API**: {api} (PxStat REST API, JSON-stat 2.0, no key); the whole table saved as-is (years {years}; sex; age
  groups; the State and the 8 regions). Unit: **thousand persons**, one decimal (stored x 1000).
- **Download date**: {today}
- **Licence**: {licence}. Source to cite: Central Statistics Office, Population and Migration Estimates.
- **Reference date**: April {year} (persons in April; newest year of the table).
- **File** (versioned): `{table}.json` ({size} bytes, SHA-256 {sha}).
- **Use** (`pipeline/download_cso_population.py`): total population of the State, its NUTS 3 regions and NUTS 2
  regions (sums), shown as the region's population (Phase 0c F2), never mixed with the map shares. The local
  electoral areas keep the Census 2022 population (SAPS, `eire/cso_saps2022`).
"""


def fetch() -> None:
    r = requests.get(API, timeout=300)
    r.raise_for_status()
    j = r.json()
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{TABLE}.json").write_bytes(r.content)
    years = list(j["dimension"][j["id"][1]]["category"]["index"])
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=max(years), table=TABLE, label=j.get("label", ""), updated=j.get("updated", "?"), api=API,
        years=f"{min(years)}-{max(years)}", today=dt.date.today().isoformat(), licence=LICENCE,
        size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")


def estimates(j: dict) -> tuple[int, dict[str, int]]:
    """(newest year, {region label: persons}) for both sexes and all ages."""
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    labels = [j["dimension"][d]["category"]["label"] for d in dims]
    values = j["value"]
    year = max(int(y) for y in cats[dims.index("TLIST(A1)")])
    out: dict[str, int] = {}
    for i, combo in enumerate(itertools.product(*cats)):
        lab = {d: labels[k][c] for k, (d, c) in enumerate(zip(dims, combo))}
        by = dict(zip(dims, combo))
        if by["TLIST(A1)"] != str(year) or values[i] is None:
            continue
        age = next(d for d in dims if lab[d] in ("All ages",) or d.startswith("C02076"))
        sex = next(d for d in dims if d.startswith("C02199"))
        reg = next(d for d in dims if d.startswith("C02196"))
        if lab[age] == "All ages" and lab[sex] == "Both sexes":
            out[lab[reg]] = int(round(values[i] * 1000))   # published in thousands, one decimal
    return year, out


def build(year: int, est: dict[str, int], saps: pd.DataFrame, nuts: pd.DataFrame, lau_ids: set[str]) -> pd.DataFrame:
    n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("IE")]
    by_name = {n.strip(): r for r, n in zip(n3["region_id"], n3["name"])}
    regions = {k: v for k, v in est.items() if k != "State"}
    if set(regions) != set(by_name):
        raise ValueError(f"regions differ from NUTS 2024: {set(regions) ^ set(by_name)}")
    if abs(sum(regions.values()) - est["State"]) > 50 * len(regions):   # rounding to 100 persons
        raise ValueError("regions do not add up to the State")
    rows = [("IE", "NUTS0", "NUTS2024", year, est["State"], SOURCE_ID)]
    rows += [(by_name[k], "NUTS3", "NUTS2024", year, v, SOURCE_ID) for k, v in regions.items()]
    n2: dict[str, int] = {}
    for k, v in regions.items():
        n2[by_name[k][:4]] = n2.get(by_name[k][:4], 0) + v
    rows += [(r, "NUTS2", "NUTS2024", year, v, SOURCE_ID) for r, v in sorted(n2.items())]
    lea = saps[saps["GEOGID"].astype(str).str.fullmatch(r"\d+")]
    ids = "IE_" + lea["GEOGID"].astype(str).str.zfill(8)
    if set(ids) != lau_ids:
        raise ValueError(f"LEAs differ from LAU 2024: {set(ids) ^ lau_ids}")
    state = saps.loc[saps["GEOGID"] == "Ireland", "T1_1AGETT"]
    if len(state) != 1 or int(lea["T1_1AGETT"].sum()) != int(state.iat[0]):
        raise ValueError("SAPS local electoral areas do not add up to the State")
    rows += [(i, "LAU", "LAU2024", 2022, int(v), SAPS_SOURCE_ID) for i, v in zip(ids, lea["T1_1AGETT"])]
    return pd.DataFrame(rows, columns=POP_COLUMNS)


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        fetch()
    year, est = estimates(json.loads((RAW / f"{TABLE}.json").read_text(encoding="utf-8")))
    saps = pd.read_csv(SAPS, encoding="cp1252", usecols=["GEOGID", "T1_1AGETT"])
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(cat.loc[cat["region_id"].str.startswith("IE_"), "region_id"])
    out = build(year, est, saps, nuts, lau_ids)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "State", est["State"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
