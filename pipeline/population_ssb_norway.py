r"""Total population of Norway, its counties and municipalities (SSB 07459, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Norway's NUTS regions at 1 January 2025; the 357 municipalities (LAU 2024) had no
population, and the citizenship table of the map mode (11366) has no total.

Source: StatBank table 07459 (population register, sex and age totals, newest 1 January), downloaded and versioned by
pipeline/download_ssb_population.py (data/raw/norge/ssb_population/, SOURCE.md, CC BY 4.0).

Geography, as in transform_ssb_norway.py: the whole country "0" -> NUTS 0 NO; the 15 counties of 2024 (two-digit
codes) -> their NUTS 2024 NUTS 3 unit, through the Eurostat LAU 2024 - NUTS 2024 correspondence (each county must map
to exactly one NUTS 3 unit and vice versa); the 357 municipalities (four-digit codes) -> LAU 2024 NO_<code>, name
checked (SSB separates the Norwegian, Sami and Kven forms with " - ", GISCO with "/": at least one form must be
shared, ignoring a parenthesised county qualifier such as "Våler (Østfold)" / "Våler (Viken)").
Historical codes without figures for the year are ignored. All three are newer than Eurostat (national files win in
build_dev_geojson.load_population). NUTS 2 (the 6 mainland regions) = sums of the published totals of its counties (each county is
exactly one NUTS 3 unit, so nothing is split; as for Sweden), also newer than Eurostat's 1 January 2025;
NO0B (Svalbard and Jan Mayen, no county or municipality in 07459) keeps Eurostat. Checks: the
counties and the municipalities each add up exactly to Norway.

Writes:
  data/processed/population/norge_ssb_07459.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_ssb_norway.py
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "norge/ssb_population"
RAW = schema.RAW_DIR / "norge" / "ssb_population"
TABLE = "07459"
COUNTRY = "0"
OUT = schema.PROCESSED_DIR / "population" / "norge_ssb_07459.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(s)).casefold().split())


def name_forms(s: str) -> set[str]:
    """Official name forms: SSB separates them with " - ", GISCO with "/"; a parenthesised county qualifier
    ("Våler (Østfold)" vs "Våler (Viken)", the pre-2024 county name) is dropped."""
    s = re.sub(r"\s*\([^)]*\)", "", str(s))
    return {norm(f) for f in re.split(r" - |/", s) if f.strip()}


def same_name(ssb: str, lau: str) -> bool:
    """At least one name form in common (spellings of the Sami forms differ slightly between the two sources)."""
    return bool(name_forms(ssb) & name_forms(lau))


def read() -> tuple[int, dict[str, tuple[str, int]]]:
    """(year, {region code: (label, population)}) for the regions with figures."""
    j = json.loads((RAW / f"{TABLE}.json").read_text(encoding="utf-8"))
    if j["id"] != ["Region", "ContentsCode", "Tid"] or j["size"][1:] != [1, 1]:
        raise SystemExit(f"unexpected dimensions {j['id']} {j['size']}")
    (year,) = j["dimension"]["Tid"]["category"]["index"]
    cat = j["dimension"]["Region"]["category"]
    values = {c: (cat["label"][c].strip(), j["value"][i]) for c, i in cat["index"].items()}
    return int(year), {c: (lab, int(v)) for c, (lab, v) in values.items() if v}


def build(year: int, values: dict[str, tuple[str, int]], lau: dict[str, str],
          county_nuts3: dict[str, str]) -> pd.DataFrame:
    """values: {SSB code: (label, population)} incl. COUNTRY; lau: {LAU 2024 region_id: name} of Norway;
    county_nuts3: {two-digit county code: NUTS 3 id} from the LAU - NUTS correspondence."""
    total = values[COUNTRY][1]
    counties = {c: v for c, v in values.items() if len(c) == 2}
    munis = {c: v for c, v in values.items() if len(c) == 4}
    if set(counties) != set(county_nuts3):
        raise SystemExit(f"counties differ from LAU 2024: {sorted(set(counties) ^ set(county_nuts3))}")
    if len(set(county_nuts3.values())) != len(county_nuts3):
        raise SystemExit("two counties map to the same NUTS 3 unit")
    ids = {f"NO_{c}": c for c in munis}
    if set(ids) != set(lau):
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(set(ids) ^ set(lau))}")
    bad = [(rid, munis[c][0], lau[rid]) for rid, c in ids.items() if not same_name(munis[c][0], lau[rid])]
    if bad:
        raise SystemExit(f"names differ: {bad}")
    for name, part in (("counties", counties), ("municipalities", munis)):
        if sum(p for _, p in part.values()) != total:
            raise SystemExit(f"{name} {sum(p for _, p in part.values())} != Norway {total}")
    rows = [("NO", "NUTS0", "NUTS2024", total)]
    rows += [(county_nuts3[c], "NUTS3", "NUTS2024", p) for c, (_, p) in counties.items()]
    n2: dict[str, int] = {}
    for c, (_, p) in counties.items():
        n2[county_nuts3[c][:4]] = n2.get(county_nuts3[c][:4], 0) + p
    rows += [(r, "NUTS2", "NUTS2024", p) for r, p in sorted(n2.items())]
    rows += [(rid, "LAU", "LAU2024", munis[c][1]) for rid, c in ids.items()]
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(v), "source_id": SOURCE_ID} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def county_map() -> dict[str, str]:
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    corr = corr[corr["lau_id"].str.startswith("NO_")].copy()
    corr["county"] = corr["lau_id"].str[3:5]
    if corr.groupby("county")["nuts3"].nunique().max() != 1:
        raise SystemExit("a county spans several NUTS 3 units")
    return corr.drop_duplicates("county").set_index("county")["nuts3"].to_dict()


def main() -> int:
    year, values = read()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("NO_")].set_index("region_id")["name"].to_dict()
    out = build(year, values, lau, county_map())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}; Norway {values[COUNTRY][1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
