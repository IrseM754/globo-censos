"""2010 and 2000 U.S. decennial census Summary File 1 (download_census_us_decennial_timeline.py) -> common format, for
the timeline of the race and Hispanic origin mode (QUESTIONS.md Q84).

Reads   data/raw/eeuu/census_decennial_timeline/{2010,2000}/
Writes  data/processed/eeuu_census_decennial_timeline.csv and the .labels_en.json sidecar

Same concept, layer, variable and levels as the ACS mode (transform_acs.py, table B03002: culture /
race_hispanic_origin, county and state on the CB2024 boundaries): 2010 table P5 «Hispanic or Latino Origin by Race»
and 2000 table P8 «Hispanic or Latino by Race», universe the total population, census day 1 April. Leaves, as in
B03002: Not Hispanic or Latino by race (7 cells, «Two or more races» not broken down) + Hispanic or Latino (total,
not broken down). Category names are the labels published in each year's table metadata (Census Data API groups,
saved with the download), parent branch prefixed as in transform_acs.py; 2010 writes «Some Other Race alone» and
«Two or More Races» with capitals, 2000 (like ACS) «Some other race alone», «Two or more races»: kept as published.
Checked for every state and county: total = POP100 of the geographic header; the 8 leaves add up exactly to the
total, and each branch to its published subtotal; the counties of each state add up to the state, and the states
(50 + DC, without Puerto Rico) to the United States record of the National file.

Files: the National file of each census, which holds every state (50, DC, Puerto Rico) and every county or county
equivalent (Puerto Rico's municipios included). Geographic header: fixed width (2010 SF1 / 2000 SF1 technical documentation; the positions are checked
by POP100 = table total). Data segment: comma separated, 5 link fields (FILEID, STUSAB, CHARITER, CIFSN, LOGRECNO),
then the cells of the segment's tables in order: 2010 segment 03 = p3, p4, p5, ... (cells from the release's packing
list); 2000 segment 02 = P6, P7, P8, ... (README: File 02 = P6 to P18; cells from the table metadata).
Only summary levels 010 (nation), 040 (state) and 050 (county), geographic component 00 (whole unit). The nation
rows are the published United States record (50 states and DC, without Puerto Rico), region_id `US` (CB2024 nation
geometry); the check that the states add up to it is only a check, the figures written are the published ones.

Counties on today's boundaries (CB2024): a county is written only when its territory is the same as on the census'
boundaries (1 January of the census year). From the Census Bureau's «Substantial Changes to Counties» (saved with the
download; each code below is checked against those pages):
  - name and code changes, same territory: Wade Hampton (02270) -> Kusilvak (02158), Shannon (46113) -> Oglala Lakota
    (46102), both 2015: figures written under the new code (as transform_acs_timeline.py);
  - 2010s territory changes (2013): Petersburg (02195), Hoonah-Angoon (02105), Prince of Wales-Hyder (02198),
    Alaska; Bedford County (51019), Virginia (absorbed Bedford city, 51515): 'no data' for 2010 and 2000 (as
    transform_acs_timeline.py);
  - 2000s territory changes, only for 2000: Broomfield (08014, created 2001) and the four counties it was taken from,
    Adams (08001), Boulder (08013), Jefferson (08059), Weld (08123), Colorado; Alleghany (51005, absorbed Clifton
    Forge city, 51560, in 2001), York (51199) and Newport News (51700, territory exchange 2007), Virginia; Skagway
    (02230), Hoonah-Angoon (02105), Wrangell (02275), Petersburg (02195), Prince of Wales-Hyder (02198), created
    2007-2008 from Skagway-Hoonah-Angoon, Wrangell-Petersburg and Prince of Wales-Outer Ketchikan, and Ketchikan
    Gateway (02130, annexed part of the latter in 2008): 'no data';
  - codes absent from today's geometry (Valdez-Cordova 02261, split 2019; Connecticut's eight counties, replaced by
    planning regions in 2022; 2000: Skagway-Hoonah-Angoon 02232, Wrangell-Petersburg 02280, Prince of Wales-Outer
    Ketchikan 02201, Clifton Forge 51560, Bedford city 51515) are dropped: Chugach, Copper River and the Connecticut
    planning regions get 'no data'.
  Nothing is split or estimated. States: unchanged. Regions without a census figure (the Island Areas, not in SF1,
and the counties above) get 'no data'.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eeuu/census_decennial_timeline"
RAW = schema.RAW_DIR / "eeuu" / "census_decennial_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_census_decennial_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "eeuu_census_decennial_timeline.labels_en.json"
BOUNDARY_VERSION = "CB2024"
LEVELS = {"010": "nation", "040": "state", "050": "county"}
NATION_ID = "US"   # region_id of the CB2024 nation geometry (50 states + DC, as the United States record)
LAYER, VARIABLE = "culture", "race_hispanic_origin"
YEARS = [2010, 2000]
FILES = ["us"]   # National file (50 states, DC, Puerto Rico and their counties)
PUERTO_RICO = "72"   # not in the United States record (sumlev 010)
# year -> table group, cells: total, Not Hispanic subtotal, its 7 leaves, Hispanic total, its 7 cells (by race)
TABLE = {2010: "P5", 2000: "P008"}
# geographic header (0-based slices): SUMLEV, GEOCOMP, LOGRECNO, STATE, COUNTY, POP100
GEO = {2010: dict(sumlev=(8, 11), geocomp=(11, 13), logrecno=(18, 25), state=(27, 29), county=(29, 32),
                  pop100=(318, 327)),
       2000: dict(sumlev=(8, 11), geocomp=(11, 13), logrecno=(18, 25), state=(29, 31), county=(31, 34),
                  pop100=(292, 301))}
LINK_FIELDS = 5
TABLES_BEFORE_2000 = ["P006", "P007"]   # tables before P8 in segment 02 (README: File 02 = P6 to P18)
RENAMED = {"02270": "02158", "46113": "46102"}
CHANGED_2010S = {"02195", "02105", "02198", "51019"}
CHANGED_2000S = {"08014", "08001", "08013", "08059", "08123", "51005", "51199", "51700",
                 "02230", "02105", "02275", "02195", "02198", "02130"}
CHANGED = {2010: CHANGED_2010S, 2000: CHANGED_2010S | CHANGED_2000S}
CHANGE_PAGES = ["county-changes.2000.html", "county-changes.2010.html"]


def have_raw() -> bool:
    return all(p.is_file() for p in [*(RAW / "2010" / f"{st}geo2010.sf1" for st in FILES),
                                     *(RAW / "2010" / f"{st}000032010.sf1" for st in FILES),
                                     *(RAW / "2010" / f"{st}2010.sf1.prd.packinglist.txt" for st in FILES),
                                     *(RAW / "2000" / f"{st}geo_uf1.zip" for st in FILES),
                                     *(RAW / "2000" / f"{st}00002_uf1.zip" for st in FILES),
                                     *(RAW / "2010" / "api_groups_P5.json",),
                                     *(RAW / "2000" / f"api_groups_{g}.json" for g in ["P008"] + TABLES_BEFORE_2000),
                                     *(RAW / p for p in CHANGE_PAGES)])


def check_changes() -> None:
    """Every code named above appears in the saved Census Bureau lists of county changes."""
    text = " ".join((RAW / p).read_text(encoding="utf-8", errors="replace") for p in CHANGE_PAGES)
    for code in set(RENAMED) | set(RENAMED.values()) | CHANGED_2010S | CHANGED_2000S:
        if f"({code[:2]}-{code[2:]})" not in text:
            raise ValueError(f"county {code} not in the saved lists of county changes")


def metadata(year: int, group: str) -> dict[str, str]:
    """variable -> published label, in cell order (errata variables left out)."""
    v = json.loads((RAW / str(year) / f"api_groups_{group}.json").read_text(encoding="utf-8"))["variables"]
    return {k: v[k]["label"] for k in sorted(v) if re.fullmatch(r"P\d{6}", k)}


def categories(year: int) -> tuple[list[str], dict[int, str]]:
    """(published labels, {cell index (0-based): category name}) of the 8 leaves (cells 3-9 and 10, 1-based)."""
    labels = list(metadata(year, TABLE[year]).values())
    if len(labels) != 17 or labels[0] != "Total" or labels[1] != "Total!!Not Hispanic or Latino" \
            or labels[9] != "Total!!Hispanic or Latino":
        raise ValueError(f"{year} {TABLE[year]}: unexpected table layout")
    names = {i: ": ".join(labels[i].split("!!")[1:]) for i in list(range(2, 9)) + [9]}
    return labels, names


def offset(year: int, st: str) -> int:
    """0-based column of the table's first cell in the data segment."""
    if year == 2010:
        text = (RAW / "2010" / f"{st}2010.sf1.prd.packinglist.txt").read_text(encoding="latin-1")
        col = LINK_FIELDS
        for table, seg, cells in re.findall(r"^(p\d+[a-z]?)\|(\d+):(\d+)\|", text, flags=re.M):
            if int(seg) != 3:
                continue
            if table == "p5":
                if int(cells) != 17:
                    raise ValueError("2010 p5: unexpected number of cells")
                return col
            col += int(cells)
        raise ValueError("2010: p5 not in segment 03")
    return LINK_FIELDS + sum(len(metadata(2000, g)) for g in TABLES_BEFORE_2000)


