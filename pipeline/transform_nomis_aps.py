"""United Kingdom, ONS Annual Population Survey via Nomis (NM_17_5), Jul 2025 - Jun 2026 -> common format
(QUESTIONS.md Q62 = A: a variant of the country-of-birth and nationality modes; the censuses stay the main variable).

Reads   data/raw/uk/nomis_aps_nm17/nm_17_5_birth_nationality_jul_2025_jun_2026.csv  (download_nomis_aps_birth_nationality.py)
Writes  data/processed/uk_nomis_aps.csv and the .labels_en.json sidecar (display labels without the
        "Percentage of population who are" prefix: "White, UK born"...; design decision)

The newest official figures on country of birth and nationality by local authority (England, Wales, Scotland; the
APS does not cover Northern Ireland here). Only 4 published categories per variable, crossing ethnic group (white /
ethnic minority) with UK born / not UK born, or with UK national / not UK national:
  culture/country_of_birth_aps   variables 861-864 "Percentage of population who are white UK born", ...
  culture/citizenship_aps        variables 881-884 "... white UK national", ...
`category` = the variable label as published; shares = the published percentage ("Variable" measure) / 100, value =
the published numerator (persons, rounded by ONS; missing where ONS gives a percentage without it). The four
percentages add up to 100 % up to rounding. Where ONS suppresses some categories of an area (small samples, status
F/Q), their share, 100 % minus the published ones, is the residual "Not published (suppressed survey estimate)"
(Q16 = B); an area without any published percentage is 'no data'. It is a survey: the panel note gives the 95 %
confidence intervals' size. Year 2026 (end of the 12-month period); the period is shown in full by the web.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "uk/nomis_aps_nm17"
RAW = schema.RAW_DIR / "uk" / "nomis_aps_nm17" / "nm_17_5_birth_nationality_jul_2025_jun_2026.csv"
OUT = schema.PROCESSED_DIR / "uk_nomis_aps.csv"
LABELS_OUT = schema.PROCESSED_DIR / "uk_nomis_aps.labels_en.json"
PREFIX = "Percentage of population who are "
BOUNDARY = "UKLAD2023"
LEVEL = "local_authority"
YEAR = 2026
LAYER = "culture"
VARIABLES = {"country_of_birth_aps": [861, 862, 863, 864], "citizenship_aps": [881, 882, 883, 884]}
RESIDUAL = "Not published (suppressed survey estimate)"
TOLERANCE = 0.002   # four percentages rounded to 0.1 point


def transform() -> pd.DataFrame:
    d = pd.read_csv(RAW)
    if set(d["DATE_NAME"]) != {"Jul 2025-Jun 2026"}:
        raise ValueError(f"unexpected period {set(d['DATE_NAME'])}")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY}.regions.csv", dtype=str)
    known = set(cat["region_id"])
    if set(d["GEOGRAPHY_CODE"]) - known:
        raise ValueError(f"areas not in {BOUNDARY}: {sorted(set(d['GEOGRAPHY_CODE']) - known)[:5]}")
    rows = []
    for variable, codes in VARIABLES.items():
        v = d[d["VARIABLE"].isin(codes)]
        pct = v[v["MEASURES_NAME"] == "Variable"].pivot(index="GEOGRAPHY_CODE", columns="VARIABLE", values="OBS_VALUE")
        num = v[v["MEASURES_NAME"] == "Numerator"].pivot(index="GEOGRAPHY_CODE", columns="VARIABLE", values="OBS_VALUE")
        label = v.drop_duplicates("VARIABLE").set_index("VARIABLE")["VARIABLE_NAME"]
        covered = set()
        for area, p in pct.iterrows():
            p = p.dropna()
            if p.empty:
                continue
            total = p.sum() / 100
            if total > 1 + TOLERANCE:
                raise ValueError(f"{variable} {area}: published percentages add up to {total:.3f}")
            covered.add(area)
            for code, share in p.items():
                n = num.at[area, code] if area in num.index and code in num.columns else None
                rows.append(dict(region_id=area, level=LEVEL, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                                 variable=variable, category=label[code],
                                 value=None if n is None or pd.isna(n) else float(n), share=share / 100,
                                 source_id=SOURCE_ID))
            if len(p) < len(codes) and 1 - total > TOLERANCE:
                rows.append(dict(region_id=area, level=LEVEL, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                                 variable=variable, category=RESIDUAL, value=None, share=1 - total,
                                 source_id=SOURCE_ID))
        rows += [dict(region_id=rid, level=LEVEL, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in sorted(known - covered)]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def display_label(category: str) -> str:
    """"Percentage of population who are white not UK born" -> "White, not UK born"."""
    if not category.startswith(PREFIX):
        return category
    m = re.fullmatch(r"(white|ethnic minority) (.+)", category[len(PREFIX):])
    if not m:
        raise ValueError(f"unexpected label {category!r}")
    return f"{m.group(1).capitalize()}, {m.group(2)}"


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    labels = {v: {c: display_label(c) for c in sorted(g["category"].unique())} for v, g in d.groupby("variable")}
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; areas", d.groupby("variable")["region_id"].nunique().to_dict(),
          "; with residual", d[d["category"] == RESIDUAL].groupby("variable").size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
