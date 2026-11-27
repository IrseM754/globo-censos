r"""Download Germany's population on 31 December by municipality (Destatis Gemeindeverzeichnis, yearly edition) and
write the totals of Germany, its NUTS 2 and NUTS 3 regions.

Phase 0c F2 (QUESTIONS.md Q58.3) with the user request of 2026-11-26: the shares of the Central Register of
Foreigners (31 Dec 2025) are relative to the region's total population, so Germany's population should have the same
date. Eurostat's demo_r_pjanaggr3 gives 1 Jan 2025 at most; the yearly "Gemeindeverzeichnis" extract of Destatis
(GV-ISys, "Gemeinden in Deutschland nach Fläche, Bevölkerung und Postleitzahl am 31.12.YYYY", Zensus 2022 basis)
gives every municipality's population on 31 December. The newest yearly edition is looked for from the current
year down.

Municipalities (record type 60) are written at the LAU level (GISCO LAU 2024, "DE_" + 8-digit key) and added up by
district (Kreis, the first five digits of the official regional key);
each district is matched to its NUTS 2024 region through the GISCO LAU 2024 -> NUTS 2024 table of its municipalities
(data/boundaries/LAU2024.nuts2024.csv, "DE_" + 8-digit municipality key), which must give one NUTS 3 code per
district. NUTS 2 = sum of its NUTS 3 regions; Germany = sum of all. Only additions of published counts.

LAU 2024 polygons show the municipalities as of 1 January 2024, so the edition of 31 December 2023 is downloaded too,
only as the reference for territorial changes since then: a municipality gets the newest population only if its key
is in LAU 2024 and in both editions and its published area (km2) changed by at most 1 %. The populations of the two
editions are not compared: the 2023 edition is not on the Zensus 2022 basis (Friedland, same 75.87 km2: 14 544 ->
9 060). Merged or split municipalities keep no population: their LAU 2024 polygon no longer matches the figure, and
nothing is reallocated.

Writes:
  data/raw/deutschland/destatis_gv_population/<DDMMYYYY>_Auszug_GV.xlsx (+ SOURCE.md)
  data/raw/deutschland/destatis_gv_population/31122023_Auszug_GV.xlsx (reference for territorial changes)
  data/processed/population/deutschland_destatis_gv.csv   region_id, level, boundary_version, year, population,
                                                          source_id  (NUTS 0/2/3 and LAU)
These rows replace Eurostat's for the same regions (build_dev_geojson.load_population: national files win).

Usage:
  .venv\Scripts\python.exe pipeline/download_destatis_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/destatis_gv_population"
BASE = ("https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/Archiv/"
        "GVAuszugJ/3112{year}_Auszug_GV.xlsx?__blob=publicationFile")
RAW = schema.RAW_DIR / "deutschland" / "destatis_gv_population"
OUT = schema.PROCESSED_DIR / "population" / "deutschland_destatis_gv.csv"
BOUNDARY_VERSION = "NUTS2024"
LAU_VERSION = "LAU2024"
REFERENCE_YEAR = 2023   # edition matching the LAU 2024 territorial status (1 January 2024)
AREA_CHANGE = 0.01      # relative change of the published area since the reference = territorial change
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# Destatis — Gemeindeverzeichnis, municipalities by area and population on 31 December {year}

- **URL**: {url}
- **Publisher**: Statistisches Bundesamt (Destatis), on behalf of the statistical offices of the Federation and the
  Länder; GV-ISys yearly edition "Gemeinden in Deutschland nach Fläche, Bevölkerung und Postleitzahl am
  31.12.{year} (Jahr)" (sheet "Inhalt": publication month and terms).
- **Download date**: {today}
- **Licence / terms**: "Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe gestattet"
  (reproduction and distribution allowed with the source cited); source: Statistisches Bundesamt (Destatis).
- **Reference date**: 31 December {year}; population on the basis of the 2022 census (Zensus 2022).
- **Use**: total population of Germany, its NUTS 2 and NUTS 3 regions (sums of the municipalities, record type 60,
  by district; districts matched to NUTS 2024 through the GISCO LAU 2024 table). Shown as the region's
  population and as the denominator of the shares of sources that count only foreign residents (user request
  2026-11-26), never mixed into the published breakdowns.
- **File**: `{name}` ({size} bytes, SHA-256 {sha}).
- **Reference edition** (territorial changes since LAU 2024 only, never shown): `{ref_name}` ({ref_size} bytes,
  SHA-256 {ref_sha}), same publication for 31 December {ref_year}.
- **Reproduce**: `pipeline/download_destatis_population.py` -> `data/processed/population/deutschland_destatis_gv.csv`.
"""


def download(year: int) -> bytes | None:
    r = requests.get(BASE.format(year=year), headers=HEADERS, timeout=300)
    return r.content if r.status_code == 200 and r.content.startswith(b"PK") else None


def fetch() -> Path:
    for year in range(dt.date.today().year, REFERENCE_YEAR, -1):
        content = download(year)
        if content is None:
            continue
        ref = download(REFERENCE_YEAR)
        if ref is None:
            raise RuntimeError(f"reference edition {REFERENCE_YEAR} not available")
        RAW.mkdir(parents=True, exist_ok=True)
        name, ref_name = f"3112{year}_Auszug_GV.xlsx", f"3112{REFERENCE_YEAR}_Auszug_GV.xlsx"
        for old in RAW.glob("*.xlsx"):
            if old.name not in (name, ref_name):
                old.unlink()
        (RAW / name).write_bytes(content)
        (RAW / ref_name).write_bytes(ref)
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
            year=year, url=BASE.format(year=year).split("?")[0], today=dt.date.today().isoformat(), name=name,
            size=len(content), sha=hashlib.sha256(content).hexdigest(), ref_name=ref_name, ref_size=len(ref),
            ref_sha=hashlib.sha256(ref).hexdigest(), ref_year=REFERENCE_YEAR), encoding="utf-8")
        print(RAW / name, len(content), "bytes")
        return RAW / name
    raise RuntimeError("no yearly Gemeindeverzeichnis extract found")


