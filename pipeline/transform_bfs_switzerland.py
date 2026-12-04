"""Swiss population register statistics STATPOP (FSO) -> common format.

Files: see data/raw/switzerland/bfs_statpop/SOURCE.md.
  citizenship.partNN.json   citizenship (country)            -> culture/citizenship_country
  birthplace.partNN.json    place of birth (CH / abroad)     -> culture/country_of_birth
Permanent resident population on 31 December of the reference year (register, full count, not a sample). Each
variable is one answer per person; the items add up exactly to the published total (checked), so
share = value / total. Zeros are not written. `category` = the English label published by the FSO (the API's
English edition; the German edition is kept in the raw metadata).

Geography: commune rows (`......<FSO number> <name>`) -> GISCO LAU 2024 `CH_CH<number zero-padded to 4>`, name
checked. The table uses the commune state of its latest year; communes touched by a mutation since 1 January 2024
(mergers, absorptions, territory exchanges: every initial and terminal commune of `mutations.csv`) no longer match
their LAU 2024 polygon and are left as 'no data' there, as are the LAU 2024 units without residents (lakes,
communal forests). Instead they go to the derived boundary CHMERGE2025 (QUESTIONS.md Q26.1 = A; built by
transform_boundaries_switzerland_mergers.py from the same mutation list): each derived unit holds one current
commune (a merger) or two (a territory exchange, data summed), name checked against the table. Communes are checked to add up
to their canton and to Switzerland. The published Switzerland row of the citizenship table is written at NUTS 0
(newer than Eurostat's census 2021 table, for the "Countries" view); the place-of-birth table only tells Switzerland
from abroad, so at NUTS 0 Eurostat's breakdown by country stays. At NUTS 2/3 Eurostat's cens_21cob_r3 /
cens_21ctz_r3 fill these modes.

Writes data/processed/switzerland_bfs_statpop.parquet.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "switzerland/bfs_statpop"
RAW = schema.RAW_DIR / "switzerland" / "bfs_statpop"
OUT = schema.PROCESSED_DIR / "switzerland_bfs_statpop.parquet"
MUTATIONS = RAW / "mutations.csv"
DERIVED_VERSION = "CHMERGE2025"
DERIVED_GEOJSON = schema.BOUNDARIES_DIR / f"{DERIVED_VERSION}.geojson"
REGION_DIM = "Kanton (-) / Bezirk (>>) / Gemeinde (......)"
TOTAL = "-99999"
SWITZERLAND = "8100"
COUNTRY_LEVEL = ("citizenship_country",)   # variables also written for Switzerland as a whole (see the docstring)
# variable -> (extract name, dimension with the categories)
TABLES = {"citizenship_country": ("citizenship", "Staatsangehörigkeit"),
          "country_of_birth": ("birthplace", "Geburtsort")}
COMMUNE_RE = re.compile(r"^\.{6}(\d{4}) (.+)$")


def read_extract(name: str, cat_dim: str) -> tuple[dict, dict, dict]:
    """Return ({(region code, category code): value}, region code -> label, category code -> label)."""
    parts = sorted(RAW.glob(f"{name}.part*.json"))
    if not parts:
        raise FileNotFoundError(f"{RAW / name}.part*.json")
    values, regions, cats = {}, {}, {}
    for p in parts:
        js = json.loads(p.read_text(encoding="utf-8"))
        ids, sizes = js["id"], js["size"]
        codes = []
        for d in ids:
            cat = js["dimension"][d]["category"]
            order = sorted(cat["index"], key=cat["index"].get)
            codes.append(order)
            if d == REGION_DIM:
                regions.update({c: cat["label"][c] for c in order})
            elif d == cat_dim:
                cats.update({c: cat["label"][c] for c in order})
        others = [i for i, d in enumerate(ids) if d not in (REGION_DIM, cat_dim)]
        if any(sizes[i] != 1 for i in others):
            raise ValueError(f"{p.name}: more than one value in a fixed dimension")
        ri, ci = ids.index(REGION_DIM), ids.index(cat_dim)
        for flat, v in enumerate(js["value"]):
            idx, rest = [], flat
            for s in reversed(sizes):
                idx.append(rest % s)
                rest //= s
            idx.reverse()
            if v is None:
                raise ValueError(f"{p.name}: empty cell")
            values[(codes[ri][idx[ri]], codes[ci][idx[ci]])] = int(v)
    return values, regions, cats


def norm(name: str) -> str:
    s = unicodedata.normalize("NFC", str(name)).casefold()
    return re.sub(r"\s+", " ", s).strip()


def mutated_communes() -> set[str]:
    text = MUTATIONS.read_bytes().decode("utf-8-sig")
    out = set()
    for r in csv.DictReader(io.StringIO(text)):
        out |= {r["InitialCode"], r["TerminalCode"]}
    return {c.zfill(4) for c in out if c}


def derived_units() -> list[tuple[str, list[str], str]]:
    """[(CHMERGE2025 region_id, [FSO numbers of its current communes], name)] from the derived geometry."""
    fc = json.loads(DERIVED_GEOJSON.read_text(encoding="utf-8"))
    return [(f["properties"]["region_id"], [c[-4:] for c in f["properties"]["communes"]], f["properties"]["name"])
            for f in fc["features"]]


def transform() -> pd.DataFrame:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_names = dict(zip(lau["region_id"], lau["name"]))
    mutated = mutated_communes()
    derived = derived_units()
    in_derived = {n for _, nums, _ in derived for n in nums}
    if not in_derived <= mutated:
        raise ValueError(f"derived units hold communes outside the mutation list: {sorted(in_derived - mutated)}")
    rows = []
    for variable, (name, cat_dim) in TABLES.items():
        values, regions, cats = read_extract(name, cat_dim)
        items = [c for c in cats if c != TOTAL]
        communes, cantons, canton_of, code_of = {}, [], {}, {}
        current = None
        for code, label in regions.items():   # ordered: Switzerland, canton, its districts and communes, ...
            m = COMMUNE_RE.match(label)
            if label.startswith("- "):
                current = code
                cantons.append(code)
            elif m:
                if m.group(1) != code.zfill(4)[-4:]:
                    raise ValueError(f"commune code {code} != label {label!r}")
                communes[m.group(1)] = m.group(2)
                canton_of[m.group(1)] = current
                code_of[m.group(1)] = code
        if len(cantons) != 26:
            raise ValueError(f"{variable}: {len(cantons)} cantons")
        # Partitions, and communes adding up to their canton and to Switzerland, item by item.
        for cat in items + [TOTAL]:
            ch = values[(SWITZERLAND, cat)]
            if sum(values[(k, cat)] for k in cantons) != ch:
                raise ValueError(f"{variable} {cat}: cantons do not add up to Switzerland")
            if sum(values[(code_of[n], cat)] for n in communes) != ch:
                raise ValueError(f"{variable} {cat}: communes do not add up to Switzerland")
            for k in cantons:
                if sum(values[(code_of[n], cat)] for n, c in canton_of.items() if c == k) != values[(k, cat)]:
                    raise ValueError(f"{variable} {cat}: communes do not add up to canton {k}")
        # Switzerland as a whole (NUTS 0): the published row of the table (COUNTRY_LEVEL variables only).
        total = values[(SWITZERLAND, TOTAL)]
        vals = {cats[c]: values[(SWITZERLAND, c)] for c in items}
        if sum(vals.values()) != total or total <= 0:
            raise ValueError(f"{variable} Switzerland: partition {sum(vals.values())} != total {total}")
        if variable in COUNTRY_LEVEL:
            rows += [dict(region_id="CH", level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer="culture",
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
        for number, cname in communes.items():
            rid = f"CH_CH{number}"
            if rid not in lau_names or number in mutated:
                continue
            if norm(lau_names[rid]) != norm(cname):
                raise ValueError(f"commune {number} {cname!r} != LAU {lau_names[rid]!r}")
            code = code_of[number]
            total = values[(code, TOTAL)]
            vals = {cats[c]: values[(code, c)] for c in items}
            if sum(vals.values()) != total or total <= 0:
                raise ValueError(f"{variable} {rid}: partition {sum(vals.values())} != total {total}")
            rows += [dict(region_id=rid, level="LAU", boundary_version="LAU2024", year=YEAR, layer="culture",
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
        for rid, nums, uname in derived:
            missing = [n for n in nums if n not in communes]
            if missing or " + ".join(communes[n] for n in nums) != uname:
                raise ValueError(f"{variable} {rid}: communes {nums} / {uname!r} not in the table as such")
            total = sum(values[(code_of[n], TOTAL)] for n in nums)
            vals = {cats[c]: sum(values[(code_of[n], c)] for n in nums) for c in items}
            if sum(vals.values()) != total or total <= 0:
                raise ValueError(f"{variable} {rid}: partition {sum(vals.values())} != total {total}")
            rows += [dict(region_id=rid, level="LAU", boundary_version=DERIVED_VERSION, year=YEAR,
                          layer="culture", variable=variable, category=c, value=v, share=v / total,
                          source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level="LAU", boundary_version="LAU2024", year=YEAR, layer="culture",
                 variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable in TABLES for rid in lau.loc[lau["level"] == "LAU", "region_id"]
            if (variable, rid) not in covered]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    gaps += [dict(region_id=rid, level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer="culture",
                  variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for variable in COUNTRY_LEVEL for rid in nuts.loc[nuts["level"] == "NUTS0", "region_id"] if rid != "CH"]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def reference_year() -> int:
    js = json.loads(next(iter(sorted(RAW.glob("citizenship.part*.json")))).read_text(encoding="utf-8"))
    years = list(js["dimension"]["Jahr"]["category"]["index"])
    if len(years) != 1:
        raise ValueError(f"expected one year, got {years}")
    return int(years[0])


YEAR = reference_year() if any(RAW.glob("citizenship.part*.json")) else None


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", YEAR)
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("categories:", d.groupby("variable")["category"].nunique().to_dict())
    ch = d[d["region_id"].str.startswith("CH_")]
    print("population covered:", ch[ch["variable"] == "country_of_birth"]["value"].sum())
    return 0


if __name__ == "__main__":
    sys.exit(main())
