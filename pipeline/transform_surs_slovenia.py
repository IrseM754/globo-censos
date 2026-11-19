"""Slovenian Census 2002 (SURS, SiStat PxWeb tables by statistical region) -> common format.

Slovenia's 2011 and 2021 censuses were register-based and did not collect ethnicity, religion or
language, so the 2002 census is the most recent official source (Q12). Tables used (2002 statistical
regions, 12 + Slovenia):
  05W2209S ethnic affiliation (detailed)        -> culture / ethnicity
  05W2210S religion (detailed)                  -> religion / religion
  05W2207S mother tongue                        -> language / mother_tongue
  05W2211S language of conversation in family   -> language / language_at_home

Region mapping (Q12 = B for religion and language, A for ethnicity):
- The 2002 statistical regions are matched to the NUTS2024 NUTS3 regions by name; two were renamed
  later (Spodnjeposavska -> Posavska, Notranjsko-kraška -> Primorsko-notranjska).
- A region is *exact* when its 2002 population equals the 2002 population of the current NUTS3
  territory. The latter is the sum, by current NUTS3 (official LAU 2024 -> NUTS 2024 table), of the
  census 2002 population recalculated by SURS to the municipalities of 1 January 2007 (0558601S).
  The two municipalities created later were split from municipalities of the same NUTS3, checked
  with the official half-yearly population series 05C4004S (see LATER_SPLITS). Equal totals mean the
  region is made of the same 2002 municipalities as today, so the regional figure is exactly the sum
  of those municipalities (option B; the municipal tables themselves cannot be summed because most
  municipalities have confidential cells).
- religion, mother_tongue, language_at_home: only exact regions; the others get 'no data'.
- ethnicity: all 12 regions, as a mode marked "2002 statistical regions" (option A; the panel note
  says which regions differ from today's boundaries).
Cells flagged 'z' (confidential) are never filled: the published items are kept and the explicit residual
"Not published (confidential)" = published regional total - sum of the published items is added
(QUESTIONS.md Q16 = B); a region whose total is not published gets 'no data'. '-' means zero. The partition must add up exactly to the published total.
NUTS0 (SI) uses the Slovenia row. Every other NUTS0/NUTS3 region of NUTS2024 gets 'no data'.

Writes data/processed/slovenija_surs_census2002.csv and .labels_en.json (Slovenian label -> English
label published by SURS in the same table).
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eslovenia/surs_census2002"
RAW = schema.RAW_DIR / "eslovenia" / "surs_census2002"
OUT = schema.PROCESSED_DIR / "slovenija_surs_census2002.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_census2002.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2002
# table -> (layer, variable, category codes that are totals/subtotals, all_regions)
TABLES = {
    "05W2209S": ("culture", "ethnicity", {"01", "02", "17"}, True),
    "05W2210S": ("religion", "religion", {"01"}, False),
    "05W2207S": ("language", "mother_tongue", {"01"}, False),
    "05W2211S": ("language", "language_at_home", {"01"}, False),
}
REGION_DIM = "STATISTIČNA REGIJA"
COUNTRY_CODE = "01"  # 'SLOVENIJA' row of the regional tables
RENAMED = {"Spodnjeposavska": "Posavska", "Notranjsko-kraška": "Primorsko-notranjska"}
# Municipalities created after 1 January 2007: code -> code of the 2007 municipality split.
LATER_SPLITS = {"212": "130", "213": "050"}  # Mirna <- Trebnje (2012), Ankaran <- Koper (2015)
# Obvious typos in the English labels published by SURS (display only; originals are Slovenian).
EN_FIXES = {"Didi not want to reply": "Did not want to reply", "Other Cristian": "Other Christian",
            "other": "Other"}


def norm(s: str) -> str:
    return unicodedata.normalize("NFC", str(s)).strip()


def load(table: str) -> dict:
    return json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))


def sl_labels(table: str) -> dict:
    """{variable code: {value code: Slovenian label}} from the Slovenian metadata."""
    meta = json.loads((RAW / f"{table}.meta.sl.json").read_text(encoding="utf-8"))
    return {v["code"]: {c: norm(t) for c, t in zip(v["values"], v["valueTexts"])}
            for v in meta["variables"]}


def cell(d: dict, coords: dict) -> tuple[float | None, str | None]:
    """Value and status of the cell at {dimension: category code}; other dimensions -> first."""
    i = 0
    for dim, size in zip(d["id"], d["size"]):
        idx = d["dimension"][dim]["category"]["index"]
        i = i * size + (idx[coords[dim]] if dim in coords else 0)
    status = (d.get("status") or {}).get(str(i))
    return d["value"][i], status


def lau_nuts3() -> dict:
    t = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    t = t[t["lau_id"].str.startswith("SI_")]
    return dict(zip(t["lau_id"].str[3:], t["nuts3"]))


def nuts3_codes() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    si = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("SI")]
    return {norm(n): rid for n, rid in zip(si["name"], si["region_id"])}


def check_later_splits(nuts3: dict) -> None:
    """Each later municipality appears when its parent loses about as many inhabitants (05C4004S),
    and both lie in the same NUTS3, so 2007 municipalities still fall entirely in one NUTS3."""
    d = load("05C4004S")
    periods = sorted(d["dimension"]["POLLETJE"]["category"]["index"],
                     key=d["dimension"]["POLLETJE"]["category"]["index"].get)
    for child, parent in LATER_SPLITS.items():
        series = [(p, cell(d, {"OBČINE": child, "POLLETJE": p})[0],
                   cell(d, {"OBČINE": parent, "POLLETJE": p})[0]) for p in periods]
        first = next(k for k, (_, c, _) in enumerate(series) if c is not None)
        if first == 0:
            raise ValueError(f"municipality {child} exists at the start of the series")
        drop = series[first - 1][2] - series[first][2]
        born = series[first][1]
        if abs(drop - born) > 0.10 * born:  # half-year of migration in between
            raise ValueError(f"{child}: parent {parent} lost {drop}, child has {born}")
        if nuts3[child] != nuts3[parent]:
            raise ValueError(f"{child} and its parent {parent} are in different NUTS3 regions")


def region_map() -> tuple[dict, set]:
    """{2002 region code: NUTS3 id} and the set of exact region codes (see module docstring)."""
    nuts3 = lau_nuts3()
    check_later_splits(nuts3)
    codes = nuts3_codes()
    labels = sl_labels("05W2207S")[REGION_DIM]
    mapping = {c: codes[RENAMED.get(n, n)] for c, n in labels.items() if c != COUNTRY_CODE}
    if len(set(mapping.values())) != 12:
        raise ValueError("2002 regions do not map one-to-one onto the 12 NUTS3 regions")
    # 2002 population of each current NUTS3 territory from the 2007 recalculation.
    rec = load("0558601S")
    current = {}
    for code in rec["dimension"]["OBČINA"]["category"]["index"]:
        if code == "000":
            continue
        v, _ = cell(rec, {"OBČINA": code})
        current[nuts3[code]] = current.get(nuts3[code], 0) + v
    totals = load("05W2207S")  # mother tongue: no confidential totals
    exact = set()
    for c, rid in mapping.items():
        pop2002, _ = cell(totals, {REGION_DIM: c})
        if pop2002 == current[rid]:
            exact.add(c)
    if sum(current.values()) != cell(totals, {REGION_DIM: COUNTRY_CODE})[0]:
        raise ValueError("recalculated municipalities do not add up to Slovenia")
    return mapping, exact


RESIDUAL = "__not_published__"


def transform() -> tuple[pd.DataFrame, dict, dict]:
    mapping, exact = region_map()
    residuals: dict[str, list[str]] = {}
    rows: list[dict] = []
    labels: dict = {}
    report: dict = {"exact_regions": sorted(mapping[c] for c in exact)}
    for table, (layer, variable, subtotals, all_regions) in TABLES.items():
        d = load(table)
        cat_dim = d["id"][1]
        sl = sl_labels(table)[cat_dim]
        en = d["dimension"][cat_dim]["category"]["label"]
        cats = [c for c in sorted(sl) if c not in subtotals]
        for c in cats:
            labels.setdefault(variable, {})[sl[c]] = EN_FIXES.get(norm(en[c]), norm(en[c]))
        skipped = []
        for rc in [COUNTRY_CODE] + sorted(mapping):
            if rc != COUNTRY_CODE and not all_regions and rc not in exact:
                continue
            rid, level = ("SI", "NUTS0") if rc == COUNTRY_CODE else (mapping[rc], "NUTS3")
            total, _ = cell(d, {REGION_DIM: rc})
            vals, confidential = {}, False
            for c in cats:
                v, st = cell(d, {REGION_DIM: rc, cat_dim: c})
                if st == "z":
                    confidential = True
                vals[c] = 0 if v is None else v
            if confidential:
                if total is None:
                    skipped.append(rid)
                    continue
                residual = total - sum(vals.values())
                if residual <= 0:
                    raise ValueError(f"{table} {rid}: confidential cells but residual {residual}")
                vals[RESIDUAL] = residual
                residuals.setdefault(variable, []).append(rid)
                labels.setdefault(variable, {})[schema.NOT_PUBLISHED_CONFIDENTIAL] = schema.NOT_PUBLISHED_CONFIDENTIAL
            if sum(vals.values()) != total:
                raise ValueError(f"{table} {rid}: partition {sum(vals.values())} != total {total}")
            for c, v in vals.items():
                if v:
                    rows.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable,
                                     category=schema.NOT_PUBLISHED_CONFIDENTIAL if c == RESIDUAL else sl[c],
                                     value=v, share=v / total, source_id=SOURCE_ID))
        report[variable + "_total_not_published"] = skipped
        report[variable + "_residual_not_published"] = residuals.get(variable, [])
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _s, _a in TABLES.values():
        for level in ("NUTS0", "NUTS3"):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (variable, rid) not in have:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    df = schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))
    return df, labels, report


def main() -> int:
    df, labels, report = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print({v: sorted(g["region_id"].unique()) for v, g in d.groupby("variable")})
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
