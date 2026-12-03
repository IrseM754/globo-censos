"""2020 U.S. Religion Census (ASARB) -> common format.

Reads the group-level adherents by county and by state (2020_USRC_Group_Detail.xlsx) and checks
that, for every region, the published group figures add up exactly to the total adherents of
2020_USRC_Summaries.xlsx. `category` = group name exactly as published. Groups with an empty adherent
cell (congregations reported, adherents not) and zero rows are left out of the partition: they are
not part of the published total. share = adherents / published total adherents of the region
(adherents of congregations, NOT total population; no "unaffiliated" category is computed).

Levels: county, state and nation (the published "Group by Nation" and "US Summary" sheets, region_id `US`).

Regions of the CB2024 catalog that are not in the study (Connecticut planning regions, Puerto Rico,
island areas) or whose total is 0 get 'no data'. Connecticut's 2020 counties (09001-09015) are not in
CB2024 and are dropped, never re-aggregated.

Writes data/processed/eeuu_asarb_usrc2020.parquet.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eeuu/asarb_usrc2020"
RAW = schema.RAW_DIR / "eeuu" / "asarb_usrc2020"
OUT = schema.PROCESSED_DIR / "eeuu_asarb_usrc2020.parquet"
VERSION = "CB2024"
YEAR = 2020
LAYER, VARIABLE = "religion", "religious_adherents"
# level -> (group sheet, id column, summary sheet, summary id column, id pattern)
# The nation sheets ("2020 Group by Nation", "2020 US Summary": the 50 states and DC, 2020 population 331,449,281)
# have no id column: their single record gets region_id NATION_ID, the GEOID of the CB2024 nation geometry. These are
# ASARB's published national figures, never a sum of states.
NATION_ID = "US"
LEVELS = {
    "county": ("2020 Group by County", "FIPS", "2020 County Summary", "FIPS", r"\d{5}"),
    "state": ("2020 Group by State", "StateCode", "2020 State Summary", "State Code", r"\d{2}"),
    "nation": ("2020 Group by Nation", "Nation", "2020 US Summary", "Nation", NATION_ID),
}


def level_rows(level: str, groups: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    _, gid, _, sid, pat = LEVELS[level]
    g = groups[groups[gid].astype(str).str.fullmatch(pat, na=False)].copy()
    s = summary[summary[sid].astype(str).str.fullmatch(pat, na=False)].copy()
    g = g[g["Adherents"].notna() & (g["Adherents"] > 0)]
    if g.duplicated([gid, "Group Name"]).any():
        raise ValueError(f"{level}: duplicated (region, group) rows")
    total = s.set_index(sid)["Adherents"]
    sums = g.groupby(gid)["Adherents"].sum().reindex(total.index).fillna(0)
    bad = (sums - total.fillna(0)).abs() > 0
    if bad.any():
        raise ValueError(f"{level}: group sums differ from published totals in {list(total.index[bad])[:5]}")
    catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}_{level}.regions.csv", dtype=str)
    valid = set(catalog["region_id"])
    ok = set(total.index[total > 0]) & valid
    dropped = sorted(set(total.index) - valid)
    if dropped:
        print(f"  {level}: {len(dropped)} regions outside {VERSION} dropped: {dropped}")
    g = g[g[gid].isin(ok)]
    data = pd.DataFrame({
        "region_id": g[gid].astype(str), "category": g["Group Name"].astype(str).str.strip(),
        "value": g["Adherents"].astype(float),
    })
    data["share"] = data["value"] / data["region_id"].map(total)
    gaps = pd.DataFrame({"region_id": sorted(valid - ok), "category": schema.NO_DATA_CATEGORY,
                         "value": float("nan"), "share": float("nan")})
    out = pd.concat([data, gaps], ignore_index=True)
    out["level"], out["boundary_version"], out["year"] = level, VERSION, YEAR
    out["layer"], out["variable"], out["source_id"] = LAYER, VARIABLE, SOURCE_ID
    return out


def transform() -> pd.DataFrame:
    groups = pd.read_excel(RAW / "2020_USRC_Group_Detail.xlsx", sheet_name=None,
                           dtype={"FIPS": str, "StateCode": str})
    summ = pd.read_excel(RAW / "2020_USRC_Summaries.xlsx", sheet_name=None,
                         dtype={"FIPS": str, "State Code": str})
    nation_g, nation_s = groups[LEVELS["nation"][0]], summ[LEVELS["nation"][2]]
    groups[LEVELS["nation"][0]] = nation_g.assign(Nation=nation_g["Group Name"].notna().map({True: NATION_ID}))
    nation_s = nation_s.assign(Nation=nation_s["Adherents"].notna().map({True: NATION_ID}))
    if (nation_s["Nation"] == NATION_ID).sum() != 1:
        raise ValueError("2020 US Summary: expected exactly one national record")
    summ[LEVELS["nation"][2]] = nation_s
    parts = [level_rows(lv, groups[gs], summ[ss]) for lv, (gs, _, ss, _, _) in LEVELS.items()]
    return schema.coerce(pd.concat(parts, ignore_index=True))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d["category"].nunique(), "groups;",
          df.groupby("level")["region_id"].nunique().to_dict(), "regions;",
          (df["category"] == schema.NO_DATA_CATEGORY).groupby(df["level"]).sum().to_dict(), "no data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
