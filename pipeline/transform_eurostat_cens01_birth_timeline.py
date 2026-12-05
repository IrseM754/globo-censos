"""Eurostat cens_01nscbirth, 2001 census round (download_eurostat_cens01_birth_timeline.py) -> common format, start
of the timeline (QUESTIONS.md Q125).

Reads   data/raw/europa/eurostat_census2001_birth_timeline/cens_01nscbirth.json
Writes  data/processed/europa_eurostat_census2001_birth_timeline.csv and the .labels_en.json sidecar

National level only (NUTS 0, NUTS2024), whole population at the census of the 2001 round, for Austria, Bulgaria,
Greece, Italy, Slovakia (year 2001) and Romania (census of 18 March 2002: year 2002):
  culture/country_of_birth   one category per published country of birth: the reporting country ("NAT", written
                             under the country's own name; some countries repeat it under their own code, which is
                             then checked equal and not counted twice), every other country (two-letter codes),
                             "Serbia and Montenegro" and "Others", as Eurostat labels them in English. Continents
                             and other groups (EUR, AFR_N, EFTA, EX_SU_EUR, ...) are subtotals and are left out; a
                             former country or group with a figure that is not in LEAF_GROUPS stops the script.
                             The categories must add up to the published TOTAL; a difference of at most
                             RESIDUAL_LIMIT of the population is written as the explicit residual "Not published
                             (total minus the published countries of birth)" (a difference of two published
                             figures, QUESTIONS.md Q16 = B, as transform_eurostat_migr_pop3ctb_y2000_timeline.py):
                             Austria 494, Bulgaria 22, Greece 66, Romania 2 172 persons, Italy and Slovakia none.
Slovakia's "Others" is 539 703 persons (10 % of the population), as published.
Every other NUTS 0 region gets 'no data'.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_eurostat_migr_pop as base  # noqa: E402

SOURCE_ID = "europa/eurostat_census2001_birth_timeline"
STEM = "europa_eurostat_census2001_birth_timeline"
RAW = schema.RAW_DIR / "europa" / "eurostat_census2001_birth_timeline" / "cens_01nscbirth.json"
DIM, LAYER, VARIABLE = "c_birth", "culture", "country_of_birth"
YEARS = {"AT": 2001, "BG": 2001, "EL": 2001, "IT": 2001, "SK": 2001, "RO": 2002}   # year of the census
LEAF_GROUPS = ["RS_ME", "OTH"]                              # published next to the countries, not subtotals
OTHER_LEAVES = ["CZ_SK", "EX_YU", "EX_SU", "DEW", "NAP", "UNK", "STLS", "RNC"]   # must be empty for these countries
RESIDUAL = "Not published (total minus the published countries of birth)"
RESIDUAL_LIMIT = 0.001          # share of the population


def have_raw() -> bool:
    return RAW.is_file()


def partition(geo: str, values: dict[str, float | None], labels: dict[str, str],
              residual: str = RESIDUAL) -> tuple[int, dict[str, int]]:
    """(total, {category: persons}) of one country from its {code: value} figures."""
    total, nat = values.get("TOTAL"), values.get("NAT") or values.get(geo)   # some countries only use their code
    if not total or not nat or values.get(geo) not in (None, 0, nat):
        raise ValueError(f"{geo}: unexpected total {total}, reporting country {nat}, own code {values.get(geo)}")
    extra = [k for k in OTHER_LEAVES if values.get(k)]
    if extra:
        raise ValueError(f"{geo}: figures for {extra}, not handled")
    data = {k: v for k, v in values.items() if v and k != geo and (len(k) == 2 or k in LEAF_GROUPS)}
    if any(v != int(v) for v in data.values()):
        raise ValueError(f"{geo}: figures that are not whole persons")
    items = {labels[geo]: int(nat), **{labels[k]: int(v) for k, v in data.items()}}
    if len(items) != len(data) + 1:
        raise ValueError(f"{geo}: two codes with the same label")
    rest = int(total) - sum(items.values())
    if rest < 0 or rest > RESIDUAL_LIMIT * total:
        raise ValueError(f"{geo}: the countries differ from the total by {rest}")
    if rest:
        items[residual] = rest
    return int(total), items


def transform() -> tuple[pd.DataFrame, dict]:
    return transform_dataset(RAW, DIM, SOURCE_ID, VARIABLE, YEARS, RESIDUAL)


def transform_dataset(raw: Path, dim: str, source_id: str, variable: str, years: dict[str, int],
                      residual: str) -> tuple[pd.DataFrame, dict]:
    """One table of the 2001 census round (also used by transform_eurostat_cens01_citizenship_timeline.py)."""
    d = json.loads(raw.read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    cat = {k: d["dimension"][k]["category"] for k in ids}
    for k in ids:
        if k not in (dim, "geo") and size[ids.index(k)] != 1:
            raise ValueError(f"unexpected dimension {k}: {size}")
    if list(cat["time"]["index"]) != ["2001"] or set(cat["geo"]["index"]) != set(years):
        raise ValueError("unexpected years or countries")
    labels, cidx, gidx = cat[dim]["label"], cat[dim]["index"], cat["geo"]["index"]
    stride = {k: 1 for k in ids}
    for i in range(len(ids) - 2, -1, -1):
        stride[ids[i]] = stride[ids[i + 1]] * size[i + 1]
    vals = d["value"]

    parts = tl.Partitions(source_id)
    sidecar: dict[str, str] = {}
    for geo, year in sorted(years.items()):
        values = {code: vals.get(str(cidx[code] * stride[dim] + gidx[geo] * stride["geo"])) for code in cidx}
        total, items = partition(geo, values, labels, residual)
        parts.add(geo, "NUTS0", base.VERSION, year, LAYER, variable, total, items, where=geo)
        sidecar.update({c: c for c in items})
    return parts.frame(), {variable: sidecar}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, sidecar = transform()
    tl.write(df, sidecar, STEM, out_dir=args.out_dir)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby(["region_id", "year"]).agg(categories=("category", "size"), total=("value", "sum")).to_string())
    print(d[d["category"].isin([RESIDUAL, "Others"])][["region_id", "category", "value", "share"]].to_string(index=False))
    for geo in YEARS:
        print(d[d["region_id"] == geo].nlargest(5, "value")[["region_id", "category", "value"]].to_string(index=False, header=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
