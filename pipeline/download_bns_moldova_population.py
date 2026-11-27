r"""Download the usually resident population of Moldova and its raions on 1 January (BNS statbank, PxWeb).

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Moldova is
outside NUTS, so Eurostat gives no regional figure; the National Bureau of Statistics publishes the usually resident
population on 1 January by district.

Table POP010400rclreg "Usually resident population by districts, age groups, areas and sex, as of January 1"
(statbank.statistica.md, English edition, no key). Query: age groups = total, areas = whole country, sex = total,
every district, newest year. JSON-stat 2.

Geography (MDRAI2020 raions, transform_boundaries_moldova_raions.py): 35 units = the raions, the municipalities of Chisinau
and Balti and ATU Gagauzia, matched by name (diacritics removed; â/î -> i, the BNS statbank spelling: "Hincesti" =
Hânceşti); the development regions Nord / Centru / Sud are not units of the map and are left out. "Whole country"
-> MDADM2024 `MD` (the enumerated territory: every unit but Bender and the Left Bank). The BNS does not estimate the
population of the Left Bank of the Dniester (MD-SN) nor of Bender (MD-BD): both stay without a population. The units
must add up exactly to the published whole-country figure (a check only).

Licence: BNS terms of use — CC BY 4.0: the raw extract is versioned.

Writes:
  data/raw/moldova/bns_population/POP010400rclreg_<year>.json + SOURCE.md
  data/processed/population/moldova_bns_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_bns_moldova_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "moldova/bns_population"
TABLE_URL = ("https://statbank.statistica.md/PxWeb/api/v1/en/20%20Populatia%20si%20procesele%20demografice/"
             "POP010/POPro/POP010400rclreg.px")
PAGE = ("https://statbank.statistica.md/PxWeb/pxweb/en/20%20Populatia%20si%20procesele%20demografice/"
        "20%20Populatia%20si%20procesele%20demografice__POP010__POPro/POP010400rclreg.px/")
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "moldova" / "bns_population"
OUT = schema.PROCESSED_DIR / "population" / "moldova_bns_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
UNIT_DIM, TIME_DIM = "Raioane", "Ani"
TOTAL_LABEL = "Whole country"
DEVELOPMENT_REGIONS = {"Nord", "Centru", "Sud"}
NOT_ESTIMATED = {"MD-SN", "MD-BD"}   # Left Bank and Bender: no BNS estimate

SOURCE_MD = """# National Bureau of Statistics of the Republic of Moldova — usually resident population by districts, 1 January {year}

- **Publisher**: Biroul Naţional de Statistică (BNS), statbank.statistica.md.
- **API**: BNS PxWeb, {url} (English edition). Table page: {page}
- **Reference date**: 1 January {year}. Usually resident population (estimate based on the census and on
  vital and migration statistics), without the Left Bank of the Dniester and Bender municipality.
- **Download date**: {date}
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Query**: districts = all, age groups = total, areas = whole country, sex = total, year = {year}. JSON-stat 2.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: raions, Chisinau, Balti and Gagauzia -> MDRAI2020; "Whole country" -> MDADM2024 `MD`. The
  development regions (Nord, Centru, Sud) are left out. No figure for the Left Bank (MD-SN) nor Bender (MD-BD).
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_bns_moldova_population.py` → `data/processed/population/moldova_bns_population.csv`.
"""


def norm(name: str) -> str:
    """Comparable name: no "Mun."/"U.T.A." prefix, dots and spaces dropped, diacritics removed, â/î -> i."""
    s = name.strip().lstrip(".").lower().replace("â", "i").replace("î", "i")
    for prefix in ("municipiul", "mun.", "u.t.a."):
        s = s.removeprefix(prefix)
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return "".join(c for c in s if c.isalnum())


def catalog() -> dict[str, str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "MDRAI2020.regions.csv", dtype=str)
    return {norm(n): rid for rid, n in zip(cat["region_id"], cat["name"]) if rid not in NOT_ESTIMATED}


def query(year: str) -> dict:
    sel = lambda code, vals: {"code": code, "selection": {"filter": "item", "values": vals}}  # noqa: E731
    return {"query": [{"code": UNIT_DIM, "selection": {"filter": "all", "values": ["*"]}},
                      sel("Grupe de varsta", ["0"]), sel(TIME_DIM, [year]), sel("Medii", ["0"]), sel("Sexe", ["0"])],
            "response": {"format": "json-stat2"}}


def download() -> Path:
    meta = requests.get(TABLE_URL, headers=HEADERS, timeout=60)
    meta.raise_for_status()
    year = next(v for v in meta.json()["variables"] if v["code"] == TIME_DIM)["values"][-1]
    r = requests.post(TABLE_URL, json=query(year), headers=HEADERS, timeout=120)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"POP010400rclreg_{year}.json"
    path.write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, url=TABLE_URL, page=PAGE, date=dt.date.today().isoformat(), file=path.name,
        size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    return path


def parse(ds: dict, units: dict[str, str]) -> pd.DataFrame:
    """JSON-stat 2 with every dimension but the district single-valued -> MDRAI2020 + MDADM2024 population rows."""
    ids, size = ds["id"], ds["size"]
    for dim, n in zip(ids, size):
        if dim != UNIT_DIM and n != 1:
            raise SystemExit(f"{dim}: {n} values, expected 1")
    year = int(next(iter(ds["dimension"][TIME_DIM]["category"]["label"])))
    cat = ds["dimension"][UNIT_DIM]["category"]
    total, rows = None, []
    for code, i in cat["index"].items():
        label = cat["label"][code].strip()
        v = ds["value"][i]
        if not isinstance(v, (int, float)) or v < 0:
            raise SystemExit(f"{label}: unexpected value {v!r}")
        if label == TOTAL_LABEL:
            total = int(v)
        elif label not in DEVELOPMENT_REGIONS:
            rid = units.get(norm(label))
            if rid is None:
                raise SystemExit(f"district {label!r} not in MDRAI2020")
            rows.append({"region_id": rid, "level": "raion", "boundary_version": "MDRAI2020", "population": int(v)})
    if total is None:
        raise SystemExit("no whole-country figure in the extract")
    got = {r["region_id"] for r in rows}
    if got != set(units.values()) or len(got) != len(rows):
        raise SystemExit(f"districts do not match the catalogue: missing {sorted(set(units.values()) - got)}")
    if sum(r["population"] for r in rows) != total:
        raise SystemExit(f"districts add up to {sum(r['population'] for r in rows)}, whole country {total}")
    rows.insert(0, {"region_id": "MD", "level": "NUTS0", "boundary_version": "MDADM2024", "population": total})
    df = pd.DataFrame(rows)
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS]


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("POP010400rclreg_*.json"))
        if not files:
            print(f"Missing extract in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    df = parse(json.loads(path.read_bytes().decode("utf-8-sig")), catalog())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} units, 1 Jan {df['year'].iloc[0]}, "
          f"whole country {df['population'].iloc[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
