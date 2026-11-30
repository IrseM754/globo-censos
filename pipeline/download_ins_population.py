r"""Download Romania's usually resident population on 1 January by county (INS TEMPO table POP105A) and write the
totals of Romania, its NUTS 2 development regions and its NUTS 3 counties.

Phase 0c F2 (QUESTIONS.md Q58.3): total population of each region from the newest official population statistic.
POP105A "Populatia rezidenta la 1 ianuarie pe grupe de varsta si varste, sexe si medii de rezidenta, macroregiuni,
regiuni de dezvoltare si judete" of the TEMPO-Online database (http://statistici.insse.ro:8077/tempo-ins/, no key):
the matrix description (`/matrix/POP105A`, JSON) gives the dimension items, and the values come from the `/pivot`
endpoint (CSV) for the newest year, age total, both sexes, urban + rural, every territory. Newer than Eurostat
demo_r_pjanaggr3 (1 January 2025).

Territories matched by name with the NUTS 2024 catalogue (diacritics, case, "Regiunea "/"Municipiul " and spaces
around "-" ignored): the 8 development regions are NUTS 2, the 41 counties and Bucharest are NUTS 3; macroregions
(NUTS 1) are not written. Each region must equal the sum of its counties and the country the sum of all (exact).

Municipalities (LAU) are not written here: TEMPO publishes them only by domicile (POP107D), a different concept from
the usual residence used here; they get the usually resident population of the 2021 census instead
(population_ins_romania_census.py, QUESTIONS.md Q73 = A).

Licence: no reuse licence found for INS data (as for download_ins_romania.py): raw files **not versioned**,
regenerate with this script; shown citing the source (Institutul National de Statistica, TEMPO-Online).

Writes:
  data/raw/romania/ins_pop105a/POP105A.{matrix.json,csv} (not versioned) + SOURCE.md
  data/processed/population/romania_ins_pop105a.csv
Usage:
  .venv\Scripts\python.exe pipeline/download_ins_population.py [--offline]
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

TABLE = "POP105A"
SOURCE_ID = "romania/ins_pop105a"
API = "http://statistici.insse.ro:8077/tempo-ins"
RAW = schema.RAW_DIR / "romania" / "ins_pop105a"
OUT = schema.PROCESSED_DIR / "population" / "romania_ins_pop105a.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# INS — TEMPO-Online POP105A: usually resident population on 1 January by county (Romania)

- **Publisher**: Institutul National de Statistica (INS), Romania — TEMPO-Online database.
- **Table**: {table} — {name}; last update {updated}.
- **API**: {api}/matrix/{table} (dimensions, JSON) and {api}/pivot (values, CSV), no key. Query: age "Total", sex
  "Total", area of residence "Total", every territory, year {year}.
- **Download date**: {today}
- **Licence**: no reuse licence found for INS data; shown citing the source (Institutul National de Statistica,
  TEMPO-Online). **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_ins_population.py`.
- **Reference date**: 1 January {year} (usually resident population).
- **Files**:
{files}
- **Use**: total population of Romania, its development regions (NUTS 2) and counties (NUTS 3), shown as the region's
  population (Phase 0c F2), never mixed with the map shares.
"""


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name.replace("ş", "s").replace("ţ", "t").replace("Ş", "S").replace("Ţ", "T"))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold().strip()
    s = re.sub(r"^(regiunea|municipiul)\s+", "", s)
    return re.sub(r"\s*-\s*", "-", s)


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(f"{API}/matrix/{TABLE}", timeout=120)
    r.raise_for_status()
    j = r.json()
    pick = []
    for d in j["dimensionsMap"]:
        opts, lab = d["options"], d["label"]
        if lab.startswith("Ani"):
            sel = [opts[-1]]
        elif lab.startswith(("Varste", "Sexe", "Medii")):
            sel = [o for o in opts if o["label"].strip().casefold() == "total"]
        else:
            sel = opts
        if not sel:
            raise ValueError(f"no item picked for dimension {lab!r}")
        pick.append(",".join(str(o["nomItemId"]) for o in sel))
    det = j["details"]
    body = {"language": "ro", "encQuery": ":".join(pick), "matCode": TABLE, "matMaxDim": det["matMaxDim"],
            "matUMSpec": det["matUMSpec"], "matRegJ": det.get("matRegJ", 0)}
    p = requests.post(f"{API}/pivot", json=body, timeout=300)
    p.raise_for_status()
    files = {f"{TABLE}.matrix.json": (r.content, f"{API}/matrix/{TABLE}"),
             f"{TABLE}.csv": (p.content, f"{API}/pivot (POST, encQuery {body['encQuery'][:40]}...)")}
    lines = []
    for name, (content, url) in files.items():
        (RAW / name).write_bytes(content)
        lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    year, _ = values(p.content.decode("utf-8"))
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        table=TABLE, name=j["matrixName"], updated=j.get("ultimaActualizare", "?"), api=API, year=year,
        today=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")


def values(text: str) -> tuple[int, list[tuple[str, int]]]:
    """(year, [(territory label, persons)] in the published order)."""
    rows = list(csv.reader(io.StringIO(text), skipinitialspace=True))
    head = [h.strip() for h in rows[0]]
    t, y, v = (next(i for i, h in enumerate(head) if h.startswith(k)) for k in ("Macroregiuni", "Ani", "Valoare"))
    years = {int(re.search(r"\d{4}", r[y]).group()) for r in rows[1:] if r}
    if len(years) != 1:
        raise ValueError(f"expected one year, got {years}")
    return years.pop(), [(r[t].strip(), int(r[v])) for r in rows[1:] if r]


def build(year: int, vals: list[tuple[str, int]], nuts: pd.DataFrame) -> pd.DataFrame:
    ro = nuts[nuts["region_id"].str.startswith("RO") & nuts["level"].isin(["NUTS2", "NUTS3"])]
    by_name = {(lvl, norm(n)): r for r, lvl, n in zip(ro["region_id"], ro["level"], ro["name"])}
    total = next(v for n, v in vals if n == "TOTAL")
    out: dict[str, tuple[str, int]] = {}
    for n, v in vals:
        if n == "TOTAL" or n.startswith("MACROREGIUNEA"):
            continue
        lvl = "NUTS2" if n.startswith("Regiunea") else "NUTS3"
        rid = by_name.get((lvl, norm(n)))
        if rid is None or rid in out:
            raise ValueError(f"territory {n!r} not matched to one {lvl} region")
        out[rid] = (lvl, v)
    if {r for r, (lvl, _) in out.items()} != set(ro["region_id"]):
        raise ValueError(f"regions differ from NUTS 2024: {set(out) ^ set(ro['region_id'])}")
    n2: dict[str, int] = defaultdict(int)
    for r, (lvl, v) in out.items():
        if lvl == "NUTS3":
            n2[r[:4]] += v
    for r, (lvl, v) in out.items():
        if lvl == "NUTS2" and v != n2[r]:
            raise ValueError(f"{r}: region {v} != counties {n2[r]}")
    if sum(n2.values()) != total:
        raise ValueError("country total != counties")
    rows = [("RO", "NUTS0", "NUTS2024", year, total, SOURCE_ID)]
    rows += [(r, lvl, "NUTS2024", year, v, SOURCE_ID) for r, (lvl, v) in sorted(out.items())]
    return pd.DataFrame(rows, columns=POP_COLUMNS)


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        fetch()
    year, vals = values((RAW / f"{TABLE}.csv").read_text(encoding="utf-8"))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(year, vals, nuts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "Romania", out["population"].iat[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
