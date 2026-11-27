r"""Download Hungary's resident population by settlement (KSH, "Magyarország helységnévtára", the gazetteer of
Hungary, yearly edition) and write the totals of Hungary, its NUTS 2 and NUTS 3 regions and its settlements
(LAU 2024).

Phase 0c F2 (QUESTIONS.md Q58.3): total population of each region from the newest official population statistic.
The gazetteer download (https://www.ksh.hu/apps/hntr.main, "Letöltés") is one workbook per edition,
`hnt_letoltes_<YYYY>.xlsx`; its sheet "Helységek <YYYY>.01.01." gives, for every settlement on 1 January YYYY, its
KSH code, county, area (hectares) and resident population ("Lakó-népesség"), plus a final "Összesen" (total) row.
The population is at the edition's own date: the 2025 edition adds up to 9 539 502, Eurostat's figure for Hungary
on 1 January 2025. The newest edition is looked for from the current year down.

- Settlements: LAU 2024 `HU_<5-digit KSH code>`. Budapest is one LAU unit (`HU_13578`); its 23 districts
  ("fővárosi kerület") are left out of the sums (Budapest's own row already counts them).
- Counties (megye) = NUTS 3: sum of their settlements, matched to NUTS 2024 through the GISCO LAU 2024 -> NUTS 2024
  table (data/boundaries/LAU2024.nuts2024.csv), which must give one NUTS 3 code per county. NUTS 2 = sum of its
  NUTS 3 regions. Hungary = the "Összesen" row, which must equal the sum of the settlements.
- LAU 2024 polygons show the settlements on 1 January 2024, so the 2024 edition is downloaded too, only as the
  reference for territorial changes: a settlement gets the newest population only if its code is in LAU 2024 and in
  both editions and its published area changed by at most 1 %. Nothing is reallocated.

Licence: the terms of www.ksh.hu could not be found from scripts (the KSH census site is CC BY 4.0, but that page
covers nepszamlalas2022.ksh.hu only), so the workbooks are **not versioned** (CLAUDE.md); regenerate with this
script. Shown citing the source: Központi Statisztikai Hivatal (KSH), Magyarország helységnévtára.

Writes:
  data/raw/magyarorszag/ksh_gazetteer/hnt_letoltes_<YYYY>.xlsx, hnt_letoltes_2024.xlsx (not versioned) + SOURCE.md
  data/processed/population/magyarorszag_ksh_population.csv
Usage:
  .venv\Scripts\python.exe pipeline/download_ksh_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_gazetteer"
URL = "https://www.ksh.hu/docs/helysegnevtar/hnt_letoltes_{year}.xlsx"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_gazetteer"
OUT = schema.PROCESSED_DIR / "population" / "magyarorszag_ksh_population.csv"
REFERENCE_YEAR = 2024   # edition matching the LAU 2024 territorial status (1 January 2024)
AREA_CHANGE = 0.01      # relative change of the published area since the reference = territorial change
DISTRICT = "fővárosi kerület"
BUDAPEST = "HU_13578"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# KSH — Gazetteer of Hungary (Magyarország helységnévtára), settlements on 1 January {year}

- **URL**: {url} (download page: https://www.ksh.hu/apps/hntr.main, "Letöltés").
- **Publisher**: Központi Statisztikai Hivatal (KSH, Hungarian Central Statistical Office).
- **Download date**: {today}
- **Sheet**: "Helységek {year}.01.01." — every settlement with its KSH code, county, area (hectares) and resident
  population ("Lakó-népesség") on 1 January {year}; total row "Összesen" = {total}.
- **Licence**: not verified (the terms of www.ksh.hu could not be found from scripts). Shown citing the source:
  Központi Statisztikai Hivatal, Magyarország helységnévtára. **Raw files not versioned** (CLAUDE.md): regenerate
  with `pipeline/download_ksh_population.py`.
- **Reference date**: 1 January {year}.
- **Files**:
  - `{name}` ({size} bytes, SHA-256 {sha})
  - `{ref_name}` ({ref_size} bytes, SHA-256 {ref_sha}) — edition of 1 January {ref_year}, only the reference for
    territorial changes since LAU 2024, never shown.
- **Use**: total population of Hungary, its NUTS 2 and NUTS 3 regions (sums of the settlements by county) and its
  settlements (LAU 2024), shown as the region's population (Phase 0c F2), never mixed with the map shares.
"""


def download(year: int) -> Path | None:
    r = requests.get(URL.format(year=year), timeout=300)
    if r.status_code == 404 or not r.content.startswith(b"PK"):
        return None
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"hnt_letoltes_{year}.xlsx"
    path.write_bytes(r.content)
    return path


def fetch() -> Path:
    this = dt.date.today().year
    path = next((p for y in range(this + 1, this - 3, -1) if (p := download(y))), None)
    if path is None:
        raise SystemExit("no gazetteer edition found")
    ref = RAW / f"hnt_letoltes_{REFERENCE_YEAR}.xlsx"
    if path != ref and download(REFERENCE_YEAR) is None:
        raise SystemExit("reference edition not found")
    year, df, total = settlements(path)
    a, b = path.read_bytes(), ref.read_bytes()
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, url=URL.format(year=year), today=dt.date.today().isoformat(), total=total, name=path.name,
        size=len(a), sha=hashlib.sha256(a).hexdigest(), ref_name=ref.name, ref_size=len(b),
        ref_sha=hashlib.sha256(b).hexdigest(), ref_year=REFERENCE_YEAR), encoding="utf-8")
    return path


