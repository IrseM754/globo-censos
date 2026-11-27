r"""Download the total population of Andorra's parishes (Departament d'Estadística) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Andorra is
outside NUTS, so Eurostat gives no regional figure; the Departament d'Estadística del Govern d'Andorra publishes the
yearly population by parish (division 798 "Població per parròquia", source "Comuns i entitats vinculades").

Public statistics API (JSON-stat 2, no key), Catalan and English editions; the newest year of the table is used.
The same table is already read by transform_estadistica_andorra.py as the totals check of the nationality and
place-of-birth modes; this script only writes the population field.

Geography: the seven parishes -> ADPAR2007 (AD-02 ... AD-08), matched by the series code (last two digits of
SCODIEXTENDED, fixed by the publisher) and checked against the parish name of the label; the TOTAL series is only
used to check that the parishes add up exactly (there is no country polygon for Andorra).

Licence: no licence statement found (as for the other Andorra tables, QUESTIONS.md Q39): the raw extracts are NOT
versioned; the figures are shown citing the Departament d'Estadística.

Writes:
  data/raw/andorra/estadistica_population/division_798.<ca|en>.json (not versioned) + SOURCE.md
  data/processed/population/andorra_estadistica_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_estadistica_andorra_population.py [--offline]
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

SOURCE_ID = "andorra/estadistica_population"
DIVISION = 798
API = ("https://sig.govern.ad/Sigdde.Public/estadistiquesdades/api/data?file=json-stat&idDivision={div}"
       "&startDate=2000&endDate={end}&language={lang}")
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "andorra" / "estadistica_population"
OUT = schema.PROCESSED_DIR / "population" / "andorra_estadistica_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
SERIES_DIM, TIME_DIM = "SCODIEXTENDED", "TIME_PERIOD"
TOTAL_SUFFIX = "01"
# last two digits of the series code -> ADPAR2007 region_id (the publisher's parish order differs from ISO 3166-2)
PARISHES = {"02": "AD-02", "03": "AD-03", "04": "AD-05", "05": "AD-04", "06": "AD-07", "07": "AD-06", "08": "AD-08"}

SOURCE_MD = """# Departament d'Estadística (Andorra) — total population by parish, {year}

- **Publisher**: Departament d'Estadística, Govern d'Andorra (data source stated in the table: "Comuns i entitats
  vinculades", the parish councils).
- **API**: public statistics API, https://sig.govern.ad/Sigdde.Public/estadistiquesdades/api/data (documentation:
  https://www.estadistica.ad/portal/apps/sites/#/estadistica-ca/pages/api-data-query); GET, no key, JSON-stat 2.
- **Table**: division {div} "Població per parròquia" / "Total population by parish", yearly; newest year **{year}**
  (table last updated {updated}).
- **Reference date**: year {year} (yearly figure; the table does not state the day).
- **Download date**: {date}
- **Licence**: no licence statement found (as for the other Andorra tables, QUESTIONS.md Q39): raw extracts **not
  versioned**, regenerate them with `pipeline/download_estadistica_andorra_population.py`. Source cited as:
  Departament d'Estadística del Govern d'Andorra.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the seven parishes -> ADPAR2007. Checked: the parishes add up exactly to the published total
  ({total}).
- **Files**:
{files}
- **Reproduce**: `pipeline/download_estadistica_andorra_population.py` →
  `data/processed/population/andorra_estadistica_population.csv`.
"""


def fold(text: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))
    return "".join(c for c in s if c.isalnum())


def catalog() -> dict[str, str]:
    """{region_id: parish name} of ADPAR2007."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "ADPAR2007.regions.csv", dtype=str)
    return dict(zip(cat["region_id"], cat["name"]))


def download() -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    lines, paths = [], {}
    for lang in ("ca", "en"):
        url = API.format(div=DIVISION, end=dt.date.today().year, lang=lang)
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        json.loads(r.content)   # must be JSON
        path = RAW / f"division_{DIVISION}.{lang}.json"
        path.write_bytes(r.content)
        paths[lang] = path
        lines.append(f"  - `{path.name}` — {url} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
    ds = load(paths["ca"])
    df = parse(ds, catalog())
    total = series(ds)[TOTAL_SUFFIX][1]
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=int(df["year"].iloc[0]), div=DIVISION, updated=ds.get("updated", "?")[:10],
        date=dt.date.today().isoformat(), total=total, files="\n".join(lines)), encoding="utf-8")
    return paths["ca"]


def load(path: Path) -> dict:
    return json.loads(path.read_bytes().decode("utf-8-sig"))


def series(ds: dict) -> dict[str, tuple[str, int]]:
    """{last two digits of the series code: (label, value of the newest year)} plus {"year": ("", newest year)}."""
    dims, sizes = ds["id"], ds["size"]
    for dim, n in zip(dims, sizes):
        if dim not in (SERIES_DIM, TIME_DIM) and n != 1:
            raise SystemExit(f"{dim}: {n} values, expected 1")
    if dims.index(SERIES_DIM) > dims.index(TIME_DIM):
        raise SystemExit("unexpected dimension order")
    times = ds["dimension"][TIME_DIM]["category"]["index"]
    n_time = sizes[dims.index(TIME_DIM)]
    year = max(times, key=int)
    cat = ds["dimension"][SERIES_DIM]["category"]
    out = {}
    for code, i in cat["index"].items():
        v = ds["value"][i * n_time + times[year]]
        if not isinstance(v, (int, float)) or v < 0:
            raise SystemExit(f"{code}: unexpected value {v!r} for {year}")
        out[code[-2:]] = (cat["label"][code], int(v))
    out["year"] = ("", int(year))
    return out


def parse(ds: dict, parishes: dict[str, str]) -> pd.DataFrame:
    s = series(ds)
    year = s.pop("year")[1]
    if TOTAL_SUFFIX not in s:
        raise SystemExit("no TOTAL series")
    total = s.pop(TOTAL_SUFFIX)[1]
    if set(s) != set(PARISHES):
        raise SystemExit(f"unexpected series {sorted(s)}")
    rows = []
    for suffix, (label, v) in s.items():
        rid = PARISHES[suffix]
        name = label.rsplit(". ", 1)[-1]
        if fold(name) != fold(parishes[rid]):
            raise SystemExit(f"series {suffix} {label!r} is not {rid} {parishes[rid]!r}")
        rows.append({"region_id": rid, "level": "parish", "boundary_version": "ADPAR2007", "population": v})
    if {r["region_id"] for r in rows} != set(parishes):
        raise SystemExit("parishes missing")
    if sum(r["population"] for r in rows) != total:
        raise SystemExit(f"parishes add up to {sum(r['population'] for r in rows)}, TOTAL {total}")
    df = pd.DataFrame(rows).sort_values("region_id")
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS].reset_index(drop=True)


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        path = RAW / f"division_{DIVISION}.ca.json"
        if not path.exists():
            print(f"Missing extract {path}; run without --offline")
            return 1
    else:
        path = download()
    df = parse(load(path), catalog())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} parishes, {df['year'].iloc[0]}, total {df['population'].sum()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
