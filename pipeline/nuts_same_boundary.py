"""NUTS 2021 regions that are the same territory as the NUTS 2024 region with the same code (QUESTIONS.md Q59 = A).

The total population (F2) is published for NUTS 2024 regions, while the modes drawn from the Eurostat 2021 census hub
use NUTS 2021 geometry. A NUTS 2024 population is shown on a NUTS 2021 region only when both have the same code AND
the same territory.

Which regions kept their territory is read from Eurostat's official list of changes NUTS 2021 - NUTS 2024
(data/raw/europa/eurostat_nuts_changes, download_eurostat_nuts_changes.py), sheets "NUTS2021- NUTS2024" (EU) and
"SR2021- SR2024" (statistical regions of the EFTA and candidate countries): a row whose 2021 and 2024 codes are equal
and whose change is empty or only a "Name change" is the same territory. Rows marked "art. 5(2a)" (boundary shifts
of less than 1 % of the population that keep the code, in Italy and Austria) are left out, as are recoded, merged and
redrawn regions. Comparing the GISCO 1:1 million polygons alone cannot do this: the two releases generalise the same
line differently (Stuttgart city, unchanged, overlaps by 99.2 %), so the polygon overlap is only reported, as a check
that the list and the geometry agree on which region is meant (MIN_OVERLAP).

Writes data/boundaries/NUTS2021_same_as_NUTS2024.csv (level, region_id, overlap), read by build_dev_geojson.py.

Usage: python nuts_same_boundary.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

CHANGES = schema.RAW_DIR / "europa" / "eurostat_nuts_changes" / "NUTS2021-NUTS2024.xlsx"
SHEETS = ["NUTS2021- NUTS2024", "SR2021- SR2024"]
SAME_TERRITORY_CHANGES = {"", "Name change"}
OLD = schema.BOUNDARIES_DIR / "NUTS2021.geojson"
NEW = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
OUT = schema.BOUNDARIES_DIR / "NUTS2021_same_as_NUTS2024.csv"
MIN_OVERLAP = 0.75   # sanity check only (see above); coastal generalisation differences reach ~20 % for small units
EQUAL_AREA = 3035


def unchanged_codes(path: Path = CHANGES) -> set[str]:
    """Codes whose territory is the same in NUTS 2021 and NUTS 2024, per Eurostat's list of changes."""
    wb = openpyxl.load_workbook(path, read_only=True)
    out = set()
    for sheet in SHEETS:
        rows = list(wb[sheet].iter_rows(values_only=True))
        head = [str(h or "").strip() for h in rows[0]]
        i21, i24, ich = head.index("Code 2021"), head.index("Code 2024"), head.index("Change")
        for r in rows[1:]:
            if r[i21] and r[i21] == r[i24] and str(r[ich] or "").strip() in SAME_TERRITORY_CHANGES:
                out.add(str(r[i21]).strip())
    if len(out) < 1000:
        raise ValueError(f"only {len(out)} unchanged codes read from {path.name}")
    return out


def overlaps(old: gpd.GeoDataFrame, new: gpd.GeoDataFrame, codes: set[str]) -> pd.DataFrame:
    """(level, region_id, overlap) of the codes present at the same level in both GISCO versions."""
    old = old.to_crs(EQUAL_AREA).set_index(["level", "region_id"])
    new = new.to_crs(EQUAL_AREA).set_index(["level", "region_id"])
    rows = []
    for key in old.index.intersection(new.index):
        if key[1] not in codes:
            continue
        a, b = old.geometry.loc[key], new.geometry.loc[key]
        a = a if a.is_valid else a.buffer(0)
        b = b if b.is_valid else b.buffer(0)
        larger = max(a.area, b.area)
        rows.append(dict(level=key[0], region_id=key[1], overlap=round(a.intersection(b).area / larger, 6) if larger else 0.0))
    return pd.DataFrame(rows, columns=["level", "region_id", "overlap"]).sort_values(["level", "region_id"])


def main() -> int:
    codes = unchanged_codes()
    cols = ["level", "region_id", "geometry"]
    df = overlaps(gpd.read_file(OLD)[cols], gpd.read_file(NEW)[cols], codes)
    bad = df[df["overlap"] < MIN_OVERLAP]
    if not bad.empty:
        raise ValueError(f"listed as unchanged but the polygons differ: {bad.to_dict('records')[:5]}")
    df.to_csv(OUT, index=False)
    print(f"{OUT}: {len(df)} NUTS 2021 regions with the same territory as in NUTS 2024 "
          f"({len(codes)} unchanged codes in Eurostat's list); overlap min {df['overlap'].min():.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
