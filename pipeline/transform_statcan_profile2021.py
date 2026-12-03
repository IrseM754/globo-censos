"""Statistics Canada Census Profile 2021, census divisions (98-401-X2021004, CSV) and Canada, provinces and
territories (98-401-X2021001, CSV) -> common format.

The census-division zip is downloaded by hand (the StatCan site rejects automated clients; QUESTIONS.md Q6); the
Canada/provinces/territories zip is fetched from a pinned Wayback Machine capture of the StatCan URL
(pipeline/download_statcan_census_timeline.py). Both are read directly, without unpacking. One row per geography x
characteristic; column C1_COUNT_TOTAL. The two files carry the same characteristics (checked).

Levels (same partition rules for all three; figures as published for each geography, never summed here):
  census_division  region_id = ALT_GEO_CODE (4-digit CDUID), CA2021_census_division
  province         region_id = ALT_GEO_CODE (2-digit PRUID; provinces and territories), CA2021_province
  country          region_id = ALT_GEO_CODE "01" (Canada; DGUID 2021A000011124), CA2021_country

Each map mode is one block of the profile, identified by the CHARACTERISTIC_ID of its "Total - ..." row
(checked against its published name, so a reissued file with other IDs fails loudly):
  1698 Ethnic or cultural origin (25% sample) -> culture/ethnic_origin
   393 Mother tongue (100% data, excl. institutional residents) -> language/mother_tongue
  1949 Religion (25% sample)                 -> religion/religion
  1683 Visible minority (25% sample)         -> culture/visible_minority
  1522 Citizenship (25% sample)              -> culture/citizenship (status; top level only)
  1544 Place of birth, immigrants (25%)      -> culture/immigrant_place_of_birth
  1527 items + 1544 leaves (see COMBINED)    -> culture/immigrant_status_place_of_birth

Partitions use the leaves of the block (items with no deeper-indented children). Ethnic or cultural
origin is a multiple-response variable: a person may report several origins, so the published counts
add up to more than the population, and the block lists only the origins most frequently reported at
the Canada level (footnote 121; there is no residual item). As with the US ACS ancestry table, `value`
keeps the published counts and share = responses / sum of the published responses in the division,
so the shares add up to 1; the panel note states this.

Mother tongue is exhaustive and hierarchical (single responses by language family down to individual
languages, plus the published multiple-response groups such as "English and French"); its leaves form
the partition. Because each published count is rounded independently, the leaves may differ slightly
from the published total (checked: within 1%, or 4 people per leaf incl. zeros; 2021 maximum 110
people, 3.6% in the 685-person Stikine division), so share = value / sum of the leaves,
as for the other sources with disclosure control (e.g. Estonia). Religion is handled the same way:
its leaves are the Christian denominations (the "Christian" parent is replaced by its children,
including "Christian, n.o.s.") plus the other published groups, "No religion and secular perspectives"
included. Visible minority is a single-response, exhaustive variable (Employment Equity Act
definition): its leaves are the 12 published groups ("Multiple visible minorities" and
"Visible minority, n.i.e." included) plus "Not a visible minority"; it is a map mode of its own,
separate from ethnic origin (QUESTIONS.md Q2).

Citizenship is a status variable (Canadian citizens / Not Canadian citizens); the profile splits
Canadian citizens only by age (under 18, 18 and over), so the partition is taken at the first level
of the block (max_depth=1) instead of the leaves. The profile has no citizenship by country.
Place of birth covers only the immigrant population (like the US ACS foreign-born table B05006): its
leaves are the published countries plus "Other places of birth in <continent>" and "Oceania and
other places of birth"; non-immigrants and non-permanent residents are not in the block. The
recent-immigrant block (1604, 2016-2021 arrivals) is not used. In two Northwest Territories regions (6101,
6103) the listed origins add up to less than the population (local Indigenous origins not in the
national list), so their shares overstate the listed groups (QUESTIONS.md Q19, not blocking).

Counts are randomly rounded by StatCan (multiples of 5). Cells published with a symbol (x, F, ..)
are never estimated: a division with any such cell in a block gets 'no data' for that mode (rule 3);
none occur in the 2021 file for the blocks used here. Items with a published 0 are not written.

region_id = ALT_GEO_CODE, as in data/boundaries/CA2021_<level>.regions.csv.
Labels are published in English (source in build_categories.ENGLISH_SOURCES).

Writes data/processed/canada_statcan_census2021.parquet.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "canada/census2021_profile"
RAW = schema.RAW_DIR / "canada" / "census2021_profile"
ZIP = RAW / "98-401-X2021004_eng_CSV.zip"
MEMBER = "98-401-X2021004_English_CSV_data.csv"
# Canada, provinces and territories (levels country and province)
ZIP_PR = RAW / "98-401-X2021001_eng_CSV.zip"
MEMBER_PR = "98-401-X2021001_English_CSV_data.csv"
# GEO_LEVEL published in the profiles -> level of the common format
GEO_LEVELS = {"Census division": "census_division", "Province": "province", "Territory": "province",
              "Country": "country"}
OUT = schema.PROCESSED_DIR / "canada_statcan_census2021.parquet"
VERSION = "CA2021"
LEVEL = "census_division"
YEAR = 2021
# CHARACTERISTIC_ID of the block's total row -> (expected name prefix, layer, variable, multiple response)
BLOCKS = {
    1698: ("Total - Ethnic or cultural origin for the population in private households",
           "culture", "ethnic_origin", True),
    393: ("Total - Mother tongue for the total population excluding institutional residents",
          "language", "mother_tongue", False),
    1949: ("Total - Religion for the population in private households",
           "religion", "religion", False),
    1683: ("Total - Visible minority for the population in private households",
           "culture", "visible_minority", False),
    1522: ("Total - Citizenship for the population in private households",
           "culture", "citizenship", False),
    1544: ("Total - Place of birth for the immigrant population in private households",
           "culture", "immigrant_place_of_birth", False),
}
# Place of birth on the same scale as Europe's country of birth (user request 2026-11-26, PROGRESS S1):
# the published "Non-immigrants" and "Non-permanent residents" items of the immigrant status block
# (1527) plus the place-of-birth leaves of the immigrants (1544). Same profile, same 25% sample and
# universe (population in private households): 1544's total equals 1527's "Immigrants" item, so the
# three parts add up to 1527's total. Nothing is derived; share = value / sum of the parts.
COMBINED = {
    "immigrant_status_place_of_birth": {
        "layer": "culture", "total": 1527,
        "items": [(1528, "Non-immigrants"), (1537, "Non-permanent residents")],
        "leaves_of": 1544,
    },
}
# Blocks whose partition is a fixed hierarchy level instead of the leaves (see docstring).
MAX_DEPTH = {1522: 1}
USECOLS = ["ALT_GEO_CODE", "GEO_LEVEL", "CHARACTERISTIC_ID", "CHARACTERISTIC_NAME",
           "C1_COUNT_TOTAL", "SYMBOL"]


def indent(name: str) -> int:
    return len(name) - len(name.lstrip(" "))


def _read_one(path: Path, member: str, levels: set[str]) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z, z.open(member) as f:
        df = pd.read_csv(f, encoding="latin-1", dtype=str, keep_default_na=False, usecols=USECOLS)
    if set(df["GEO_LEVEL"]) != levels:
        raise ValueError(f"{path.name}: unexpected GEO_LEVEL values: {set(df['GEO_LEVEL'])}")
    return df


def read_profile(path: Path = ZIP, path_pr: Path | None = ZIP_PR) -> pd.DataFrame:
    """Rows of the census-division profile plus, when path_pr is given, of the Canada/provinces/territories one.

    Adds `cid` (characteristic id) and `level` (common-format level)."""
    df = _read_one(path, MEMBER, {"Census division"})
    if path_pr is not None:
        pr = _read_one(path_pr, MEMBER_PR, {"Country", "Province", "Territory"})
        a = df.drop_duplicates("CHARACTERISTIC_ID")[["CHARACTERISTIC_ID", "CHARACTERISTIC_NAME"]]
        b = pr.drop_duplicates("CHARACTERISTIC_ID")[["CHARACTERISTIC_ID", "CHARACTERISTIC_NAME"]]
        if a.reset_index(drop=True).to_dict("records") != b.reset_index(drop=True).to_dict("records"):
            raise ValueError("the Canada/provinces profile has other characteristics than the census-division one")
        df = pd.concat([df, pr], ignore_index=True)
    df["cid"] = df["CHARACTERISTIC_ID"].astype(int)
    df["level"] = df["GEO_LEVEL"].map(GEO_LEVELS)
    return df


def catalog(level: str) -> list[str]:
    """Region ids of the CA2021 geometry at a level."""
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}_{level}.regions.csv", dtype=str)
    return list(reg.loc[reg["level"] == level, "region_id"])


def block_items(chars: pd.DataFrame, total_id: int,
                max_depth: int | None = None) -> list[tuple[int, str, bool]]:
    """[(id, label, is_leaf)] of the items under the total row `total_id` (in profile order).

    chars: one row per characteristic (cid, CHARACTERISTIC_NAME), sorted by cid. The block ends at the
    first row not indented deeper than the total row. With max_depth, items deeper than that many
    levels below the total are dropped first, so the items at max_depth become the leaves.
    """
    names = dict(zip(chars["cid"], chars["CHARACTERISTIC_NAME"]))
    ids = sorted(names)
    base = indent(names[total_id])
    items = []
    for cid in ids[ids.index(total_id) + 1:]:
        if indent(names[cid]) <= base:
            break
        items.append((cid, names[cid]))
    if max_depth is not None:
        levels = sorted({indent(n) for _, n in items})[:max_depth]
        items = [(cid, n) for cid, n in items if indent(n) in levels]
    out = []
    for k, (cid, name) in enumerate(items):
        nxt = items[k + 1][1] if k + 1 < len(items) else None
        out.append((cid, name.strip(), nxt is None or indent(nxt) <= indent(name)))
    return out


def transform(path: Path = ZIP, path_pr: Path | None = ZIP_PR) -> pd.DataFrame:
    df = read_profile(path, path_pr)
    chars = df.drop_duplicates("cid")[["cid", "CHARACTERISTIC_NAME"]].sort_values("cid")
    for level, g in df.groupby("level"):
        if set(g["ALT_GEO_CODE"]) != set(catalog(level)):
            raise ValueError(f"{level} regions in the profile differ from the CA2021 catalogue")
    level_of = dict(zip(df["ALT_GEO_CODE"], df["level"]))
    names = dict(zip(chars["cid"], chars["CHARACTERISTIC_NAME"]))
    jobs = []
    for total_id, (prefix, layer, variable, multiple) in BLOCKS.items():
        name = names[total_id]
        if not name.startswith(prefix):
            raise ValueError(f"characteristic {total_id} is '{name}', expected '{prefix}...'")
        leaves = [(cid, lab) for cid, lab, leaf in block_items(chars, total_id, MAX_DEPTH.get(total_id))
                  if leaf]
        jobs.append((total_id, layer, variable, multiple, leaves))
    for variable, c in COMBINED.items():
        for cid, lab in c["items"]:
            if names[cid].strip() != lab:
                raise ValueError(f"characteristic {cid} is '{names[cid].strip()}', expected '{lab}'")
        leaves = c["items"] + [(cid, lab) for cid, lab, leaf in block_items(chars, c["leaves_of"]) if leaf]
        jobs.append((c["total"], c["layer"], variable, False, leaves))
    rows = []
    for total_id, layer, variable, multiple, leaves in jobs:
        if len({lab for _, lab in leaves}) != len(leaves):
            raise ValueError(f"{variable}: duplicate leaf labels")
        ids = [total_id] + [cid for cid, _ in leaves]
        sub = df[df["cid"].isin(ids)]
        for rid, g in sub.groupby("ALT_GEO_CODE"):
            g = g.set_index("cid")
            if (g["SYMBOL"].str.strip() != "").any() or (g["C1_COUNT_TOTAL"] == "").any():
                rows.append(dict(region_id=rid, level=level_of[rid], boundary_version=VERSION, year=YEAR,
                                 layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                 value=None, share=None, source_id=SOURCE_ID))
                continue
            vals = {lab: int(float(g.at[cid, "C1_COUNT_TOTAL"])) for cid, lab in leaves}
            total = int(float(g.at[total_id, "C1_COUNT_TOTAL"]))
            denom = sum(vals.values())
            nonzero = sum(1 for v in vals.values() if v)
            # Random rounding moves each cell by at most 4, and a published 0 may hide 1-4 people,
            # so zero leaves count too (2021 visible minority, Stikine 5957: leaves 640 vs 655).
            if not multiple and abs(denom - total) > max(0.01 * total, 4 * (nonzero + 1),
                                                         4 * (len(vals) + 1)):
                raise ValueError(f"{variable} {rid}: leaves {denom} vs total {total}")
            # Multiple responses usually exceed the population (median 1.58x in 2021). Below it, the
            # national selection misses many local origins: 2021 has two such divisions, Northwest
            # Territories regions 6101 and 6103 (0.73x, 0.74x; QUESTIONS.md Q19). Fail on anything worse.
            if multiple and denom < total * 0.7:
                raise ValueError(f"{variable} {rid}: responses {denom} << population {total}")
            if denom == 0:
                raise ValueError(f"{variable} {rid}: empty partition")
            rows += [dict(region_id=rid, level=level_of[rid], boundary_version=VERSION, year=YEAR,
                          layer=layer, variable=variable, category=lab, value=v,
                          share=v / denom, source_id=SOURCE_ID)
                     for lab, v in vals.items() if v]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(),
          "regions:", d.groupby("variable")["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
