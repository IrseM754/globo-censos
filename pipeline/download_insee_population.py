r"""France's total population per region (Phase 0c F2), each level with its newest official figure:

- departments (NUTS 3), NUTS 2 (sum of their departments) and France from INSEE's local population estimates
  (Melodi dataset DS_ESTIMATION_POPULATION, "Estimations localisées de population", measure POP_JAN_1ST, all ages,
  both sexes, newest 1 January; the newest years are provisional, OBS_STATUS P). France = "F" (with Mayotte), which
  must equal the sum of the departments. Newer than Eurostat demo_r_pjanaggr3 (1 January 2025).
- communes (LAU 2024 `FR_<INSEE code>`) from the legal populations (Melodi dataset DS_POPULATIONS_REFERENCE,
  "Populations de référence", measure PMUN = population municipale, newest edition: census RP 2023, reference date
  1 January 2023, geography of 1 January 2025). LAU 2024 polygons show the communes of 1 January 2024, so a commune
  gets its population only if its code is in both and no change other than a renaming (COG movement 10) touched it
  after 1 January 2024 (COG 2025 file of commune movements, v_mvt_commune_2025.csv). Changes dated exactly
  1 January 2024 count too when LAU 2024 still draws one of the absorbed communes on its own (GISCO kept some
  pre-merger polygons, e.g. La Moncelle beside Bazeilles): the merged commune's figure would not match its polygon.
  Merged communes keep no population: nothing is reallocated. Never scaled to the estimates.

Departments are matched to NUTS 2024 through the GISCO LAU 2024 -> NUTS 2024 table of their communes (department =
first two characters of the commune code, three for the overseas departments 97x), which must give one NUTS 3 code
per department.

Licence: Licence Ouverte / Open Licence 2.0 (Etalab) -> the downloaded files are versioned.

Writes:
  data/raw/france/insee_estimations/DS_ESTIMATION_POPULATION.zip + SOURCE.md
  data/raw/france/insee_populations_legales/{DS_POPULATIONS_REFERENCE_<YYYY>.zip,v_mvt_commune_2025.csv} + SOURCE.md
  data/processed/population/france_insee_population.csv
Usage:
  .venv\Scripts\python.exe pipeline/download_insee_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "france/insee_estimations"
LEGAL_SOURCE_ID = "france/insee_populations_legales"
CATALOG = "https://api.insee.fr/melodi/catalog/all"
EST = "DS_ESTIMATION_POPULATION"
REF = "DS_POPULATIONS_REFERENCE"
COG_PAGE = "https://www.insee.fr/fr/information/8377162"   # Code officiel géographique 2025
MVT = "https://www.insee.fr/fr/statistiques/fichier/8377162/v_mvt_commune_2025.csv"
LAU_DATE = "2024-01-01"   # territorial status of the LAU 2024 polygons
RENAME = "10"             # COG movement: change of name only
RAW_EST = schema.RAW_DIR / SOURCE_ID
RAW_REF = schema.RAW_DIR / LEGAL_SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "france_insee_population.csv"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

EST_MD = """# INSEE — local population estimates, 1 January {year} (France, departments)

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), Melodi API (no key).
- **Dataset**: `{est}` — "Estimations localisées de population - séries longues" ({url}, modified {modified}):
  measure POP_JAN_1ST, all ages, both sexes; France, regions, departments. Newest year **{year}** (provisional).
- **Download date**: {today}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Estimations de population.
- **Reference date**: 1 January {year}.
- **Files** (versioned):
{files}
- **Use** (`pipeline/download_insee_population.py`): total population of France, its NUTS 2 and NUTS 3 regions,
  shown as the region's population (Phase 0c F2), never mixed with the map shares.
"""

REF_MD = """# INSEE — legal populations (population municipale) by commune, census RP {ref_year}

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), Melodi API (no key).
- **Dataset**: `{ref}` — "Populations de référence" ({url}, modified {modified}): measure PMUN (population
  municipale) of every commune, census RP **{ref_year}** (reference date 1 January {ref_year}, geography of
  1 January 2025).
