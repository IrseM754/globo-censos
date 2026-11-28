r"""Download Kosovo's estimated population on 31 December by municipality (KAS ASKdata) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
publishes no regional population for Kosovo; the Kosovo Agency of Statistics (KAS) publishes yearly estimates.

Table tab03 "Total Estimated Kosovo Population" (ASKdata PxWeb, folder Population / Estimate, projection and
structure of population / Population estimate; no key), variable "Kosovo's total population estimated (31 December
of the chosen year)", every municipality and the KOSOVA row, newest year. (tab001 "Estimated data by municipality"
holds the same figures without stating the reference date.) JSON-stat 2.

Geography: the 38 municipalities -> XKMUN2017 `XK_<nn>` (the KAS item order = the 2-digit KAS code, as in
transform_kas_kosovo.py; each position is checked against the geometry name, NAME_ALIASES for spelling); the
KOSOVA row -> NUTS 2024 `XK` (NUTS0) and `XK00` (NUTS2), the same territory, as the census. The municipalities add
up to the KOSOVA row only within a few persons (independent rounding of the estimates; checked, tolerance
TOLERANCE); the published figures are written as they are. KAS publishes no figure for the 7 NUTS 2024 regions
(XK001-XK007, the level the census uses for "Regions"): their population is the sum of the published figures of
their municipalities with data/boundaries/XKMUN2017.nuts2024.csv, the same assignment transform_kas_kosovo.py uses to
sum the census (same source and date; only totals of whole municipalities are added, nothing is split).

Licence: none stated by KAS (as for the census tables, download_kas_kosovo.py): the raw extract is NOT versioned;
the figures are shown citing KAS.

Writes:
  data/raw/kosovo/kas_population/tab03_<year>.json (not versioned) + SOURCE.md
  data/processed/population/kosovo_kas_population.csv   region_id, level, boundary_version, year, population, source_id
                                                       (KOSOVA as NUTS0/NUTS2, 7 NUTS3 sums, 38 municipalities)

Usage:
  .venv\Scripts\python.exe pipeline/download_kas_population.py [--offline]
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

SOURCE_ID = "kosovo/kas_population"
TABLE_URL = ("https://askdata.rks-gov.net/api/v1/en/ASKdata/Population/"
             "Estimate,%20projection%20and%20structure%20of%20population/Population%20estimate/tab03.px")
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "kosovo" / "kas_population"
OUT = schema.PROCESSED_DIR / "population" / "kosovo_kas_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
YEAR_DIM, UNIT_DIM, VAR_DIM = "Viti", "Komuna", "Variabla"
VAR_TEXT = "31 December of the chosen year"
COUNTRY_LABELS = {"Kosova", "Total"}   # tab03 writes "Total", tab001 "Kosova"
COUNTRY_REGIONS = {"XK": "NUTS0", "XK00": "NUTS2"}
TOLERANCE = 10   # persons: municipalities vs KOSOVA row (independently rounded estimates)
NAME_ALIASES = {"zvecan": "zveqan", "mitrovicaev": "mitroviceeveriut", "mitroviceeveri": "mitroviceeveriut"}

SOURCE_MD = """# KAS — estimated population of Kosovo by municipality, 31 December {year}

- **Publisher**: Kosovo Agency of Statistics (KAS / ASK).
- **API**: ASKdata PxWeb, {url} (table tab03 "Total Estimated Kosovo Population", English edition, no key).
- **Reference date**: 31 December {year} (variable "Kosovo's total population estimated (31 December of the chosen
  year)"). Table last updated {updated}.
- **Download date**: {date}
- **Licence**: not stated by KAS (as for the census tables): the raw extract is not versioned, regenerate it with
  `pipeline/download_kas_population.py`. Source cited as: Kosovo Agency of Statistics (KAS), population estimates.
