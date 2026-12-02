"""Albanian 2011 census by prefecture (INSTAT PX-Web, JSON-stat; download_instat_albania_census2011_timeline.py)
-> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/albania/instat_census2011_timeline/<table>.{en,sq}.json
Writes  data/processed/shqiperia_instat_census2011_timeline.csv and the .labels_en.json sidecar

  Census_P_1112 ethnic and cultural affiliation -> culture/ethnicity
  Census_P_1113 religious affiliation           -> religion/religion
  CENSUS_P_1114 mother tongue                   -> language/mother_tongue
  CENSUS_P_1111 citizenship (sex Total)         -> culture/citizenship: Albanian / Albanian and other / Other
                citizenship / Without citizenship. The countries listed under "Albanian and other" and under
                "Other citizenship" are breakdowns of those two rows (checked) and are not used, so no label is
                built from two published ones.
  CENSUS_P_1103 country of birth (sex and age Total) -> culture/country_of_birth: Albania / Abroad
Measure "Resident population" (the percentage measure is not read). The 12 prefectures = NUTS 3 (NUTS2024 AL011-AL035,
by name without diacritics, as for 2023); Albania (NUTS0 AL) = sum of the 12 prefectures, the national tables of the
same census giving the same totals. NUTS 2 is not used (as for 2023). Every partition must add up exactly to the
published Total (checked); share = value / Total. The 2015 reform merged communes into municipalities inside the
prefectures; no prefecture boundary change is recorded (see SOURCE.md). `category` = the Albanian label (blanks
normalised); English label = the 2023 census one for the same Albanian wording, otherwise the English interface's.
All other NUTS0/NUTS3 regions get 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_instat_albania import cell, fold, prefecture_codes  # noqa: E402

SOURCE_ID = "albania/instat_census2011_timeline"
RAW = schema.RAW_DIR / "albania" / "instat_census2011_timeline"
OUT = schema.PROCESSED_DIR / "shqiperia_instat_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "shqiperia_instat_census2011_timeline.labels_en.json"
YEAR = 2011
# variable: (layer, table, category dimension, {dimension: code} fixed, category codes used (None = all))
TABLES = {
    "ethnicity": ("culture", "Census_P_1112", "Perkatesia", {"ContentsCode": "instat1"}, None),
    "religion": ("religion", "Census_P_1113", "Perkatesia_fetare ", {"ContentsCode": "instat1"}, None),
    "mother_tongue": ("language", "CENSUS_P_1114", "GjuhaAmtare", {"ContentsCode": "instat1"}, None),
    "citizenship": ("culture", "CENSUS_P_1111", "Shtetesia", {"Gjinia": "1"}, ("01", "02", "03", "11", "17")),
    "country_of_birth": ("culture", "CENSUS_P_1103", "VendiLindjes", {"Gjinia": "1", "GrupMoshat": "01"}, None),
}
TOTAL_EN = "Total"
BREAKDOWNS = {"03": ("04", "05", "06", "07", "08", "09", "10"), "11": ("12", "13", "14", "15", "16")}   # citizenship


def load(table: str, lang: str) -> dict:
    return json.loads((RAW / f"{table}.{lang}.json").read_bytes().decode("utf-8-sig"))["dataset"]


def label(s: str) -> str:
    return " ".join(str(s).split())


def transform() -> tuple[pd.DataFrame, dict]:
    codes = prefecture_codes()
    cats_cfg = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2023 = {e["original"]: e.get("en") for entries in (cats_cfg.get("albania/instat_census2023") or {}).values()
              for e in entries}
    rows, labels_en = [], {}
    for variable, (layer, table, cdim, fixed, used) in TABLES.items():
        ds_en, ds_sq = load(table, "en"), load(table, "sq")
        pdim = ds_en["dimension"]["id"][0]
        cen = ds_en["dimension"][cdim]["category"]["label"]
        csq = ds_sq["dimension"][cdim]["category"]["label"]
        total_code = next(c for c, lab in cen.items() if label(lab) == TOTAL_EN)
        cat_codes = [c for c in (used or cen) if c != total_code]
        values: dict[str, dict[str, int]] = {}
        totals: dict[str, int] = {}
        for qcode, qname in ds_en["dimension"][pdim]["category"]["label"].items():
            rid = codes[fold(qname)]
            get = lambda c: cell(ds_en, {**fixed, pdim: qcode, cdim: c})   # noqa: E731
            if any(get(c)[1] for c in [total_code] + list(cen)):
                raise ValueError(f"{variable} {rid}: flagged cell")
            v = {c: int(get(c)[0] or 0) for c in cen}
            if sum(v[c] for c in cat_codes) != v[total_code]:
                raise ValueError(f"{variable} {rid}: categories {sum(v[c] for c in cat_codes)} vs total {v[total_code]}")
            if variable == "citizenship" and any(sum(v[k] for k in ks) != v[p] for p, ks in BREAKDOWNS.items()):
                raise ValueError(f"{variable} {rid}: country breakdowns do not add up")
            values[rid] = {label(csq[c]): v[c] for c in cat_codes}
            totals[rid] = v[total_code]
        if len(values) != 12:
            raise ValueError(f"{variable}: {len(values)} prefectures")
        values["AL"] = {c: sum(values[r][c] for r in list(values)) for c in next(iter(values.values()))}
        totals["AL"] = sum(totals.values())
        for rid, d in values.items():
            rows += [dict(region_id=rid, level="NUTS0" if rid == "AL" else "NUTS3", boundary_version="NUTS2024",
                          year=YEAR, layer=layer, variable=variable, category=c, value=v, share=v / totals[rid],
                          source_id=SOURCE_ID) for c, v in d.items() if v]
        labels_en[variable] = {label(csq[c]): en2023.get(label(csq[c])) or label(cen[c]) for c in cat_codes}
        print(variable, len(values), "regions, Albania total", totals["AL"], "-", len(cat_codes), "categories")
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, *_r) in TABLES.items()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
