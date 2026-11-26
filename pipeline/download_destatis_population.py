r"""Download Germany's population on 31 December by municipality (Destatis Gemeindeverzeichnis, yearly edition) and
write the totals of Germany, its NUTS 2 and NUTS 3 regions.

Phase 0c F2 (QUESTIONS.md Q58.3) with the user request of 2026-11-26: the shares of the Central Register of
Foreigners (31 Dec 2025) are relative to the region's total population, so Germany's population should have the same
date. Eurostat's demo_r_pjanaggr3 gives 1 Jan 2025 at most; the yearly "Gemeindeverzeichnis" extract of Destatis
(GV-ISys, "Gemeinden in Deutschland nach Fläche, Bevölkerung und Postleitzahl am 31.12.YYYY", Zensus 2022 basis)
gives every municipality's population on 31 December. The newest yearly edition is looked for from the current
year down.

Municipalities (record type 60) are added up by district (Kreis, the first five digits of the official regional key);
each district is matched to its NUTS 2024 region through the GISCO LAU 2024 -> NUTS 2024 table of its municipalities
(data/boundaries/LAU2024.nuts2024.csv, "DE_" + 8-digit municipality key), which must give one NUTS 3 code per
district. NUTS 2 = sum of its NUTS 3 regions; Germany = sum of all. Only additions of published counts.

Writes:
  data/raw/deutschland/destatis_gv_population/<DDMMYYYY>_Auszug_GV.xlsx (+ SOURCE.md)
  data/processed/population/deutschland_destatis_gv.csv   region_id, level, boundary_version, year, population,
                                                          source_id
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
- **Reproduce**: `pipeline/download_destatis_population.py` -> `data/processed/population/deutschland_destatis_gv.csv`.
"""


def fetch() -> Path:
    for year in range(dt.date.today().year, 2023, -1):
        url = BASE.format(year=year)
        r = requests.get(url, headers=HEADERS, timeout=300)
        if r.status_code == 200 and r.content.startswith(b"PK"):
            RAW.mkdir(parents=True, exist_ok=True)
            name = f"3112{year}_Auszug_GV.xlsx"
            for old in RAW.glob("*.xlsx"):
                if old.name != name:
                    old.unlink()
            (RAW / name).write_bytes(r.content)
            (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
                year=year, url=url.split("?")[0], today=dt.date.today().isoformat(), name=name,
                size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
            print(RAW / name, len(r.content), "bytes")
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
    recs = [(f"{r[2]}{r[3]}{r[4]}{r[6]}", r[5], r[9]) for r in rows if r[0] == "60"]
    df = pd.DataFrame(recs, columns=["ags", "vb", "population"])
    # Areas outside any municipality association listed with association key 9999 and no district (the
    # German-Luxembourg condominium, unincorporated area and coastal waters of Mecklenburg-Vorpommern) have no
    # inhabitants; they are checked to be empty and left out.
    outside = (df["vb"] == "9999") & (df["ags"].str[3:5] == "00")
    if df.loc[outside, "population"].fillna(0).ne(0).any():
        raise ValueError("inhabited area outside the districts")
    df = df.loc[~outside, ["ags", "population"]]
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


def main(argv: list[str]) -> int:
    path = next(iter(sorted(RAW.glob("*.xlsx"))), None) if "--offline" in argv else fetch()
    if path is None:
        raise SystemExit(f"no workbook in {RAW}; run without --offline")
    year, gem = municipalities(path)
    out = totals(year, gem)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, len(out), "regions; year", year, "; Germany", out.loc[out["region_id"] == "DE", "population"].iat[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