- **Query**: every municipality and KOSOVA, year = {year}, variable = population on 31 December. JSON-stat 2.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: 38 municipalities -> XKMUN2017; KOSOVA -> NUTS 2024 XK and XK00. The municipalities add up to the
  KOSOVA row within {tol} persons (independent rounding; checked). KAS publishes no figure for the 7 NUTS 2024
  regions (XK001-XK007): their population is the sum of their municipalities' published figures, with the
  assignment of `data/boundaries/XKMUN2017.nuts2024.csv` (the one used to sum the census 2024 tables).
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_kas_population.py` → `data/processed/population/kosovo_kas_population.csv`.
"""


def norm(name: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", name.lower()) if not unicodedata.combining(c))
    s = "".join(c for c in s if c.isalnum())
    return NAME_ALIASES.get(s, s)


def catalog() -> dict[str, str]:
    """{XK_<nn>: geometry name} of XKMUN2017."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "XKMUN2017.regions.csv", dtype=str)
    return dict(zip(cat["region_id"], cat["name"]))


def download() -> Path:
    meta = requests.get(TABLE_URL, headers=HEADERS, timeout=60)
    meta.raise_for_status()
    variables = {v["code"]: v for v in meta.json()["variables"]}
    years = variables[YEAR_DIM]
    y_code, year = max(zip(years["values"], years["valueTexts"]), key=lambda t: int(t[1]))
    v_code = next(c for c, t in zip(variables[VAR_DIM]["values"], variables[VAR_DIM]["valueTexts"]) if VAR_TEXT in t)
    q = {"query": [{"code": YEAR_DIM, "selection": {"filter": "item", "values": [y_code]}},
                   {"code": VAR_DIM, "selection": {"filter": "item", "values": [v_code]}}],
         "response": {"format": "json-stat2"}}
    r = requests.post(TABLE_URL, json=q, headers=HEADERS, timeout=120)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"tab03_{year}.json"
    path.write_bytes(r.content)
    # the "updated" field of the JSON-stat answer is stale; the folder listing carries the table's update date
    folder = requests.get(TABLE_URL.rsplit("/", 1)[0] + "/", headers=HEADERS, timeout=60)
    folder.raise_for_status()
    updated = next((t.get("updated", "?") for t in folder.json() if t.get("id") == "tab03.px"), "?")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, url=TABLE_URL, updated=updated, date=dt.date.today().isoformat(), tol=TOLERANCE, file=path.name,
        size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    return path


def parse(ds: dict, units: dict[str, str]) -> pd.DataFrame:
    for dim, n in zip(ds["id"], ds["size"]):
        if dim != UNIT_DIM and n != 1:
            raise SystemExit(f"{dim}: {n} values, expected 1")
    if VAR_TEXT not in next(iter(ds["dimension"][VAR_DIM]["category"]["label"].values())):
        raise SystemExit("the extract is not the population on 31 December")
    year = int(next(iter(ds["dimension"][YEAR_DIM]["category"]["label"].values())))
    cat = ds["dimension"][UNIT_DIM]["category"]
    labels = sorted(((i, cat["label"][code]) for code, i in cat["index"].items()))
    total, rows = None, []
    for pos, label in labels:
        v = ds["value"][pos]
        if not isinstance(v, (int, float)) or v < 0:
            raise SystemExit(f"{label}: unexpected value {v!r}")
        if label.strip() in COUNTRY_LABELS:
            total = int(v)
            continue
        rid = f"XK_{pos + 1:02d}"
        if rid not in units or norm(units[rid]) != norm(label):
            raise SystemExit(f"position {pos} {label!r} does not match {rid} {units.get(rid)!r}")
        rows.append({"region_id": rid, "level": "municipality", "boundary_version": "XKMUN2017", "population": int(v)})
    if {r["region_id"] for r in rows} != set(units):
        raise SystemExit(f"municipalities missing: {sorted(set(units) - {r['region_id'] for r in rows})}")
    if total is None:
        raise SystemExit("no KOSOVA row")
    if abs(sum(r["population"] for r in rows) - total) > TOLERANCE:
        raise SystemExit(f"municipalities add up to {sum(r['population'] for r in rows)}, KOSOVA {total}")
    country = [{"region_id": rid, "level": lvl, "boundary_version": "NUTS2024", "population": total}
               for rid, lvl in COUNTRY_REGIONS.items()]
    df = pd.DataFrame(country + rows)
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS]


def nuts3_rows(df: pd.DataFrame, corr: dict[str, str]) -> pd.DataFrame:
    """The 7 NUTS 2024 regions as sums of the published municipality figures (KAS has no regional figure)."""
    mun = df[df["level"] == "municipality"]
    missing = sorted(set(mun["region_id"]) - set(corr))
    if missing:
        raise SystemExit(f"municipalities without NUTS3: {missing}")
    sums = mun.groupby(mun["region_id"].map(corr))["population"].sum()
    out = pd.DataFrame({"region_id": sums.index, "level": "NUTS3", "boundary_version": "NUTS2024",
                        "population": sums.values.astype(int)})
    out["year"] = df["year"].iloc[0]
    out["source_id"] = SOURCE_ID
    return out[POP_COLUMNS]


def correspondence() -> dict[str, str]:
    """{XK_<nn>: NUTS3 2024 code} (XKMUN2017.nuts2024.csv, as in transform_kas_kosovo.py)."""
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "XKMUN2017.nuts2024.csv", dtype=str)
    return dict(zip(corr["region_id"], corr["nuts3"]))


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("tab03_*.json"))
        if not files:
            print(f"Missing extract in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    df = parse(json.loads(path.read_bytes().decode("utf-8-sig")), catalog())
    country, mun = df[df["level"] != "municipality"], df[df["level"] == "municipality"]
    df = pd.concat([country, nuts3_rows(df, correspondence()), mun], ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} units, 31 Dec {df['year'].iloc[0]}, "
          f"KOSOVA {df['population'].iloc[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
