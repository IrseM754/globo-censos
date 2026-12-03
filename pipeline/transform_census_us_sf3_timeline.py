"""2000 U.S. decennial census Summary File 3 (download_census_us_decennial_timeline.py) -> common format: the 2000
figures of the United States modes that the ACS feeds today (timeline start, QUESTIONS.md Q125; Q84).

Reads   data/raw/eeuu/census_decennial_timeline/2000_sf3/
Writes  data/processed/eeuu_census_decennial_timeline_sf3.parquet and the .labels_en.json sidecar

Census 2000 sample data (long form, about 1 in 6 households, weighted by the Census Bureau), census day 1 April
2000. Same layers, variables and levels as transform_acs.py / transform_acs_timeline.py (nation, state and county on
the CB2024 boundaries), each from the Summary File 3 table of the same concept:

  ancestry                 PCT18 «Ancestry (total categories tallied) for people with one or more ancestry categories
                           reported»: first and second ancestry both tallied, as in the ACS table B04006 «People
                           reporting ancestry» (responses, not people). Leaves of the table; share = responses /
                           sum of the published leaves (checked = the published «Total specified ancestries
                           tallied»). (PCT16 is the first ancestry only and PCT17 the second only: not used.)
  nativity_place_of_birth  the published «Native» row of P21 «Place of birth by citizenship status» + the leaves of
                           PCT19 «Place of birth for the foreign-born population» (checked: P21 «Foreign born» =
                           PCT19 total = sum of its leaves), as B05012 + B05006 in transform_acs.py. Universe: total
                           population. PCT19 alone (foreign-born only) is not written, as in the ACS timeline.
  citizenship              P21, the published rows that make the partition of the ACS table B05001 as far as P21
                           publishes it: «Native: Born in state of residence», «Native: Born in other state in the
                           United States» (published subtotal; its breakdown by region of birth is not a citizenship
                           status and is left out), «Native: Born outside the United States: Puerto Rico», «...: U.S.
                           Island Areas», «...: Born abroad of American parent(s)», «Foreign born: Naturalized
                           citizen», «Foreign born: Not a citizen». Names as published; nothing is added up.
  language_at_home         PCT10 «Age by language spoken at home for the population 5 years and over»: «Speak only
                           English» and 39 languages or language groups (the same list as the 2011 ACS table B16001
                           of the timeline; more detailed than today's C16001; kept as published). Summary File 3
                           publishes this list only split in two age groups (5 to 17 years, 18 years and over), which
                           together are the table's universe: the figure of a language is the sum of its two
                           published age cells (the only arithmetic of this script; checked: the 40 figures add up to
                           the published total). P19 has only four language groups, also by age.

Category names: the labels of the table metadata published by the Census Bureau (Census Data API groups, saved with
the download), parent branches prefixed as in transform_acs.py, without the «Total» root.

Files, geographic header, summary levels, the United States record (50 states and DC, region_id `US`, the published
record, never a sum) and the handling of counties whose territory changed since 2000: exactly as the Summary File 1
rows of 2000 in transform_census_us_decennial_timeline.py (its lists and its check against the Census Bureau's
«Substantial Changes to Counties» are reused). The SF3 geographic header has the layout of the 2000 SF1 one (checked:
the total of P21 equals POP100 for every nation, state and county record). Data segments: comma separated, 5 link
fields, then the cells of the segment's tables in order (README Figure 2-2: file 02 = P15 to P24, 20 = PCT9 to
PCT15, 22 = PCT18 to PCT19; cells per table from the table metadata; checked against the number of fields).
Nothing is split or estimated; regions without a figure get 'no data'.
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
import transform_census_us_decennial_timeline as sf1  # noqa: E402

SOURCE_ID = sf1.SOURCE_ID
RAW = sf1.RAW / "2000_sf3"
OUT = schema.PROCESSED_DIR / "eeuu_census_decennial_timeline_sf3.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "eeuu_census_decennial_timeline_sf3.labels_en.json"
YEAR = 2000
BOUNDARY_VERSION = sf1.BOUNDARY_VERSION
LEVELS = sf1.LEVELS
# segment -> (tables in file order up to the last one used, data items of the whole segment per the README)
SEGMENTS = {"00002": (["P015", "P016", "P017", "P018", "P019", "P020", "P021"], 218),
            "00020": (["PCT009", "PCT010"], 204),
            "00022": (["PCT018", "PCT019"], 235)}
CITIZENSHIP_ROWS = [3, 4, 10, 11, 12, 14, 15]   # P21 rows (1-based), see the docstring
NATIVE_ROW, FOREIGN_ROW = 2, 13                 # P21
AGE_BRANCHES = ["5 to 17 years", "18 years and over"]   # PCT10
VARIABLES = {"ancestry": "culture", "nativity_place_of_birth": "culture", "citizenship": "culture",
             "language_at_home": "language"}


def have_raw() -> bool:
    names = ["usgeo_uf3.zip", "0README_SF3.txt", *(f"us{s}_uf3.zip" for s in SEGMENTS),
             *(f"api_groups_{g}.json" for groups, _ in SEGMENTS.values() for g in groups)]
    return all((RAW / n).is_file() for n in names) and all((sf1.RAW / p).is_file() for p in sf1.CHANGE_PAGES)


def metadata(group: str) -> list[list[str]]:
    """Published labels of the table's cells, in cell order, split in branches (errata variables left out)."""
    v = json.loads((RAW / f"api_groups_{group}.json").read_text(encoding="utf-8"))["variables"]
    keys = sorted(k for k in v if re.fullmatch(r"P(CT)?\d{6}", k))
    if [int(k[-3:]) for k in keys] != list(range(1, len(keys) + 1)):
        raise ValueError(f"{group}: cells not consecutive")
    return [v[k]["label"].split("!!") for k in keys]


