r"""Total population of Italy's municipalities and NUTS regions (ISTAT, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Italy's NUTS regions at 1 January 2025; the municipalities (LAU 2024) had no population.

Source: ISTAT POSAS "Popolazione residente per età e sesso al 1° gennaio" (demo.istat.it), downloaded and versioned
by pipeline/download_istat_posas.py (data/raw/italia/istat_posas/, SOURCE.md). The row Età = 999 (all ages), column
"Totale", is the total resident population of each municipality, province and region. Check: the single ages add
up to the 999 row.

Geography:
- LAU 2024: ISTAT municipality code xxxxxx -> IT_xxxxxx. Municipalities created by a merger after LAU 2024 (on
  2026-11-28: 4 new municipalities, each from 2 LAU 2024 units) have no LAU polygon; they and their former LAU units
  get no LAU population (a total is never split between units). Every other code must match one to one.
  Those former LAU units still carry the foreign-residents timeline (newest year 2021): they get the population
  ISTAT published for them at 1 January of that year (`former_units/`, see former_rows), never a share of the
  merged municipality.
- NUTS 3 (NUTS 2024) = sum of its municipalities through the GISCO LAU 2024 -> NUTS 2024 table; a merged
  municipality counts in the NUTS 3 of its former LAU units (which must all lie in one NUTS 3 of the same
  province). NUTS 2 = sum of its NUTS 3 regions; NUTS 0 IT = the published regions added up.
- Checks: municipalities add up exactly to their published provinces, provinces and regions to the same Italy
  total; every NUTS 3 lies within one ISTAT province, and a NUTS 3 that is a whole province equals the published
  province total.
These are newer (1 January 2026) than Eurostat's 1 January 2025; national files win over the Eurostat ones in
build_dev_geojson.load_population.

Writes:
  data/processed/population/italia_istat_posas.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_istat_italy.py
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "italia/istat_posas"
RAW = schema.RAW_DIR / "italia" / "istat_posas"
OUT = schema.PROCESSED_DIR / "population" / "italia_istat_posas.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
KINDS = {"Comuni": ("Codice comune", 6), "Province": ("Codice provincia", 3), "Regioni": ("Codice regione", 2)}
ALL_AGES = 999


def read_totals(text: str, code_col: str, width: int) -> dict[str, int]:
    """{code: Totale of the all-ages row} from one POSAS CSV (title line, header, rows, note line)."""
    df = pd.read_csv(io.StringIO(text), sep=";", skiprows=1, dtype={code_col: str})
    df = df[df[code_col].str.fullmatch(rf"\d{{{width}}}", na=False)].copy()
    if df.empty or "Età" not in df.columns or "Totale" not in df.columns:
        raise SystemExit(f"{code_col}: unexpected POSAS layout {list(df.columns)}")
    df["Età"] = df["Età"].astype(int)
    df["Totale"] = df["Totale"].astype(int)
    tot = df[df["Età"] == ALL_AGES].set_index(code_col)["Totale"]
    if tot.index.duplicated().any():
        raise SystemExit(f"{code_col}: a territory has two all-ages rows")
    ages = df[df["Età"] != ALL_AGES].groupby(code_col)["Totale"].sum()
    if not ages.sort_index().equals(tot.sort_index()):
        raise SystemExit(f"{code_col}: single ages do not add up to the all-ages row")
    return {k: int(v) for k, v in tot.items()}


def read_zip(path: Path) -> tuple[int, str]:
    """(reference year, CSV text) of a POSAS zip."""
    with zipfile.ZipFile(path) as z:
        members = z.namelist()
        if len(members) != 1:
            raise SystemExit(f"{path.name}: expected one CSV, got {members}")
        text = z.read(members[0]).decode("utf-8-sig")
    m = re.search(r"1° gennaio (\d{4})", text.splitlines()[0])
    if not m:
        raise SystemExit(f"{path.name}: no reference date in the title line")
    return int(m.group(1)), text


def nuts_rows(comuni: dict[str, int], provs: dict[str, int], lau_nuts3: dict[str, str],
              merged_nuts3: dict[str, str]) -> list[dict]:
    """NUTS 3 = sum of its municipalities, NUTS 2 = sum of its NUTS 3 regions."""
    n3: dict[str, int] = {}
    n3_provs: dict[str, set[str]] = {}
    for k, v in comuni.items():
        nid = lau_nuts3.get(f"IT_{k}") or merged_nuts3.get(k)
        if nid is None:
            raise SystemExit(f"municipality {k} has no NUTS 3 region")
        n3[nid] = n3.get(nid, 0) + v
        n3_provs.setdefault(nid, set()).add(k[:3])
    prov_n3: dict[str, set[str]] = {}
    for nid, ps in n3_provs.items():
        if len(ps) != 1:
            raise SystemExit(f"NUTS 3 {nid} spans provinces {sorted(ps)}")
        prov_n3.setdefault(next(iter(ps)), set()).add(nid)
    for p, nids in prov_n3.items():
        if len(nids) == 1 and n3[next(iter(nids))] != provs[p]:
            raise SystemExit(f"NUTS 3 {nids} != province {p}")
    n2: dict[str, int] = {}
    for nid, v in n3.items():
        n2[nid[:4]] = n2.get(nid[:4], 0) + v
    return ([{"region_id": r, "level": "NUTS3", "value": v} for r, v in n3.items()]
            + [{"region_id": r, "level": "NUTS2", "value": v} for r, v in n2.items()])


def merged_units(comuni: dict[str, int], lau_ids: set[str],
                 lau_nuts3: dict[str, str] | None) -> tuple[set[str], dict[str, str]]:
    """Municipalities without a LAU 2024 polygon (merged after LAU 2024) and their NUTS 3 = that of the unmatched
    LAU 2024 units of the same province (all in one NUTS 3)."""
    new = {k for k in comuni if f"IT_{k}" not in lau_ids}
    gone = {i[3:] for i in lau_ids} - set(comuni)
    if {k[:3] for k in new} != {k[:3] for k in gone}:
        raise SystemExit(f"municipalities differ from LAU 2024 beyond mergers: new {sorted(new)}, "
                         f"gone {sorted(gone)}")
    merged: dict[str, str] = {}
    if lau_nuts3 is not None:
        for k in new:
            n3 = {lau_nuts3.get(f"IT_{g}") for g in gone if g[:3] == k[:3]}
            if len(n3) != 1 or None in n3:
                raise SystemExit(f"merged municipality {k}: former LAU units in NUTS 3 {sorted(map(str, n3))}")
            merged[k] = next(iter(n3))
    return new, merged


def build(year: int, comuni: dict[str, int], provs: dict[str, int], regions: dict[str, int], lau_ids: set[str],
          lau_nuts3: dict[str, str] | None = None) -> pd.DataFrame:
    """comuni/provs/regions: {ISTAT code: all-ages total}; lau_nuts3: {LAU 2024 id: NUTS 2024 NUTS 3} (None =
    municipalities only)."""
    by_prov: dict[str, int] = {}
    for k, v in comuni.items():
        by_prov[k[:3]] = by_prov.get(k[:3], 0) + v
    if by_prov != provs:
        raise SystemExit("municipalities do not add up to their provinces")
    italy = sum(regions.values())
    if sum(provs.values()) != italy:
        raise SystemExit(f"provinces {sum(provs.values())} != regions {italy}")
    new, merged = merged_units(comuni, lau_ids, lau_nuts3)
    rows = [{"region_id": f"IT_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": v, "source_id": SOURCE_ID} for k, v in comuni.items() if k not in new]
    if lau_nuts3 is not None:
        nuts = [{"region_id": "IT", "level": "NUTS0", "value": italy}, *nuts_rows(comuni, provs, lau_nuts3, merged)]
        rows += [{"region_id": r["region_id"], "level": r["level"], "boundary_version": "NUTS2024", "year": year,
                  "population": int(r["value"]), "source_id": SOURCE_ID} for r in nuts]
    return (pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
            .reset_index(drop=True))


def former_rows(out: pd.DataFrame, lau_ids: set[str], folder: Path = RAW / "former_units") -> pd.DataFrame:
    """LAU 2024 units without a newest population (merged since) -> their own published total at 1 January of the
    older POSAS file (the newest year of their figures on the map). Units absent from that file stay without one."""
    files = sorted(folder.glob("POSAS_*_it_Comuni.zip")) if folder.is_dir() else []
    if not files:
        return out
    if len(files) != 1:
        raise SystemExit(f"expected one POSAS file in {folder}, found {[f.name for f in files]}")
    year, text = read_zip(files[0])
    totals = read_totals(text, *KINDS["Comuni"])
    have = set(out.loc[out["boundary_version"] == "LAU2024", "region_id"])
    rows = [{"region_id": i, "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": totals[i[3:]], "source_id": SOURCE_ID}
            for i in sorted(lau_ids - have) if i[3:] in totals]
    return (pd.concat([out, pd.DataFrame(rows, columns=POP_COLUMNS)], ignore_index=True)
            .sort_values(["boundary_version", "region_id"]).reset_index(drop=True))


def main() -> int:
    totals, years = {}, set()
    for kind, (code_col, width) in KINDS.items():
        files = sorted(RAW.glob(f"POSAS_*_it_{kind}.zip"))
        if len(files) != 1:
            raise SystemExit(f"expected one POSAS {kind} zip in {RAW}, found {[f.name for f in files]}")
        year, text = read_zip(files[0])
        years.add(year)
        totals[kind] = read_totals(text, code_col, width)
    if len(years) != 1:
        raise SystemExit(f"POSAS files of different years: {sorted(years)}")
    year = years.pop()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    links = links[links["lau_id"].str.startswith("IT_")]
    lau_ids = set(lau.loc[lau["region_id"].str.startswith("IT_"), "region_id"])
    out = build(year, totals["Comuni"], totals["Province"], totals["Regioni"], lau_ids,
                dict(zip(links["lau_id"], links["nuts3"])))
    n = len(out)
    out = former_rows(out, lau_ids)
    print(f"former LAU 2024 units with an older population: {len(out) - n}")
    n24 = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    bad = set(out.loc[out["boundary_version"] == "NUTS2024", "region_id"]) - set(n24["region_id"])
    if bad:
        raise SystemExit(f"codes not in NUTS 2024: {sorted(bad)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}, by level "
          f"{out.groupby('level').size().to_dict()}; Italy {int(out.loc[out['region_id'] == 'IT', 'population'].sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
