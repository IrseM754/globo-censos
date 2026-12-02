"""Kosovo 2011 Census, from the same KAS ASKdata tables as the 2024 census (they carry both census years)
-> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/kosovo/kas_census2024/<table>.{en,sq}.json   (download_kas_kosovo.py; year item "2011")
Writes  data/processed/kosovo_kas_census2011_timeline.csv and the .labels_en.json sidecar

Same tables and rules as transform_kas_kosovo.py (2024), year 2011, sex = total:
  census2024_05 ethnic affiliation -> culture/ethnicity       census2024_10 religion   -> religion/religion
  census2024_22 mother tongue      -> language/mother_tongue  census2024_21 place of birth -> culture/place_of_birth
  tab11census   citizenship        -> culture/citizenship
In 2011 the mother-tongue table has the same total as the others (enumerated population, checked).

The 2011 census was not carried out in the four northern municipalities (Leposaviq, Zubin Potok, Zveqan and the
northern part of Mitrovica); KAS publishes them without values (':'), and the KOSOVA row is the total of the
enumerated municipalities (checked: the 33 municipalities with values add up exactly to it, category by category).
That row is written to NUTS0 XK and NUTS2 XK00 as published (panel note: northern municipalities not included).
Mitrovicë/Mitrovica was split in 2013 (Mitrovicë e Veriut created from it), so its 2011 figure does not refer to
today's municipality: 'no data', as are the four northern ones. NUTS3 = sum of the municipalities (as for 2024)
only where every municipality of the region has a 2011 figure: XK002 (Mitrovica region) gets 'no data'. No other
municipality boundary changed between the census of April 2011 and the XKMUN2017 geometry (the last new
municipalities, Gračanicë, Kllokot, Ranillug, Partesh, Junik, Mamushë and Hani i Elezit, date from 2008–2010 and
have 2011 figures). Items published as ':' at country level (citizenship: "Kosovar and other nationalities",
"Stateless", "Unknown"; mother tongue / place of birth as for 2024) are skipped; every partition adds up exactly
to its published total (checked). Every other NUTS0/2/3 region and municipality gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_kas_kosovo as k  # noqa: E402

SOURCE_ID = "kosovo/kas_census2011_timeline"
OUT = schema.PROCESSED_DIR / "kosovo_kas_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "kosovo_kas_census2011_timeline.labels_en.json"
YEAR = 2011
NOT_ENUMERATED = {"12", "28", "29", "38"}   # Leposaviq, Zubin Potok, Zveqan, Mitrovicë e Veriut (KAS item codes)
SPLIT_2013 = {"11"}                         # Mitrovicë (Mitrovicë e Veriut split off in 2013)
EMPTY_2011 = {"Kosovar and other nationalities", "Stateless", "Unknown"}


def setup() -> tuple:
    """Point the 2024 helpers at the 2011 year item and at this source; returns the previous settings."""
    old = k.YEAR, k.SOURCE_ID, k.MAY_BE_EMPTY
    k.YEAR, k.SOURCE_ID = YEAR, SOURCE_ID
    k.MAY_BE_EMPTY = k.MAY_BE_EMPTY | EMPTY_2011
    return old


def drop_born_in_kosovo(p: dict) -> None:
    """Place of birth: in 2011 the parent item "Kosovo" is published with a value, = its three items + "Not available"
    (checked); blank it so the finest partition is used, as for 2024."""
    for row in p.values():
        items = list(row.items())
        parent = [pos for pos, _ in items if pos == 0]
        vals = [v for _, (_, v) in items]
        if vals[0] is None:
            continue
        if not parent or sum(vals[1:5]) != vals[0]:
            raise ValueError(f"place of birth: 'Kosovo' {vals[0]} != its items {vals[1:5]}")
        row[0] = (row[0][0], None)


def read_table(tid: str, labels: dict, muni_nuts3: dict[str, str]) -> tuple[list[dict], int]:
    layer, variable, _ = k.TABLES[tid]
    en, sq = k.load(tid, "en"), k.load(tid, "sq")
    p_en, p_sq = k.partitions(en), k.partitions(sq)
    if tid == "census2024_21":
        drop_born_in_kosovo(p_en)
        drop_born_in_kosovo(p_sq)
    for m in p_en:
        if [v for _, v in p_en[m].values()] != [p_sq[m][c][1] for c in p_en[m]]:
            raise ValueError(f"{tid}: en and sq extracts differ")
    country, total = k.read_partition(tid, p_en[0], p_sq[0], labels, country=True)
    rows = [r for rid, lv in k.REGIONS.items() for r in k.rows_for(rid, lv, k.VERSION, layer, variable, country)]
    codes = k.muni_codes(en)
    if sorted(codes.values()) != sorted(muni_nuts3):
        raise ValueError(f"{tid}: municipality codes differ from the XKMUN2017 geometry")
    summed: dict[str, int] = {}
    by_nuts3: dict[str, dict[str, int]] = {}
    for m, code in codes.items():
        if code in NOT_ENUMERATED:
            if any(v is not None for _, v in p_en[m].values()):
                raise ValueError(f"{tid}: municipality {code} has 2011 values; revise NOT_ENUMERATED")
            continue
        part, _ = k.read_partition(tid, p_en[m], p_sq[m], labels, country=False)
        for c, v in part.items():
            summed[c] = summed.get(c, 0) + v
        if code in SPLIT_2013:
            continue
        rows += k.rows_for(f"XK_{code}", k.MUNI_LEVEL, k.MUNI_VERSION, layer, variable, part)
        n3 = by_nuts3.setdefault(muni_nuts3[code], {})
        for c, v in part.items():
            n3[c] = n3.get(c, 0) + v
    if {c: v for c, v in summed.items() if v} != {c: v for c, v in country.items() if v}:
        raise ValueError(f"{tid}: municipalities do not add up to the KOSOVA row")
    incomplete = {muni_nuts3[c] for c in NOT_ENUMERATED | SPLIT_2013}
    for n3, part in sorted(by_nuts3.items()):
        if n3 not in incomplete:
            rows += k.rows_for(n3, "NUTS3", k.VERSION, layer, variable, part)
    return rows, total


def transform() -> tuple[pd.DataFrame, dict]:
    old = setup()
    try:
        return _transform()
    finally:
        k.YEAR, k.SOURCE_ID, k.MAY_BE_EMPTY = old


def _transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    rows, totals = [], {}
    muni_nuts3 = k.load_muni_nuts3()
    for tid in k.TABLES:
        r, totals[tid] = read_table(tid, labels, muni_nuts3)
        rows += r
    if len(set(totals.values())) != 1:
        raise ValueError(f"unexpected population bases: {totals}")
    covered = {(r["variable"], r["region_id"]) for r in rows}
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", f"{k.MUNI_VERSION}.regions.csv")])
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, _ in k.TABLES.values()
            for bv, level, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if level in k.GAP_LEVELS + (k.MUNI_LEVEL,) and (variable, rid) not in covered]
    print("totals", totals)
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
