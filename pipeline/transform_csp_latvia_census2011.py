"""Latvia, census 2011, language mostly spoken at home (CSP table TSG11-07, country total) -> common format.

QUESTIONS.md Q17.2 = A: country level only, year visible ("census 2011"). Latvia -> NUTS0 LV and NUTS2 LV00
(same territory, as for the register data). The 7 published languages must add up exactly to the total.
`category` = Latvian label; the English label of the same code (first letter capitalised for display; the
API publishes them in lower case) goes to the .labels_en.json sidecar. Both editions must carry the same figures.

Writes data/processed/latvija_csp_census2011.csv and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "latvija/csp_census2011"
RAW = schema.RAW_DIR / "latvija" / "csp_census2011"
OUT = schema.PROCESSED_DIR / "latvija_csp_census2011.csv"
LABELS_OUT = schema.PROCESSED_DIR / "latvija_csp_census2011.labels_en.json"
YEAR = 2011
LANG_DIM = "Mājās pārsvarā lietotā valoda"
TARGETS = [("LV", "NUTS0"), ("LV00", "NUTS2")]


def extract(lang: str) -> tuple[list[str], dict[str, str], list[int]]:
    """(codes, {code: label}, values) of the language dimension; first code = TOTAL."""
    d = json.loads((RAW / f"TSG11-07.{lang}.json").read_text(encoding="utf-8-sig"))
    if any(n != 1 for dim, n in zip(d["id"], d["size"]) if dim != LANG_DIM):
        raise ValueError(f"{lang}: extract is not a single country/sex/age cell: {d['size']}")
    cat = d["dimension"][LANG_DIM]["category"]
    codes = sorted(cat["index"], key=cat["index"].get)
    if codes[0] != "TOTAL" or len(d["value"]) != len(codes):
        raise ValueError(f"{lang}: unexpected language dimension {codes}")
    if any(not isinstance(v, int) for v in d["value"]):
        raise ValueError(f"{lang}: missing values {d['value']}")
    return codes, cat["label"], d["value"]


def transform() -> tuple[pd.DataFrame, dict]:
    codes, lv, vals = extract("lv")
    codes_en, en, vals_en = extract("en")
    if codes != codes_en or vals != vals_en:
        raise ValueError("EN and LV editions differ")
    total, items = vals[0], vals[1:]
    if sum(items) != total:
        raise ValueError(f"partition {sum(items)} != total {total}")
    rows = [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=YEAR, layer="language",
                 variable="language_at_home", category=lv[c], value=v, share=v / total, source_id=SOURCE_ID)
            for rid, lvl in TARGETS for c, v in zip(codes[1:], items) if v]
    # every other NUTS0/NUTS2 region: 'no data' (validator coverage)
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    done = {rid for rid, _ in TARGETS}
    rows += [dict(region_id=rid, level=lvl, boundary_version="NUTS2024", year=YEAR, layer="language",
                  variable="language_at_home", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                  source_id=SOURCE_ID)
             for rid, lvl in zip(reg["region_id"], reg["level"]) if lvl in ("NUTS0", "NUTS2") and rid not in done]
    labels = {"language_at_home": {lv[c]: en[c][:1].upper() + en[c][1:] for c in codes[1:]}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    print(df[df["region_id"] == "LV"][["value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