def read_lines(year: int, st: str, kind: str) -> list[str]:
    if year == 2010:
        path = RAW / "2010" / (f"{st}geo2010.sf1" if kind == "geo" else f"{st}000032010.sf1")
        return path.read_text(encoding="latin-1").splitlines()
    with zipfile.ZipFile(RAW / "2000" / (f"{st}geo_uf1.zip" if kind == "geo" else f"{st}00002_uf1.zip")) as z:
        (name,) = z.namelist()
        return z.read(name).decode("latin-1").splitlines()


def read_file(year: int, st: str) -> pd.DataFrame:
    """One SF1 file: states and counties (whole units) with the 17 cells of the table."""
    g = GEO[year]
    cut = lambda line, f: line[g[f][0]:g[f][1]]  # noqa: E731
    geo, us_total = {}, None
    for line in read_lines(year, st, "geo"):
        sumlev, comp = cut(line, "sumlev"), cut(line, "geocomp")
        if comp != "00":
            continue
        if sumlev == "010":
            us_total = int(cut(line, "pop100"))
        if sumlev in LEVELS:
            code = NATION_ID if sumlev == "010" else cut(line, "state") + (cut(line, "county") if sumlev == "050" else "")
            geo[int(cut(line, "logrecno"))] = (LEVELS[sumlev], code, int(cut(line, "pop100")))
    start = offset(year, st)
    rows = []
    for rec in csv.reader(io.StringIO("\n".join(read_lines(year, st, "data")))):
        n = int(rec[4])
        if n in geo:
            rows.append((*geo.pop(n), *map(int, rec[start:start + 17])))
    if geo:
        raise ValueError(f"{year} {st}: {len(geo)} geographies without data records")
    df = pd.DataFrame(rows, columns=["level", "code", "pop100"] + [f"c{i}" for i in range(17)])
    if df.duplicated(["level", "code"]).any():
        raise ValueError(f"{year} {st}: duplicate geographies")
    df.attrs["us_total"] = us_total
    return df


