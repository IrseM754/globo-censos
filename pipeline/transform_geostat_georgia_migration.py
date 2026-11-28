"""Georgia, 2024 census: country of birth and country of citizenship of the whole of Georgia -> common format.

Reads   data/raw/georgia/geostat_census2024_migration/*.xlsx   (download_geostat_georgia_migration.py, en + ka)
Writes  data/processed/georgia_geostat_census2024_migration.csv and the .labels_en.json sidecar

Geostat publishes these two variables for the whole of Georgia only, so they go to region "GE" at level NUTS0 on the
GEADM2024 polygon (the enumerated units; transform_boundaries_georgia_regions.py), with Abkhazia (GE12) and the
Provisional Administration (GE48) as 'no data' (occupied territories, not enumerated). The regional and municipal
census data (ethnicity, native language, religion) stay on GEADM2019 / GEMUN2019.

Rows of the "Both sexes" block, column "Total":
  country_of_birth:    Georgia, the ten listed countries and "Other" (the "Foreign countries" subtotal is replaced by
                       its breakdown, which adds up to it: checked), "Not stated".
  citizenship_country: Georgia, the ten listed countries and "Other" (same check), "Dual citizenship", "Stateless",
                       "Not stated".
Each variable adds up to the published total (checked). `category` = the Georgian label (edition ka, Geostat's
original wording, as for the other 2024 census tables); the label of the English edition goes to the labels_en.json
sidecar for build_categories.py. Both editions must carry the same figures row by row (checked). EN_FIXES: the
English edition prints "Belorussia" for ბელარუსი; it is shown as "Belarus" (its current English short name).
build_dev_geojson.py gives the variables the "__national" keys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "georgia/geostat_census2024_migration"
RAW = schema.RAW_DIR / "georgia" / "geostat_census2024_migration"
OUT = schema.PROCESSED_DIR / "georgia_geostat_census2024_migration.csv"
LABELS_OUT = schema.PROCESSED_DIR / "georgia_geostat_census2024_migration.labels_en.json"
YEAR, LEVEL, BOUNDARY_VERSION, REGION = 2024, "NUTS0", "GEADM2024", "GE"
NOT_ENUMERATED = ["GE12", "GE48"]
TABLES = {"country_of_birth": "1_country_of_birth", "citizenship_country": "2_country_of_citizenship"}
FOREIGN, AMONG, TOTAL = "Foreign countries", "among them:", "Total"
EN_FIXES = {"Belorussia": "Belarus"}


def both_sexes(path: Path) -> list[tuple[str, float | None]]:
    """(label, total) of every row of the "Both sexes" block, from its "Total" row to the next sex block."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [(r[0], r[1]) for r in wb.worksheets[0].iter_rows(values_only=True)]
    wb.close()
    starts = [i for i, (a, b) in enumerate(rows) if a is None and isinstance(b, str)]   # "Both sexes", "Males", ...
    if len(starts) != 3:
        raise ValueError(f"{path.name}: expected three sex blocks, found {len(starts)}")
    block = rows[starts[0] + 1:starts[1]]
    return [(str(a).strip(), b) for a, b in block if a is not None]


def table(stem: str) -> tuple[float, dict[str, float], dict[str, str]]:
    """Total, {Georgian label: count} without the foreign subtotal, {Georgian label: English label}."""
    en, ka = both_sexes(RAW / f"{stem}.en.xlsx"), both_sexes(RAW / f"{stem}.ka.xlsx")
    if len(en) != len(ka) or any(a[1] != b[1] for a, b in zip(en, ka)):
        raise ValueError(f"{stem}: the en and ka editions differ")
    if en[0][0] != TOTAL:
        raise ValueError(f"{stem}: first row is {en[0][0]!r}")
    total = float(en[0][1])
    labels = [e for e, _ in en]
    i_foreign, i_among = labels.index(FOREIGN), labels.index(AMONG)
    if i_among != i_foreign + 1 or "Other" not in labels:
        raise ValueError(f"{stem}: unexpected layout {labels}")
    i_other = labels.index("Other")
    listed = range(i_among + 1, i_other + 1)              # the listed countries and "Other"
    if abs(sum(en[i][1] for i in listed) - en[i_foreign][1]) > 0.5:
        raise ValueError(f"{stem}: the countries do not add up to 'Foreign countries'")
    keep = [i for i in range(1, len(en)) if i not in (i_foreign, i_among)]
    counts = {ka[i][0]: float(en[i][1]) for i in keep}
    if len(counts) != len(keep):
        raise ValueError(f"{stem}: repeated Georgian labels")
    if abs(sum(counts.values()) - total) > 0.5:
        raise ValueError(f"{stem}: categories do not add up to the total")
    english = {ka[i][0]: EN_FIXES.get(en[i][0], en[i][0]) for i in keep}
    return total, counts, english


def transform() -> tuple[pd.DataFrame, dict]:
    rows, labels, totals = [], {}, set()
    for var, stem in TABLES.items():
        total, counts, english = table(stem)
        totals.add(total)
        labels[var] = english
        rows += [dict(region_id=REGION, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                      variable=var, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                 for c, v in counts.items() if v > 0]
        rows += [dict(region_id=r, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                      variable=var, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for r in NOT_ENUMERATED]
    if len(totals) != 1:
        raise ValueError(f"the two tables have different totals: {totals}")
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var, g in d.groupby("variable"):
        top = [(labels[var][c], round(s, 4)) for c, s in g.nlargest(4, "share")[["category", "share"]].values]
        print(var, len(g), "categories;", top)
    return 0


if __name__ == "__main__":
    sys.exit(main())