def municipalities(path: Path) -> tuple[int, pd.DataFrame]:
    """(year, municipalities with 8-digit key and population)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = next(w for w in wb.worksheets if w.title.startswith("Onlineprodukt_Gemeinden"))
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    title = str(rows[0][0])
    year = int(title.split("am 31.12.")[1][:4])
    # record type 60 = municipality: Land, RB, Kreis, VB, Gem keys in columns 2, 3, 4, 5(VB), 6; population in col 9
    recs = [(f"{r[2]}{r[3]}{r[4]}{r[6]}", r[5], r[9], r[8]) for r in rows if r[0] == "60"]
    df = pd.DataFrame(recs, columns=["ags", "vb", "population", "area"])
    # Areas outside any municipality association listed with association key 9999 and no district (the
    # German-Luxembourg condominium, unincorporated area and coastal waters of Mecklenburg-Vorpommern) have no
    # inhabitants; they are checked to be empty and left out.
    outside = (df["vb"] == "9999") & (df["ags"].str[3:5] == "00")
    if df.loc[outside, "population"].fillna(0).ne(0).any():
        raise ValueError("inhabited area outside the districts")
    df = df.loc[~outside, ["ags", "population", "area"]]
    if df["ags"].str.len().ne(8).any() or df["population"].isna().any():
        raise ValueError("unexpected municipality rows (key length or empty population)")
    return year, df.astype({"population": int})


def totals(year: int, gem: pd.DataFrame) -> pd.DataFrame:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    lau["kreis"] = lau["lau_id"].str[3:8]
    k2n = lau.groupby("kreis")["nuts3"].unique()
    if (k2n.str.len() != 1).any():
        raise ValueError(f"districts in several NUTS 3 regions: {k2n[k2n.str.len() != 1].to_dict()}")
    k2n = k2n.str[0]
    gem["kreis"] = gem["ags"].str[:5]
    missing = sorted(set(gem["kreis"]) - set(k2n.index))
    if missing:
        raise ValueError(f"districts without a NUTS 2024 region: {missing}")
    n3 = gem.groupby(gem["kreis"].map(k2n))["population"].sum()
    n2 = n3.groupby(n3.index.str[:4]).sum()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    de = cat[cat["region_id"].str.startswith("DE")]
    for lvl, s in (("NUTS3", n3), ("NUTS2", n2)):
        want = set(de.loc[de["level"] == lvl, "region_id"])
        if set(s.index) != want:
            raise ValueError(f"{lvl}: regions differ from the NUTS 2024 catalogue: {set(s.index) ^ want}")
    rows = [("DE", "NUTS0", int(gem["population"].sum()))]
    rows += [(r, "NUTS2", int(v)) for r, v in n2.items()] + [(r, "NUTS3", int(v)) for r, v in n3.items()]
    return pd.DataFrame([dict(region_id=r, level=lvl, boundary_version=BOUNDARY_VERSION, year=year, population=v,
                              source_id=SOURCE_ID) for r, lvl, v in rows], columns=POP_COLUMNS)


def lau_rows(year: int, gem: pd.DataFrame, ref: pd.DataFrame, lau_ids: set[str]) -> tuple[pd.DataFrame, list[str]]:
    """Municipalities of LAU 2024 with the newest population; notes on the ones left without (territorial change)."""
    new = gem.set_index("ags")
    old = ref.set_index("ags")
    rows, notes = [], []
    for rid in sorted(lau_ids):
        ags = rid[3:]
        if ags not in new.index or ags not in old.index:
            notes.append(f"{rid}: not in both editions")
            continue
        a_new, a_old = float(new.at[ags, "area"]), float(old.at[ags, "area"])
        if abs(a_new - a_old) > AREA_CHANGE * max(a_old, 0.01):
            notes.append(f"{rid}: area {a_old} -> {a_new} km2, territorial change")
            continue
        rows.append(dict(region_id=rid, level="LAU", boundary_version=LAU_VERSION, year=year,
                         population=int(new.at[ags, "population"]), source_id=SOURCE_ID))
    return pd.DataFrame(rows, columns=POP_COLUMNS), notes


def main(argv: list[str]) -> int:
    path = RAW / max((p.name for p in RAW.glob("*.xlsx")), default="none") if "--offline" in argv else fetch()
    if not path.is_file():
        raise SystemExit(f"no workbook in {RAW}; run without --offline")
    year, gem = municipalities(path)
    ref_year, ref = municipalities(RAW / f"3112{REFERENCE_YEAR}_Auszug_GV.xlsx")
    if ref_year != REFERENCE_YEAR:
        raise ValueError(f"reference edition is for {ref_year}")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(cat.loc[cat["region_id"].str.startswith("DE_"), "region_id"])
    lau, notes = lau_rows(year, gem, ref, lau_ids)
    print(f"LAU: {len(lau)} of {len(lau_ids)} municipalities with population; {len(notes)} left out")
    for n in notes[:60]:
        print("  ", n)
    out = pd.concat([totals(year, gem), lau], ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, len(out), "regions; year", year, "; Germany", out.loc[out["region_id"] == "DE", "population"].iat[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