def check(df: pd.DataFrame, year: int) -> None:
    c = lambda i: df[f"c{i}"]  # noqa: E731
    if not (c(0) == df["pop100"]).all():
        raise ValueError(f"{year}: table total != POP100")
    if not (c(1) == sum(c(i) for i in range(2, 9))).all() or not (c(9) == sum(c(i) for i in range(10, 17))).all():
        raise ValueError(f"{year}: branches do not add up to their subtotals")
    if not (c(0) == c(1) + c(9)).all():
        raise ValueError(f"{year}: leaves do not add up to the total")
    st = df[df["level"] == "state"].set_index("code")["c0"]
    by_state = df[df["level"] == "county"].assign(s=lambda d: d["code"].str[:2]).groupby("s")["c0"].sum()
    if not by_state.equals(st.loc[by_state.index]) or set(by_state.index) != set(st.index):
        raise ValueError(f"{year}: counties do not add up to their state")


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    check_changes()
    catalogs = {lvl: pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{lvl}.regions.csv", dtype=str)
                for lvl in LEVELS.values()}
    labels_en: dict[str, str] = {}
    frames = []
    for year in YEARS:
        _, names = categories(year)
        labels_en.update({n: n for n in names.values()})   # published in English
        parts = []
        for st in FILES:
            d = read_file(year, st)
            check(d, year)
            s = d[d["level"] == "state"]
            if len(s) != 52 or PUERTO_RICO not in set(s["code"]):
                raise ValueError(f"{year}: {len(s)} states in the National file")
            if (d["level"] == "nation").sum() != 1 or d.loc[d["level"] == "nation", "c0"].iloc[0] != d.attrs["us_total"]:
                raise ValueError(f"{year}: United States record missing or != its POP100")
            states = s.loc[s["code"] != PUERTO_RICO, "c0"].sum()
            if states != d.attrs["us_total"]:
                raise ValueError(f"{year}: states add up to {states}, United States = {d.attrs['us_total']}")
            print(year, "United States", d.attrs["us_total"], "Puerto Rico",
                  int(s.loc[s["code"] == PUERTO_RICO, "c0"].iloc[0]), "counties", int((d["level"] == "county").sum()))
            parts.append(d)
        d = pd.concat(parts, ignore_index=True)
        county = d["level"] == "county"
        d.loc[county, "code"] = d.loc[county, "code"].replace(RENAMED)
        d = d[~(county & d["code"].isin(CHANGED[year]))]
        for level, catalog in catalogs.items():
            valid = set(catalog["region_id"])
            sub = d[(d["level"] == level) & (d["code"] != "")]
            dropped = sorted(set(sub["code"]) - valid)
            sub = sub[sub["code"].isin(valid) & (sub["c0"] > 0)]
            print(f"  {year} {level}: {len(sub)} written; not in {BOUNDARY_VERSION}, dropped: {dropped}")
            long = sub.melt(id_vars=["code", "c0"], value_vars=[f"c{i}" for i in names],
                            var_name="cell", value_name="value")
            long["category"] = long["cell"].str[1:].astype(int).map(names)
            long["share"] = long["value"] / long["c0"]
            long = long.rename(columns={"code": "region_id"})[["region_id", "category", "value", "share"]]
            gaps = pd.DataFrame({"region_id": sorted(valid - set(sub["code"])), "category": schema.NO_DATA_CATEGORY,
                                 "value": float("nan"), "share": float("nan")})
            part = pd.concat([long, gaps], ignore_index=True)
            part["level"], part["boundary_version"], part["year"] = level, BOUNDARY_VERSION, year
            part["layer"], part["variable"], part["source_id"] = LAYER, VARIABLE, SOURCE_ID
            frames.append(part)
    df = schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])
    return df.sort_values(["year", "level", "region_id", "category"], ignore_index=True), {VARIABLE: labels_en}


def main() -> int:
    if not have_raw():
        print("raw files missing: run pipeline/download_census_us_decennial_timeline.py")
        return 1
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["year", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