- **COG 2025 commune movements**: `{mvt_name}` ({mvt_url}, page {cog_page}): communes changed after {lau_date}
  (other than renamed) get no legal population on the LAU 2024 polygons.
- **Download date**: {today}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Recensement de la population
  {ref_year}, populations légales; Insee, Code officiel géographique 2025.
- **Reference date**: 1 January {ref_year}.
- **Files** (versioned):
{files}
- **Use** (`pipeline/download_insee_population.py`): total population of the communes (LAU 2024), shown as the
  region's population (Phase 0c F2), never mixed with the map shares.
"""


def product(catalog: list[dict], dataset: str) -> tuple[str, str]:
    """(download URL of the dataset's French CSV product, modified date)."""
    d = next(x for x in catalog if x.get("identifier") == dataset)
    urls = [p.get("accessURL") or p.get("downloadURL") for p in d.get("product", [])]
    urls = sorted(u for u in urls if u and u.endswith("_CSV_FR"))
    if not urls:
        raise ValueError(f"no CSV product for {dataset}")
    return urls[-1], str(d.get("modified", "?"))


def _save(folder: Path, targets: dict[str, str]) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, url in targets.items():
        r = requests.get(url, headers=UA, timeout=600)
        r.raise_for_status()
        (folder / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
    return "\n".join(lines)


def fetch() -> None:
    catalog = requests.get(CATALOG, headers=UA, timeout=300).json()
    (est_url, est_mod), (ref_url, ref_mod) = product(catalog, EST), product(catalog, REF)
    ref_name = ref_url.rsplit("/", 1)[1].replace("_CSV_FR", "") + ".zip"
    for old in RAW_REF.glob(f"{REF}_*.zip"):
        if old.name != ref_name:
            old.unlink()
    today = dt.date.today().isoformat()
    files = _save(RAW_EST, {f"{EST}.zip": est_url})
    year, _ = estimates()
    (RAW_EST / "SOURCE.md").write_text(EST_MD.format(
        year=year, est=EST, url=est_url, modified=est_mod, today=today, files=files), encoding="utf-8")
    mvt_name = MVT.rsplit("/", 1)[1]
    files = _save(RAW_REF, {ref_name: ref_url, mvt_name: MVT})
    ref_year, _ = legal()
    (RAW_REF / "SOURCE.md").write_text(REF_MD.format(
        ref_year=ref_year, ref=REF, url=ref_url, modified=ref_mod, mvt_name=mvt_name, mvt_url=MVT,
        cog_page=COG_PAGE, lau_date=LAU_DATE, today=today, files=files), encoding="utf-8")


def _csv(zpath: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zpath) as z:
        name = next(n for n in z.namelist() if n.endswith("_data.csv"))
        return pd.read_csv(io.BytesIO(z.read(name)), sep=";", dtype=str, keep_default_na=False)


def estimates() -> tuple[int, pd.DataFrame]:
    """(newest year, rows GEO/GEO_OBJECT/population) of the estimates, all ages, both sexes."""
    e = _csv(RAW_EST / f"{EST}.zip")
    e = e[(e["EP_MEASURE"] == "POP_JAN_1ST") & (e["AGE"] == "_T") & (e["SEX"] == "_T")]
    year = int(e["TIME_PERIOD"].astype(int).max())
    e = e[e["TIME_PERIOD"].astype(int) == year]
    return year, e.assign(population=e["OBS_VALUE"].astype(int))[["GEO", "GEO_OBJECT", "population"]]


def legal() -> tuple[int, pd.DataFrame]:
    """(year, communes' municipal population: GEO, population)."""
    path = max(RAW_REF.glob(f"{REF}_*.zip"), key=lambda p: p.name)
    r = _csv(path)
    r = r[(r["GEO_OBJECT"] == "COM") & (r["POPREF_MEASURE"] == "PMUN")]
    years = set(r["TIME_PERIOD"])
    if len(years) != 1:
        raise ValueError(f"expected one edition, got {years}")
    return int(years.pop()), r.assign(population=r["OBS_VALUE"].astype(int))[["GEO", "population"]]


def changed_communes(mvt: pd.DataFrame, lau_codes: set[str]) -> set[str]:
    """Commune codes whose territory differs between the LAU 2024 polygons and the legal populations' geography."""
    m = mvt[mvt["MOD"] != RENAME]
    date = pd.to_datetime(m["DATE_EFF"])
    after = m[date > pd.Timestamp(LAU_DATE)]
    changed = set(after["COM_AV"]) | set(after["COM_AP"])
    for ap, g in m[date == pd.Timestamp(LAU_DATE)].groupby("COM_AP"):
        if any(av != ap and av in lau_codes for av in g["COM_AV"]):   # LAU 2024 still has the pre-change units
            changed |= set(g["COM_AV"]) | {ap}
    return changed


def department(code: str) -> str:
    return code[:3] if code.startswith("97") else code[:2]


def build(year: int, est: pd.DataFrame, ref_year: int, com: pd.DataFrame, mvt: pd.DataFrame,
          lau_ids: set[str], lau_nuts: dict[str, str]) -> tuple[pd.DataFrame, list[str]]:
    dep = est[est["GEO_OBJECT"] == "DEP"]
    total = int(est.loc[(est["GEO_OBJECT"] == "FRANCE") & (est["GEO"] == "F"), "population"].iat[0])
    if int(dep["population"].sum()) != total:
        raise ValueError(f"departments {int(dep['population'].sum())} != France {total}")
    by_dep: dict[str, set[str]] = defaultdict(set)
    for rid in lau_ids:
        if rid in lau_nuts:
            by_dep[department(rid[3:])].add(lau_nuts[rid])
    n3: dict[str, int] = {}
    for d, v in zip(dep["GEO"], dep["population"]):
        codes = by_dep.get(d, set())
        if len(codes) != 1:
            raise ValueError(f"department {d} matched to {codes or 'no'} NUTS 3 region")
        rid = next(iter(codes))
        if rid in n3:
            raise ValueError(f"two departments share {rid}")
        n3[rid] = int(v)
    n2: dict[str, int] = defaultdict(int)
    for r, v in n3.items():
        n2[r[:4]] += v
    rows = [("FR", "NUTS0", "NUTS2024", year, total, SOURCE_ID)]
    rows += [(r, "NUTS2", "NUTS2024", year, v, SOURCE_ID) for r, v in sorted(n2.items())]
    rows += [(r, "NUTS3", "NUTS2024", year, v, SOURCE_ID) for r, v in sorted(n3.items())]
    changed = changed_communes(mvt, {rid[3:] for rid in lau_ids})
    pop = dict(zip(com["GEO"], com["population"]))
    notes = []
    for rid in sorted(lau_ids):
        code = rid[3:]
        if code in changed:
            notes.append(f"{rid}: commune changed after {LAU_DATE}")
        elif code not in pop:
            notes.append(f"{rid}: no legal population")
        else:
            rows.append((rid, "LAU", "LAU2024", ref_year, pop[code], LEGAL_SOURCE_ID))
    return pd.DataFrame(rows, columns=POP_COLUMNS), notes


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        fetch()
    year, est = estimates()
    ref_year, com = legal()
    mvt = pd.read_csv(RAW_REF / MVT.rsplit("/", 1)[1], dtype=str, keep_default_na=False)
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(cat.loc[cat["region_id"].str.startswith("FR_"), "region_id"])
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    out, notes = build(year, est, ref_year, com, mvt, lau_ids, dict(zip(links["lau_id"], links["nuts3"])))
    for n in notes[:40]:
        print(" ", n)
    print(f"  {len(notes)} communes of LAU 2024 without a legal population")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "France", out["population"].iat[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
