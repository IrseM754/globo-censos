r"""Download Lithuania's resident population at the beginning of the year by municipality (Statistics Lithuania, State
Data Agency; population register statistics) and write the totals of Lithuania, its NUTS 2 regions, its 10 counties
(NUTS 3) and its 60 municipalities (LAU 2024).

Phase 0c, F2 (QUESTIONS.md Q58.3): total population of each region from the newest official population statistic.
Dataflow S3R167_M3010202 ("Resident population at the beginning of the year" by sex, age and municipality, regional:
`DS_REGIONAL` = T) of the public SDMX 2.1 REST API of the Official Statistics Portal (no key). Values used: newest
year, sex = "Males and females" (0), age = total (g000g999). Territories as in transform_lsd_lithuania.py (same
codes: 00 country, LT01/LT02, counties by Lithuanian name, municipalities LT_<code> checked against the GISCO name),
and each county must equal the sum of its municipalities, the country the sum of all (exact).

Licence not verified (the portal answers Cloudflare 403 to scripts), as for the other Lithuanian sources: raw files
not versioned (CLAUDE.md), regenerate with this script.

Writes:
  data/raw/lietuva/lsd_population/S3R167_M3010202.{structure,data}.xml (not versioned) + SOURCE.md
  data/processed/population/lietuva_lsd_population.csv
Usage:
  .venv\Scripts\python.exe pipeline/download_lsd_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_lsd_lithuania_register as reg  # noqa: E402  (API URL and retrying GET)
import schema  # noqa: E402
import transform_lsd_lithuania as tl  # noqa: E402  (codelists, observations, territories)

SOURCE_ID = "lietuva/lsd_population"
FLOW, STRUCTURE = "S3R167_M3010202", "M3010202"
TERR, SEX, AGE = "savivaldybesRegdb", "Lytis", "Demogr_amziusM1411"
RAW = schema.RAW_DIR / "lietuva" / "lsd_population"
OUT = schema.PROCESSED_DIR / "population" / "lietuva_lsd_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year by municipality

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, {api}:
  `/datastructure/LSD/{structure}?references=children` (structure and codelists) and
  `/data/{flow}?startPeriod={start}` (SDMX-ML 2.1 generic data).
- **Dataflow**: {flow}, indicator S3R167 "Resident population at the beginning of the year" by sex, age and
  municipality (country, 2 NUTS 2 regions, 10 counties, 60 municipalities); last update {updated}.
- **Download date**: {date}
- **Reference date**: 1 January {year} (newest year); sex "Males and females", age total.
- **Licence**: not verified — the terms page is on the portal, not reachable from scripts. Figures are shown citing
  the source: State Data Agency (Statistics Lithuania), Official Statistics Portal. **Raw files not versioned**
  (CLAUDE.md): regenerate with `pipeline/download_lsd_population.py`.
- **Files**:
{files}
- **Use**: total population of Lithuania, its NUTS 2 regions, counties (NUTS 3) and municipalities (LAU 2024), shown
  as the region's population (Phase 0c F2), never mixed with the map shares.
"""


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    start = dt.date.today().year - 1
    files = {
        f"{FLOW}.structure.xml": f"{reg.API}/datastructure/LSD/{STRUCTURE}?references=children",
        f"{FLOW}.data.xml": f"{reg.API}/data/{FLOW}?startPeriod={start}",
    }
    lines = []
    for name, url in files.items():
        content = reg.get(url)
        (RAW / name).write_bytes(content)
        lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    data = (RAW / f"{FLOW}.data.xml").read_text(encoding="utf-8")
    updated = data.split('id="DS_LAST_UPDATE" value="', 1)[1].split('"', 1)[0] if "DS_LAST_UPDATE" in data else "?"
    year = max(int(k["LAIKOTARPIS"]) for k, _, _ in tl.observations(RAW / f"{FLOW}.data.xml"))
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        api=reg.API, structure=STRUCTURE, flow=FLOW, start=start, updated=updated, date=dt.date.today().isoformat(),
        year=year, files="\n".join(lines)), encoding="utf-8")


def totals() -> tuple[int, dict[str, int]]:
    """(year, {territory code: population}) for the newest year, both sexes, all ages."""
    obs = tl.observations(RAW / f"{FLOW}.data.xml")
    year = max(int(k["LAIKOTARPIS"]) for k, _, _ in obs)
    out: dict[str, int] = {}
    for key, value, _ in obs:
        if key["LAIKOTARPIS"] == str(year) and key[SEX] == "0" and key[AGE] == "g000g999":
            if value is None:   # former units in the codelist (e.g. 51 Marijampole d. mun.) have no value
                continue
            if key[TERR] in out:
                raise ValueError(f"repeated total for territory {key[TERR]}")
            out[key[TERR]] = int(value)
    return year, out


def build(year: int, values: dict[str, int], terr: dict[str, tuple[str, str, str]],
          lau_nuts: dict[str, str]) -> pd.DataFrame:
    if set(values) != set(terr):
        raise ValueError(f"territories differ: {set(values) ^ set(terr)}")
    sums: dict[str, int] = defaultdict(int)
    for code, (rid, lvl, _) in terr.items():
        if lvl == "LAU":
            sums[lau_nuts[rid]] += values[code]
    for code, (rid, lvl, _) in terr.items():
        if lvl == "NUTS3" and values[code] != sums[rid]:
            raise ValueError(f"{rid}: county {values[code]} != municipalities {sums[rid]}")
        if lvl == "NUTS0" and values[code] != sum(sums.values()):
            raise ValueError("country total != municipalities")
        if lvl == "NUTS2" and values[code] != sum(v for n3, v in sums.items() if n3.startswith(rid)):
            raise ValueError(f"{rid}: region total != its counties")
    return pd.DataFrame([dict(region_id=rid, level=lvl, boundary_version=bv, year=year, population=values[code],
                              source_id=SOURCE_ID) for code, (rid, lvl, bv) in terr.items()], columns=POP_COLUMNS)


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        fetch()
    year, values = totals()
    # Only the units with a value in the newest year (the codelist keeps former municipalities).
    codes = {c: n for c, n in tl.codelists(RAW / f"{FLOW}.structure.xml")[TERR].items() if c in values}
    lau_nuts = tl.lau_to_nuts3()
    terr = tl.territories(codes, tl.catalog(), lau_nuts)
    out = build(year, values, terr, lau_nuts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "Lithuania", values[tl.COUNTRY])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
