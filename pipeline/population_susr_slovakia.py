r"""Total population of Slovakia, its NUTS regions and its municipalities (Statistical Office of the Slovak Republic)
for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Slovakia's NUTS regions at 1 January 2025; the 2927 municipalities (LAU 2024) had no
population. Each level gets its own newest figure (Q58.4), nothing is summed or reallocated:

  - Slovakia (NUTS 0), the 4 NUTS 2 and the 8 kraje (NUTS 3): the "Total" row (all citizenships) of the population
    balance cube om7003rr, permanently resident population on 31 December (2025), already versioned for the
    citizenship mode by download_susr_slovakia_register.py (source `slovensko/susr_register`). Newer than Eurostat;
    the national files win over the Eurostat ones in build_dev_geojson.load_population. Checked: the kraje add up to
    the country.
  - Municipalities (LAU 2024): cube om7101rr, population at the beginning of the newest year (1 January 2025),
    downloaded by download_susr_population.py (source `slovensko/susr_population`). The municipality code
    SK0<okres><6 digits> gives the LAU code SK_<6 digits>; the set must equal LAU 2024 exactly, the name must match
    (the municipality code is the key; homonyms carry a district qualifier, "(okres ...)" in GISCO and
    ", okres ..." in this cube, with typos in a few cube labels such as "okes Lučenec" or "Žiar nad Hronon", so only
    the name before the qualifier is compared, ignoring case and blanks), and the municipalities must add up exactly to the cube's own SK0 row.
    The municipalities are never summed into okresy or kraje here.

Writes:
  data/processed/population/slovensko_susr_om7003rr.csv   (NUTS, 31 Dec)
  data/processed/population/slovensko_susr_om7101rr.csv   (LAU, 1 Jan)
  columns region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_susr_slovakia.py
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_susr_slovakia as census  # noqa: E402  (municipality name normalisation)
import transform_susr_slovakia_register as register  # noqa: E402  (om7003rr reader and NUTS levels)

MUNI_SOURCE = "slovensko/susr_population"
MUNI_RAW = schema.RAW_DIR / "slovensko" / "susr_population"
MUNI_CUBE = "om7101rr"
MUNI_INDICATOR = "U_OM_0055"   # population at the beginning of the year (1 January)
NUTS_CUBE = "om7003rr"
OUT_NUTS = schema.PROCESSED_DIR / "population" / "slovensko_susr_om7003rr.csv"
OUT_MUNI = schema.PROCESSED_DIR / "population" / "slovensko_susr_om7101rr.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def norm(name: str) -> str:
    """Municipality name without its district qualifier, for comparison."""
    return census.norm(re.split(r"[,(]", str(name))[0])


def frame(rows: list[tuple[str, str, str, int]], year: int, source_id: str) -> pd.DataFrame:
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(v), "source_id": source_id} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "level", "region_id"]).reset_index(drop=True)


def build_nuts(year: int, totals: dict[str, int]) -> pd.DataFrame:
    """totals: {STATdata territory code: total population} (okresy and aggregates are skipped)."""
    rows = [(register.region_id(c), register.level_of(c), "NUTS2024", v) for c, v in totals.items()
            if register.level_of(c) is not None]
    kraje = [v for c, v in totals.items() if register.level_of(c) == "NUTS3"]
    nuts2 = [v for c, v in totals.items() if register.level_of(c) == "NUTS2"]
    if len(kraje) != 8 or len(nuts2) != 4 or sum(kraje) != totals["SK0"] or sum(nuts2) != totals["SK0"]:
        raise SystemExit("the kraje / NUTS 2 regions do not add up to Slovakia")
    return frame(rows, year, register.SOURCE_ID)


def build_munis(year: int, values: dict[str, tuple[str, int]], lau: dict[str, str]) -> pd.DataFrame:
    """values: {STATdata code: (name, population)} incl. SK0 and the 12-character municipality codes;
    lau: {LAU 2024 region_id: name}."""
    munis = {c: v for c, v in values.items() if len(c) == 12}
    ids = {f"SK_{c[-6:]}": c for c in munis}
    if len(ids) != len(munis):
        raise SystemExit("municipality codes not unique")
    if set(ids) != set(lau):
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(set(ids) ^ set(lau))[:20]}")
    bad = [(rid, munis[c][0], lau[rid]) for rid, c in ids.items() if norm(munis[c][0]) != norm(lau[rid])]
    if bad:
        raise SystemExit(f"names differ: {bad[:20]}")
    total = sum(p for _, p in munis.values())
    if total != values["SK0"][1]:
        raise SystemExit(f"municipalities {total} != Slovakia {values['SK0'][1]}")
    return frame([(rid, "LAU", "LAU2024", munis[c][1]) for rid, c in ids.items()], year, MUNI_SOURCE)


def read_nuts() -> tuple[int, dict[str, int]]:
    year, m = register.cube_table(NUTS_CUBE)
    t = m[m["e_country_code"] == register.TOTAL]
    if t["e_nuts14_code"].duplicated().any():
        raise SystemExit("duplicate total rows")
    return year, {c: int(v) for c, v in zip(t["e_nuts14_code"], t["value"])}


def read_munis() -> tuple[int, dict[str, tuple[str, int]]]:
    with zipfile.ZipFile(MUNI_RAW / f"{MUNI_CUBE}_SK.zip") as z:
        d = pd.read_csv(z.open(f"{MUNI_CUBE}_CSV_SK.csv"), dtype=str, keep_default_na=False)
    d = d[(d["e_sex_code"] == "TOTAL") & (d["e_indic_code"] == MUNI_INDICATOR)]
    year = int(d["e_year_code"].astype(int).max())
    d = d[d["e_year_code"] == str(year)]
    if d["e_nuts15_code"].duplicated().any() or (d["hodnota"] == "").any():
        raise SystemExit("duplicate or empty cells")
    return year, {c: (n, int(float(v))) for c, n, v in zip(d["e_nuts15_code"], d["e_nuts15"], d["hodnota"])}


def main() -> int:
    nuts_year, totals = read_nuts()
    nuts = build_nuts(nuts_year, totals)
    muni_year, values = read_munis()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("SK_")].set_index("region_id")["name"].to_dict()
    munis = build_munis(muni_year, values, lau)
    OUT_NUTS.parent.mkdir(parents=True, exist_ok=True)
    nuts.to_csv(OUT_NUTS, index=False)
    munis.to_csv(OUT_MUNI, index=False)
    print(f"{OUT_NUTS.relative_to(schema.ROOT)}: {len(nuts)} regions, 31 Dec {nuts_year}; Slovakia {totals['SK0']}")
    print(f"{OUT_MUNI.relative_to(schema.ROOT)}: {len(munis)} municipalities, 1 Jan {muni_year}; "
          f"Slovakia {values['SK0'][1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
