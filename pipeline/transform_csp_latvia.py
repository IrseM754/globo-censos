"""Latvia population-register statistics (CSP PxWeb JSON-stat extracts, 1 January of the latest year) ->
common format (QUESTIONS.md Q11 = A: shown as "population register, 1 Jan <year>").

Tables (sex = total, unit = number):
  IRE031 ethnicity         -> culture/ethnicity
  IRV031 citizenship       -> culture/citizenship
  IRV071 country of birth  -> culture/country_of_birth

`category` = Latvian label as published (lv extract); the English label of the same code (en extract) goes to
the .labels_en.json sidecar. The first item (TOTAL) is the total. Country of birth: the published items are
nested (see SOURCE.md); each region uses the finest complete published partition: FINE_BIRTH when none of
its items is suppressed, else COARSE_BIRTH, else 'no data'. Every partition must add up exactly to the
published total (share = value / total). Suppressed cells ("…") are never filled.

Geography: Latvia -> NUTS0 LV and NUTS2 LV00 (same territory); the statistical-region rows whose code is a
NUTS 2024 NUTS3 code (LV00A, LV00B, LV00C, LV009, LV005; the pre-2024 regions are not used); territorial
units `LV<7 digits>` whose `LV_<7 digits>` is a GISCO LAU 2024 unit (7 State cities + municipalities), with
the Latvian name checked against the LAU name. Madona and Varakļāni were merged on 1 July 2025: the merged
municipality (area code LV0038001) goes to the derived boundary LVMERGE2025 `LV_0038001` (the two LAU 2024 polygons
dissolved, pipeline/transform_boundaries_latvia_madona.py; QUESTIONS.md Q17 = 1A), and the two former LAU 2024
units, without data in the reference year, get 'no data', as do all other NUTS2024 / LAU2024 regions of those levels.

Writes data/processed/latvija_csp_register.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "latvija/csp_register"
RAW = schema.RAW_DIR / "latvija" / "csp_register"
OUT = schema.PROCESSED_DIR / "latvija_csp_register.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "latvija_csp_register.labels_en.json"
AREA = "AREA"
COUNTRY_CODE = "LV"
COUNTRY_REGIONS = {"LV": ("NUTS0", "NUTS2024"), "LV00": ("NUTS2", "NUTS2024")}
LAU_RE = re.compile(r"LV(\d{7})")
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU"),
              ("LVMERGE2025", "LAU")}
# Units published after LAU 2024 -> derived boundary (area code -> region_id in LVMERGE2025).
DERIVED = {"LV0038001": "LV_0038001"}
FINE_BIRTH = ["LV", "EU27_2020_X_LV", "UK", "CIS", "OTH"]
COARSE_BIRTH = ["LV", "EU27_2020_X_LV", "NEU27_2020"]
# table -> (layer, variable, category dimension, partitions to try in order; None = every item but the total)
TABLES = {
    "IRE031": ("culture", "ethnicity", "ETHNICITY", None),
    "IRV031": ("culture", "citizenship", "CITIZEN", None),
    "IRV071": ("culture", "country_of_birth", "COUNTRY_BIRTH", [FINE_BIRTH, COARSE_BIRTH]),
}
TOTAL = "TOTAL"


def clean(s) -> str:
    return " ".join(str(s).split()).lstrip(".").strip()


DATE_NOTE_RE = re.compile(r"\s*\((?:līdz|no|until|from)\s+[\d.]+\)$")


def base_name(label: str) -> str:
    """Label without a trailing validity note such as "(līdz 01.07.2025.)"."""
    return DATE_NOTE_RE.sub("", clean(label))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def ordered(js: dict, dim: str) -> list[str]:
    idx = js["dimension"][dim]["category"]["index"]
    return sorted(idx, key=idx.get)


def cells(js: dict, cat: str) -> dict[str, dict[str, int | None]]:
    """{area code: {category code: value or None}}; every other dimension must have one item."""
    ids, sizes = js["id"], js["size"]
    for d, n in zip(ids, sizes):
        if d not in (cat, AREA) and n != 1:
            raise ValueError(f"dimension {d} is not fixed to one item")
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        strides[d] = s
        s *= n
    apos = js["dimension"][AREA]["category"]["index"]
    cpos = js["dimension"][cat]["category"]["index"]
    return {a: {c: js["value"][ap * strides[AREA] + cp * strides[cat]] for c, cp in cpos.items()}
            for a, ap in apos.items()}


def year_of(js: dict) -> int:
    years = ordered(js, "TIME")
    if len(years) != 1:
        raise ValueError(f"expected one year, got {years}")
    return int(years[0])


def choose_partition(vals: dict, partitions: list[list[str]]) -> list[str] | None:
    """The first partition whose items and total are all published (not suppressed), or None."""
    if vals.get(TOTAL) is None:
        return None
    for part in partitions:
        if all(vals.get(c) is not None for c in part):
            return part
    return None


def regions(areas: dict[str, str], nuts3: set[str], lau: dict[str, str],
            derived: dict[str, str] | None = None) -> dict[str, tuple[str, str, str]]:
    """{area code: (region_id, level, boundary_version)} for NUTS3 and LAU rows. `areas` = {code: Latvian
    label}, `lau` = {LAU id: national name}; a LAU unit's label must equal its LAU name. `derived` =
    {LVMERGE2025 id: name} for units created after LAU 2024 (label must equal the name)."""
    derived = derived or {}
    out = {}
    for code, label in areas.items():
        if code in nuts3:
            out[code] = (code, "NUTS3", "NUTS2024")
        elif (m := LAU_RE.fullmatch(code)) and f"LV_{m.group(1)}" in lau:
            rid = f"LV_{m.group(1)}"
            if base_name(label) != lau[rid]:
                raise ValueError(f"{code}: label {clean(label)!r} != LAU name {lau[rid]!r}")
            out[code] = (rid, "LAU", "LAU2024")
        elif code in DERIVED and DERIVED[code] in derived:
            rid = DERIVED[code]
            if clean(label) != derived[rid]:
                raise ValueError(f"{code}: label {clean(label)!r} != LVMERGE2025 name {derived[rid]!r}")
            out[code] = (rid, "LAU", "LVMERGE2025")
    return out


def read_table(tid: str, labels: dict, nuts3: set[str], lau: dict[str, str],
               derived: dict[str, str] | None = None) -> tuple[list[dict], int, dict]:
    layer, variable, cat, partitions = TABLES[tid]
    en, lv = load(RAW / f"{tid}.en.json"), load(RAW / f"{tid}.lv.json")
    if en["value"] != lv["value"] or ordered(en, cat) != ordered(lv, cat):
        raise ValueError(f"{tid}: en and lv extracts differ")
    year = year_of(lv)
    items = ordered(lv, cat)
    if items[0] != TOTAL:
        raise ValueError(f"{tid}: first item is not the total: {items[0]}")
    partitions = partitions or [items[1:]]
    lab_en = en["dimension"][cat]["category"]["label"]
    lab_lv = lv["dimension"][cat]["category"]["label"]
    data = cells(lv, cat)
    targets = {COUNTRY_CODE: list(COUNTRY_REGIONS.items())}
    for code, (rid, lvl, bv) in regions(lv["dimension"][AREA]["category"]["label"], nuts3, lau, derived).items():
        targets[code] = [(rid, (lvl, bv))]
    rows, used = [], {}
    for code, tgts in targets.items():
        vals = data[code]
        part = choose_partition(vals, partitions)
        if part is None:
            continue
        total = vals[TOTAL]
        if sum(vals[c] for c in part) != total:
            raise ValueError(f"{tid} {code}: partition {sum(vals[c] for c in part)} != total {total}")
        used[tuple(part)] = used.get(tuple(part), 0) + 1
        for c in part:
            labels.setdefault(variable, {})[clean(lab_lv[c])] = clean(lab_en[c])
        for rid, (lvl, bv) in tgts:
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                          variable=variable, category=clean(lab_lv[c]), value=vals[c],
                          share=vals[c] / total, source_id=SOURCE_ID)
                     for c in part if vals[c]]
    return rows, year, used


def catalog() -> pd.DataFrame:
    return pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str,
                                  keep_default_na=False) for v in ("NUTS2024", "LAU2024", "LVMERGE2025")])


def transform() -> tuple[pd.DataFrame, dict, dict]:
    reg = catalog()
    nuts3 = set(reg.loc[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("LV"), "region_id"])
    lv_lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("LV_")]
    lau = {rid: clean(n) for rid, n in zip(lv_lau["region_id"], lv_lau["name"])}
    merged = reg[reg["boundary_version"] == "LVMERGE2025"]
    derived = {rid: clean(n) for rid, n in zip(merged["region_id"], merged["name"])}
    if set(derived) != set(DERIVED.values()):
        raise ValueError(f"LVMERGE2025 catalog {sorted(derived)} != {sorted(DERIVED.values())}")
    labels: dict = {}
    rows, years, report = [], set(), {}
    for tid in TABLES:
        r, year, used = read_table(tid, labels, nuts3, lau, derived)
        rows += r
        years.add(year)
        report[tid] = used
    if len(years) != 1:
        raise ValueError(f"tables refer to different years: {sorted(years)}")
    year = years.pop()
    covered = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _, _ in TABLES.values():
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None,
                              share=None, source_id=SOURCE_ID)
                         for rid in g["region_id"] if (layer, variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels, report


def main() -> int:
    df, labels, report = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", int(d["year"].iloc[0]), d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("partitions used:", report)
    lv_lau = d[(d["level"] == "LAU")]["region_id"].unique()
    print("LV LAU without data:", sorted(set(df[(df["level"] == "LAU") & df["region_id"].str.startswith("LV_")]
                                             ["region_id"]) - set(lv_lau)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
