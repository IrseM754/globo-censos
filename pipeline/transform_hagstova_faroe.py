"""Faroe Islands census 2011 by place of usual residence (Hagstova Føroya) -> common format.

Files: see data/raw/faroe/hagstova_census2011/SOURCE.md (JSON-stat answers of the Hagstova PxWeb, English edition).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/country_of_birth      MT27 country of birth (15 categories: Faroe Islands, Denmark, Greenland, ...)
  - culture/citizenship_country   MT35 country of citizenship (17: Faroese/Danish, ..., Dual Faroese/Danish and
                                  other, Dual Other than Faroese/Danish)
  - language/first_language       MT16 first language (10: Faroese, Danish, ..., Sign language, No language)
  - religion/religion             MT321 religious belief, population aged 15 and over (QUESTIONS.md Q51 = A, below)

MT321 is not a partition: its religion categories add up to more than its "Responses" row (34 773 vs 34 595 in the
whole country, and in every unit), with no explanation in the metadata. Q51 = A: the published categories
(Christianity ... No religous belief, Did not state relgion, Not queried; the rows "Total number of persons" and
"Responses" are subtotals and are left out) are used with share = value / their own sum, as for multiple answers
(Hungary, Q24), without a residual for suppressed cells; the panel note says it is the population aged 15+ and that
the figures do not add up exactly to the published total.

Each table is a complete partition of the population of the unit with a published total ("SUM (...)"). Cells
suppressed by Hagstova (status "...", small counts) are missing; their sum, total - published categories, becomes
the residual "Not published (confidential)" (as for Estonia and Hungary; Q16 = B). Shares are over the total.

Geography (QUESTIONS.md Q41 = A): the census units Norðoyar, Eysturoy, Vágar, Sandoy and Suðuroy map one to one to
the OSM sýslur of FOSYS2026; Streymoy = N-streymoy + S-streymoy, added cell by cell (an exact sum of two published
units: totals and categories; a category suppressed in one of them stays in the residual of the sum). The added unit
is marked in the source note ("aggregated").

The Faroe Islands as a whole (NUTS 0 `FO`, boundary FOADM2026) get the published whole-country row of each table
("SUM (place of usual residence)"; "Total" in MT321), with the same rules, for the "Countries" view.

Labels are published in English (English edition of the statbank): category = the label as published.

Writes data/processed/faroe_hagstova_census2011.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_faroe_regions import BOUNDARY_VERSION, LEVEL  # noqa: E402

RAW = schema.RAW_DIR / "faroe" / "hagstova_census2011"
OUT = schema.PROCESSED_DIR / "faroe_hagstova_census2011.csv"
SOURCE_ID = "faroe/hagstova_census2011"
YEAR = 2011
RESIDUAL = "Not published (confidential)"
COUNTRY, COUNTRY_VERSION = "FO", "FOADM2026"   # the whole-Faroe polygon of the register source
# table -> (layer, variable)
TABLES = {"MT27": ("culture", "country_of_birth"),
          "MT35": ("culture", "citizenship_country"),
          "MT16": ("language", "first_language")}
# census place of usual residence -> region_id of FOSYS2026
UNITS = {"Norðoyar": "FO-NO", "Eysturoy": "FO-EY", "N-streymoy": "FO-ST", "S-streymoy": "FO-ST",
         "Vágar": "FO-VA", "Sandoy": "FO-SA", "Suðuroy": "FO-SU"}


def load(table: str) -> dict:
    return json.loads((RAW / f"{table}.json").read_bytes().decode("utf-8-sig"))


def cells(ds: dict) -> tuple[str, dict[str, dict[str, float | None]]]:
    """(label of the total category, {place: {category: value or None (suppressed)}})."""
    cdim, rdim = ds["id"]
    nc, nr = ds["size"]

    def labels(dim: str) -> list[str]:
        cat = ds["dimension"][dim]["category"]
        idx = cat["index"]
        order = list(idx) if isinstance(idx, list) else sorted(idx, key=idx.get)
        return [cat["label"][k] for k in order]

    cats, places = labels(cdim), labels(rdim)
    if not cats[0].startswith("SUM"):
        raise ValueError(f"{ds.get('label')}: first category {cats[0]!r} is not the total")
    values = ds["value"]
    out: dict[str, dict[str, float | None]] = {}
    for r, place in enumerate(places):
        out[place] = {}
        for c, cat in enumerate(cats):
            v = values[c * nr + r] if isinstance(values, list) else values.get(str(c * nr + r))
            out[place][cat] = None if v is None else float(v)
    return cats[0], out


RELIGION_TABLE = "MT321"
RELIGION_SUBTOTALS = {"Total number of persons", "Responses"}


def religion_rows() -> list[dict]:
    """MT321 by unit, share over the sum of the published categories (Q51 = A)."""
    ds = load(RELIGION_TABLE)
    cdim, rdim = ds["id"]
    nc, nr = ds["size"]

    def labels(dim: str) -> list[str]:
        cat = ds["dimension"][dim]["category"]
        idx = cat["index"]
        order = list(idx) if isinstance(idx, list) else sorted(idx, key=idx.get)
        return [cat["label"][k] for k in order]

    cats, places = labels(cdim), labels(rdim)
    if set(places) - {"Total"} != set(UNITS) or not RELIGION_SUBTOTALS <= set(cats):
        raise ValueError(f"{RELIGION_TABLE}: unexpected labels {cats} / {places}")
    regions: dict[str, dict[str, float]] = {}
    for r, place in enumerate(places):
        # "Total" = the Faroe Islands as a whole (published column) -> NUTS 0
        reg = regions.setdefault(COUNTRY if place == "Total" else UNITS[place], {})
        for c, cat in enumerate(cats):
            v = ds["value"][c * nr + r]
            if cat not in RELIGION_SUBTOTALS and v is not None:
                reg[cat] = reg.get(cat, 0.0) + float(v)
    rows = []
    for rid, items in regions.items():
        base = sum(items.values())
        lvl, bv = ("NUTS0", COUNTRY_VERSION) if rid == COUNTRY else (LEVEL, BOUNDARY_VERSION)
        rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer="religion",
                      variable="religion", category=cat, value=v, share=v / base, source_id=SOURCE_ID)
                 for cat, v in items.items() if v > 0]
    return rows


def transform() -> pd.DataFrame:
    rows = religion_rows()
    for table, (layer, variable) in TABLES.items():
        total_label, data = cells(load(table))
        if set(data) - {"SUM (place of usual residence)"} != set(UNITS):
            raise ValueError(f"{table}: places {sorted(data)}")
        regions: dict[str, dict[str, float]] = {}
        for place, rid in UNITS.items():
            reg = regions.setdefault(rid, {})
            for cat, v in data[place].items():
                if v is not None:
                    reg[cat] = reg.get(cat, 0.0) + v
        for rid, items in regions.items():
            total = items.pop(total_label)
            published = sum(items.values())
            if published > total:
                raise ValueError(f"{table} {rid}: categories add up to {published}, more than the total {total}")
            if total - published:
                items[RESIDUAL] = total - published
            rows += [dict(region_id=rid, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer=layer,
                          variable=variable, category=cat, value=v, share=v / total, source_id=SOURCE_ID)
                     for cat, v in items.items() if v > 0]
        whole = dict(data["SUM (place of usual residence)"])
        country = whole.pop(total_label)
        if sum(sum(r.values()) for r in regions.values()) != country:
            raise ValueError(f"{table}: the units do not add up to the Faroe Islands total {country}")
        # The Faroe Islands as a whole (NUTS 0 FO on FOADM2026): the published "SUM (place of usual residence)" row.
        items = {cat: v for cat, v in whole.items() if v is not None}
        published = sum(items.values())
        if published > country:
            raise ValueError(f"{table} FO: categories add up to {published}, more than the total {country}")
        if country - published:
            items[RESIDUAL] = country - published
        rows += [dict(region_id=COUNTRY, level="NUTS0", boundary_version=COUNTRY_VERSION, year=YEAR, layer=layer,
                      variable=variable, category=cat, value=v, share=v / country, source_id=SOURCE_ID)
                 for cat, v in items.items() if v > 0]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    if not (RAW / "MT27.json").is_file():
        print(f"Missing extracts in {RAW}; run pipeline/download_hagstova_faroe.py first")
        return 1
    df = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Faroe Islands {YEAR}: {df.groupby('variable')['category'].nunique().to_dict()}")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