def leaves(labels: list[list[str]]) -> list[int]:
    """0-based cells that are not the parent of another cell (the root left out)."""
    parents = {tuple(lab[:-1]) for lab in labels}
    return [i for i, lab in enumerate(labels) if i and tuple(lab) not in parents]


def name(label: list[str]) -> str:
    return ": ".join(label[1:])


def check_readme() -> None:
    """The segmentation used above is the one of the release's README (file, data items, first and last matrix)."""
    text = re.sub(r"\s+", " ", (RAW / "0README_SF3.txt").read_text(encoding="latin-1"))
    for seg, (tables, items) in SEGMENTS.items():
        first = re.sub(r"0+(?=\d)", "", tables[0])
        if not re.search(rf"st{seg}\.uf3 {items} {first} ", text):
            raise ValueError(f"segment {seg}: not {items} items starting at {first} in the README")


def read_geo() -> dict[int, tuple[str, str, int]]:
    """LOGRECNO -> (level, region code, POP100) of the nation, states and counties (whole units)."""
    g = sf1.GEO[2000]
    cut = lambda line, f: line[g[f][0]:g[f][1]]  # noqa: E731
    with zipfile.ZipFile(RAW / "usgeo_uf3.zip") as z:
        (member,) = z.namelist()
        lines = z.read(member).decode("latin-1").splitlines()
    geo = {}
    for line in lines:
        sumlev = cut(line, "sumlev")
        if cut(line, "geocomp") != "00" or sumlev not in LEVELS:
            continue
        code = sf1.NATION_ID if sumlev == "010" else cut(line, "state") + (cut(line, "county") if sumlev == "050" else "")
        geo[int(cut(line, "logrecno"))] = (LEVELS[sumlev], code, int(cut(line, "pop100")))
    return geo


def read_segment(seg: str, geo: dict[int, tuple[str, str, int]]) -> dict[str, pd.DataFrame]:
    """table group -> frame indexed by LOGRECNO with the table's cells (c0, c1, ...) for the records of `geo`."""
    tables, items = SEGMENTS[seg]
    cells = {g: len(metadata(g)) for g in tables}
    rows = {}
    with zipfile.ZipFile(RAW / f"us{seg}_uf3.zip") as z:
        (member,) = z.namelist()
        with z.open(member) as fh:
            for rec in csv.reader(io.TextIOWrapper(fh, encoding="latin-1", newline="")):
                if len(rec) != sf1.LINK_FIELDS + items:
                    raise ValueError(f"segment {seg}: {len(rec)} fields")
                n = int(rec[4])
                if n in geo:
                    rows[n] = rec
    if set(rows) != set(geo):
        raise ValueError(f"segment {seg}: {len(set(geo) - set(rows))} geographies without data records")
    out, col = {}, sf1.LINK_FIELDS
    for g in tables:
        out[g] = pd.DataFrame({n: list(map(int, rec[col:col + cells[g]])) for n, rec in rows.items()},
                              index=[f"c{i}" for i in range(cells[g])]).T
        col += cells[g]
    return out