def settlements(path: Path) -> tuple[int, pd.DataFrame, int]:
    """(year, settlements with code/status/county/area/population, published total)."""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    m = re.fullmatch(r"Helységek (\d{4})\.01\.01\.", ws.title.strip())
    if not m:
        raise ValueError(f"unexpected first sheet {ws.title!r}")
    rows = list(ws.iter_rows(values_only=True))
    head = [str(v or "").strip() for v in rows[2]]
    col = {k: head.index(h) for k, h in [("name", "Helység megnevezése"), ("code", "Helység KSH kódja"),
                                          ("status", "Helység jogállása"), ("population", "Lakó-népesség")]}
    col["area"] = next(i for i, h in enumerate(head) if h.startswith("Terület"))
    col["county"] = next(i for i, h in enumerate(head) if h.endswith("egye megnevezése"))   # Megye / Vármegye
    total = next(r[col["population"]] for r in rows if r[0] == "Összesen")
    data = [{k: r[i] for k, i in col.items()} for r in rows[3:] if r[col["code"]]]
    df = pd.DataFrame(data)
    df["status"] = df["status"].astype(str).str.strip()
    return int(m.group(1)), df, int(total)


def build(year: int, df: pd.DataFrame, total: int, ref: pd.DataFrame, lau_ids: set[str],
          lau_nuts: dict[str, str]) -> tuple[pd.DataFrame, list[str]]:
    towns = df[df["status"] != DISTRICT].copy()
    towns["rid"] = "HU_" + towns["code"].astype(str).str.zfill(5)
    if int(towns["population"].sum()) != total:
        raise ValueError(f"settlements {int(towns['population'].sum())} != total {total}")
    # County -> NUTS 3 through the settlements' LAU 2024 codes (Budapest has no county: its own NUTS 3).
    towns["county"] = towns["county"].where(towns["rid"] != BUDAPEST, "Budapest")
    by_county: dict[str, set[str]] = defaultdict(set)
    for c, rid in zip(towns["county"], towns["rid"]):
        if rid in lau_nuts:
            by_county[c].add(lau_nuts[rid])
    if any(len(v) != 1 for v in by_county.values()) or set(by_county) != set(towns["county"]):
        raise ValueError(f"counties not matched to one NUTS 3 each: {dict(by_county)}")
    n3: dict[str, int] = defaultdict(int)
    for c, v in zip(towns["county"], towns["population"]):
        n3[next(iter(by_county[c]))] += int(v)
    if len(set(n3)) != len(by_county):
        raise ValueError("two counties share a NUTS 3 code")
    n2: dict[str, int] = defaultdict(int)
    for r, v in n3.items():
        n2[r[:4]] += v
    rows = [("HU", "NUTS0", "NUTS2024", year, total, SOURCE_ID)]
    rows += [(r, "NUTS2", "NUTS2024", year, v, SOURCE_ID) for r, v in sorted(n2.items())]
    rows += [(r, "NUTS3", "NUTS2024", year, v, SOURCE_ID) for r, v in sorted(n3.items())]
    new = towns.set_index("rid")
    old = ref[ref["status"] != DISTRICT].assign(rid=lambda d: "HU_" + d["code"].astype(str).str.zfill(5)).set_index("rid")
    notes = []
    for rid in sorted(lau_ids):
        if rid not in new.index or rid not in old.index:
            notes.append(f"{rid}: not in both editions")
            continue
        a_new, a_old = float(new.at[rid, "area"]), float(old.at[rid, "area"])
        if abs(a_new - a_old) > AREA_CHANGE * max(a_old, 1.0):
            notes.append(f"{rid}: area {a_old} -> {a_new} ha, territorial change")
            continue
        rows.append((rid, "LAU", "LAU2024", year, int(new.at[rid, "population"]), SOURCE_ID))
    return pd.DataFrame(rows, columns=POP_COLUMNS), notes


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        path = max(RAW.glob("hnt_letoltes_*.xlsx"), key=lambda p: p.name, default=None)
        if path is None:
            raise SystemExit(f"no workbook in {RAW}; run without --offline")
    else:
        path = fetch()
    year, df, total = settlements(path)
    ref_year, ref, _ = settlements(RAW / f"hnt_letoltes_{REFERENCE_YEAR}.xlsx")
    if ref_year != REFERENCE_YEAR:
        raise ValueError(f"reference edition is for {ref_year}")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(cat.loc[cat["region_id"].str.startswith("HU_"), "region_id"])
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    lau_nuts = dict(zip(links["lau_id"], links["nuts3"]))
    out, notes = build(year, df, total, ref, lau_ids, lau_nuts)
    for n in notes:
        print(" ", n)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "Hungary", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
