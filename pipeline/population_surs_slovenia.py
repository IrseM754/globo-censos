r"""Total population of Slovenia and its municipalities (SURS, latest half-year) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Slovenia's NUTS regions at 1 January 2025; the 212 municipalities (LAU 2024) had no
population.

Source: SiStat table 05C4004S (population by municipality, half-yearly, Central Population Register; latest
half-year, H2 = 1 July), downloaded and versioned by pipeline/download_surs_population.py
(data/raw/eslovenia/surs_population/, SOURCE.md, CC BY 4.0), sex and age totals.

Geography: SURS municipality code <ccc> -> GISCO LAU 2024 SI_<ccc>, name checked (SURS writes the official bilingual
names, e.g. "Ankaran/Ancarano", "Koper/Capodistria": the part before "/" must equal the LAU name or the whole label
must). Slovenia itself (NUTS 0 SI) gets the published total, newer than Eurostat (national files win over the
Eurostat ones in build_dev_geojson.load_population). This table has no regions: the 12 statistical regions (NUTS 3)
and the 2 cohesion regions (NUTS 2) get the sums of their municipalities through the GISCO LAU 2024 -> NUTS 2024
table (pipeline/population_nuts.py, as for the Netherlands and Finland). That is exact because every LAU 2024
municipality has a published figure (checked below) and LAU units nest in NUTS 3: nothing is split or estimated, and
the sums are newer than Eurostat's NUTS figures (1 January 2025). Checks: every LAU 2024 municipality is in the table
and vice versa, and the municipalities add up exactly to Slovenia.

Writes:
  data/processed/population/slovenija_surs_05c4004s.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_surs_slovenia.py
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import population_nuts  # noqa: E402
import schema  # noqa: E402

SOURCE_ID = "eslovenia/surs_population"
RAW = schema.RAW_DIR / "eslovenia" / "surs_population"
TABLE = "05C4004S"
MUNI_DIM, PERIOD_DIM = "OBČINE", "POLLETJE"
COUNTRY = "0"
# The tooltip text "popsource.eslovenia/surs_population" in web/src/i18n/en.json says "1 Jul": stop if the latest
# half-year is not an H2 (update that text, then this constant).
EXPECTED_HALF = "H2"
OUT = schema.PROCESSED_DIR / "population" / "slovenija_surs_05c4004s.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(s)).casefold().split())


def same_name(surs: str, lau: str) -> bool:
    return norm(surs) == norm(lau) or norm(surs.split("/")[0]) == norm(lau.split("/")[0])


def read() -> tuple[str, dict[str, tuple[str, int]]]:
    """(half-year, {code: (Slovenian label, population)}) from the Slovenian extract (checked against the English)."""
    sl = json.loads((RAW / f"{TABLE}.sl.json").read_text(encoding="utf-8-sig"))
    en = json.loads((RAW / f"{TABLE}.en.json").read_text(encoding="utf-8-sig"))
    if sl["value"] != en["value"]:
        raise SystemExit("en and sl extracts differ")
    sizes = dict(zip(sl["id"], sl["size"]))
    if any(n != 1 for d, n in sizes.items() if d != MUNI_DIM):
        raise SystemExit(f"unexpected dimensions {sizes}")
    (period,) = sl["dimension"][PERIOD_DIM]["category"]["index"]
    cat = sl["dimension"][MUNI_DIM]["category"]
    if any(v is None for v in sl["value"]):
        raise SystemExit("empty cell")
    return period, {c: (cat["label"][c], int(sl["value"][i])) for c, i in cat["index"].items()}


def build(year: int, values: dict[str, tuple[str, int]], lau: dict[str, str],
          links: dict[str, str] | None = None) -> pd.DataFrame:
    """values: {SURS code: (label, population)} incl. COUNTRY; lau: {LAU 2024 region_id: name};
    links: {LAU 2024 id: NUTS 3} for the NUTS 3 / NUTS 2 sums (None = country and municipalities only)."""
    munis = {c: v for c, v in values.items() if c != COUNTRY}
    ids = {f"SI_{c}": c for c in munis}
    if set(ids) != set(lau):
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(set(ids) ^ set(lau))}")
    bad = [(rid, munis[c][0], lau[rid]) for rid, c in ids.items() if not same_name(munis[c][0], lau[rid])]
    if bad:
        raise SystemExit(f"names differ: {bad}")
    if sum(p for _, p in munis.values()) != values[COUNTRY][1]:
        raise SystemExit(f"municipalities {sum(p for _, p in munis.values())} != Slovenia {values[COUNTRY][1]}")
    rows = [("SI", "NUTS0", "NUTS2024", values[COUNTRY][1])]
    rows += [(rid, "LAU", "LAU2024", munis[c][1]) for rid, c in ids.items()]
    if links is not None:
        rows += [(rid, lvl, "NUTS2024", v)
                 for rid, lvl, v in population_nuts.nuts_sums({rid: munis[c][1] for rid, c in ids.items()}, links)]
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(v), "source_id": SOURCE_ID} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def main() -> int:
    period, values = read()
    if not period.endswith(EXPECTED_HALF):
        raise SystemExit(f"latest half-year {period} is not {EXPECTED_HALF}: update the popsource text in en.json")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("SI_")].set_index("region_id")["name"].to_dict()
    out = build(int(period[:4]), values, lau, population_nuts.lau_nuts3("SI_"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, half-year {period}, by level "
          f"{out.groupby('level').size().to_dict()}; Slovenia {values[COUNTRY][1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