def tables_long(geo: dict[int, tuple[str, str, int]]) -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    """Long frame (logrecno, variable, category, value) of the four variables, with every check of the docstring."""
    p21 = read_segment("00002", geo)["P021"]
    pct10 = read_segment("00020", geo)["PCT010"]
    seg22 = read_segment("00022", geo)
    pct18, pct19 = seg22["PCT018"], seg22["PCT019"]
    pop = pd.Series({n: g[2] for n, g in geo.items()})
    parts: list[pd.DataFrame] = []
    labels_en: dict[str, dict[str, str]] = {}

    def add(variable: str, frame: pd.DataFrame) -> None:
        if frame.columns.duplicated().any():
            raise ValueError(f"{variable}: duplicate category names")
        labels_en[variable] = {c: c for c in frame.columns}   # published in English
        long = frame.rename_axis("logrecno").reset_index().melt(id_vars="logrecno", var_name="category")
        parts.append(long.assign(variable=variable))

    # P21: place of birth by citizenship status
    lab = metadata("P021")
    if len(lab) != 15 or name(lab[NATIVE_ROW - 1]) != "Native" or name(lab[FOREIGN_ROW - 1]) != "Foreign born":
        raise ValueError("P021: unexpected table layout")
    c = lambda i: p21[f"c{i - 1}"]  # noqa: E731  (1-based row)
    if not (c(1) == pop.loc[p21.index]).all():
        raise ValueError("P021: total != POP100")
    if not (c(1) == c(NATIVE_ROW) + c(FOREIGN_ROW)).all() or not (c(1) == sum(c(i) for i in CITIZENSHIP_ROWS)).all():
        raise ValueError("P021: rows do not add up to the total")
    add("citizenship", pd.DataFrame({name(lab[i - 1]): c(i) for i in CITIZENSHIP_ROWS}))

    # PCT19: place of birth of the foreign-born, with the Native row of P21
    lab = metadata("PCT019")
    lv = leaves(lab)
    if not (pct19["c0"] == c(FOREIGN_ROW).loc[pct19.index]).all() \
            or not (pct19["c0"] == pct19[[f"c{i}" for i in lv]].sum(axis=1)).all():
        raise ValueError("PCT019: total != P021 Foreign born or != sum of leaves")
    add("nativity_place_of_birth", pd.DataFrame({"Native": c(NATIVE_ROW).loc[pct19.index],
                                                 **{name(lab[i]): pct19[f"c{i}"] for i in lv}}))

    # PCT18: ancestry, total categories tallied
    lab = metadata("PCT018")
    lv = leaves(lab)
    if lab[0] != ["Total specified ancestries tallied"] \
            or not (pct18["c0"] == pct18[[f"c{i}" for i in lv]].sum(axis=1)).all():
        raise ValueError("PCT018: unexpected root or total != sum of leaves")
    add("ancestry", pd.DataFrame({name(lab[i]): pct18[f"c{i}"] for i in lv}))

    # PCT10: language spoken at home, two published age groups added per language
    lab = metadata("PCT010")
    by_language: dict[str, list[int]] = {}
    for i, parts_ in enumerate(lab):
        if len(parts_) == 3:
            if parts_[1] not in AGE_BRANCHES:
                raise ValueError("PCT010: unexpected age branch")
            by_language.setdefault(parts_[2], []).append(i)
    if len(lab) != 83 or len(by_language) != 40 or any(len(v) != 2 for v in by_language.values()):
        raise ValueError("PCT010: unexpected table layout")
    lang = pd.DataFrame({k: pct10[f"c{a}"] + pct10[f"c{b}"] for k, (a, b) in by_language.items()})
    if not (lang.sum(axis=1) == pct10["c0"]).all():
        raise ValueError("PCT010: languages do not add up to the total")
    add("language_at_home", lang)
    return pd.concat(parts, ignore_index=True), labels_en


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    sf1.check_changes()
    check_readme()
    geo = read_geo()
    g = pd.DataFrame.from_dict(geo, orient="index", columns=["level", "code", "pop100"]).rename_axis("logrecno")
    states = g[g["level"] == "state"]
    if len(states) != 52 or sf1.PUERTO_RICO not in set(states["code"]) or (g["level"] == "nation").sum() != 1:
        raise ValueError("unexpected states or United States record in the National file")
    us = int(g.loc[g["level"] == "nation", "pop100"].iloc[0])
    if states.loc[states["code"] != sf1.PUERTO_RICO, "pop100"].sum() != us:
        raise ValueError("states do not add up to the United States record")
    counties = g[g["level"] == "county"]
    if not counties.groupby(counties["code"].str[:2])["pop100"].sum().equals(
            states.set_index("code")["pop100"].sort_index()):
        raise ValueError("counties do not add up to their state")
    print("United States", us, "counties", len(counties))
    long, labels_en = tables_long(geo)
    long = long.join(g[["level", "code"]], on="logrecno")
    county = long["level"] == "county"
    long.loc[county, "code"] = long.loc[county, "code"].replace(sf1.RENAMED)
    long = long[~(county & long["code"].isin(sf1.CHANGED[YEAR]))]
    base = long.groupby(["level", "code", "variable"])["value"].transform("sum")
    long["share"] = long["value"] / base
    frames = []
    for level in LEVELS.values():
        valid = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv", dtype=str)["region_id"])
        sub = long[long["level"] == level]
        dropped = sorted(set(sub["code"]) - valid)
        sub = sub[sub["code"].isin(valid) & (base.loc[sub.index] > 0)]
        print(f"  {level}: {sub['code'].nunique()} regions written; not in {BOUNDARY_VERSION}, dropped: {dropped}")
        for variable, layer in VARIABLES.items():
            d = sub[sub["variable"] == variable]
            part = d.rename(columns={"code": "region_id"})[["region_id", "category", "value", "share"]]
            gaps = pd.DataFrame({"region_id": sorted(valid - set(d["code"])), "category": schema.NO_DATA_CATEGORY,
                                 "value": float("nan"), "share": float("nan")})
            part = pd.concat([part, gaps], ignore_index=True)
            part["level"], part["boundary_version"], part["year"] = level, BOUNDARY_VERSION, YEAR
            part["layer"], part["variable"], part["source_id"] = layer, variable, SOURCE_ID
            frames.append(part)
    df = schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])
    return df.sort_values(["variable", "level", "region_id", "category"], ignore_index=True), labels_en


def main() -> int:
    if not have_raw():
        print("raw files missing: run pipeline/download_census_us_decennial_timeline.py")
        return 1
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
