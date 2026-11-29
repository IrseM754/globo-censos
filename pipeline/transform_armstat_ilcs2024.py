"""Armenia, ILCS 2024: permanent resident population by country of birth (Armstat, Migration Snapshot 2024,
table 5) -> common format (QUESTIONS.md Q70 = 1).

Reads   data/raw/armenia/armstat_ilcs2024/migration_profile__2024_en.txt   (download_armstat_ilcs2024.py)
Writes  data/processed/armenia_armstat_ilcs2024.csv and the .labels_en.json sidecar

The only official country-of-birth figure for Armenia newer than the 2022 census: a sample survey (Integrated Living
Conditions Survey 2024, weighted estimates), for the Republic of Armenia as a whole only and in the 10 groups Armstat
publishes. Variable `country_of_birth_group` (the "broad groups" variant of the country-of-birth mode, as Croatia,
Greece and Cyprus, Q68), region "AM" at level NUTS0 on the AMADM2024 polygon (transform_boundaries_armenia_marzes.py);
the 2022 census place of birth by marz stays the main variable at the marz level.

Rows of table 5, column "Absolute Numbers", as published: "Republic of Armenia" is printed without a figure and
followed by "of which:" Yerevan and "RA Regions (Marzes)"; those two rows are the published categories (their sum is
never added as a category of its own). Then Karabakh (Armstat's wording, kept as published: QUESTIONS.md Q70),
Russian Federation, Ukraine, Other CIS Countries, Georgia, Other European Countries, Syrian Arab Republic, Other
Countries. Checked: the rows add up exactly to "Total Population Framework" and each published share (one decimal)
matches count / total. `category` = the English label as published (Armstat publishes the table in English only), so
the English label is the same.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "armenia/armstat_ilcs2024"
TXT = schema.RAW_DIR / "armenia" / "armstat_ilcs2024" / "migration_profile__2024_en.txt"
OUT = schema.PROCESSED_DIR / "armenia_armstat_ilcs2024.csv"
LABELS_OUT = schema.PROCESSED_DIR / "armenia_armstat_ilcs2024.labels_en.json"
YEAR, LEVEL, BOUNDARY_VERSION, REGION = 2024, "NUTS0", "AMADM2024", "AM"
VARIABLE = "country_of_birth_group"
TITLE = "Table 5. Distribution of the Permanent Resident Population by Country of Birth (2024)"
TOTAL = "Total Population Framework"
HEADINGS = ["Republic of Armenia", "of which:"]   # printed without figures
CATEGORIES = ["Yerevan", "RA Regions (Marzes)", "Karabakh", "Russian Federation", "Ukraine", "Other CIS Countries",
              "Georgia", "Other European Countries", "Syrian Arab Republic", "Other Countries"]
ROW = re.compile(r"^(?P<label>\S.*?)\s{2,}(?P<count>[\d,]+)\s+(?P<share>\d+\.\d)$")


def table5(text: str) -> tuple[int, dict[str, tuple[int, float]]]:
    """Published total and {label: (count, published share %)} of table 5, in the printed order."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == TITLE)
    end = next(i for i in range(start, len(lines)) if lines[i].strip().startswith("Source: ILCS, 2024"))
    total, rows, labels = None, {}, []
    for line in lines[start + 1:end]:
        line = line.strip()
        if not line or line.startswith("Country of Birth"):
            continue
        m = ROW.match(line)
        if m is None:
            labels.append(line)
            continue
        label, count, share = m["label"].strip(), int(m["count"].replace(",", "")), float(m["share"])
        if label == TOTAL:
            total = count
        else:
            rows[label] = (count, share)
    if labels != HEADINGS or list(rows) != CATEGORIES or total is None:
        raise ValueError(f"unexpected layout of table 5: headings {labels}, rows {list(rows)}, total {total}")
    return total, rows


def transform() -> pd.DataFrame:
    total, rows = table5(TXT.read_text(encoding="utf-8"))
    if sum(c for c, _ in rows.values()) != total:
        raise ValueError(f"rows add up to {sum(c for c, _ in rows.values())}, published total {total}")
    for label, (count, share) in rows.items():
        if abs(round(100 * count / total, 1) - share) > 0.051:
            raise ValueError(f"{label}: {count} / {total} does not match the published {share} %")
    df = pd.DataFrame([dict(region_id=REGION, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR,
                            layer="culture", variable=VARIABLE, category=label, value=float(count),
                            share=count / total, source_id=SOURCE_ID)
                       for label, (count, _) in rows.items()], columns=schema.COLUMNS)
    return schema.coerce(df)


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps({VARIABLE: {c: c for c in df["category"]}}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(OUT, len(df), "categories; total", int(df["value"].sum()))
    print(df[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
