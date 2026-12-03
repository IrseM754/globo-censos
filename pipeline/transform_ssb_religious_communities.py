"""Norway, SSB members of the Church of Norway (12026) and of other religious and life stance communities (06326).

Reads   data/raw/norge/ssb_church_members/12026.{no,en}.json and
        data/raw/norge/ssb_religious_communities/06326.{no,en}.json   (download_ssb_religious_communities.py)
Writes  <out dir>/norge_ssb_religion.parquet and the .labels_en.json sidecar
        (default out dir data/processed; `--out-dir DIR` writes elsewhere)

Newest official figures for religion in Norway (QUESTIONS.md Q58). Category names as published in SSB's Norwegian
edition (rule 3, unit suffix " (antall)" dropped), English labels from SSB's English edition of the same table,
matched by code. Two variables, each a partition of the registered population:

  national_church_membership  (source norge/ssb_church_members, table 12026, statistics year Y = newest)
      Members of the Church of Norway, and the residual "Not a member of the Church of Norway (population minus
      members)" = 'Total population' minus 'Members of the Church of Norway', both official counts of the same
      table, region and year (the population is that of 1 January Y+1; SSB itself divides the two for 'Members of
      The Church of Norway as a percentage of inhabitants', table 12025). Levels: the 357 municipalities (= LAU
      2024 codes NO_xxxx, checked one to one), NUTS 3 (counties) and NUTS 2 as exact sums of their municipalities,
      and Norway (NUTS 0, the table's 'The whole country', checked equal to the sum of the municipalities).

  religion  (source norge/ssb_religious_communities, whole country only, year Y+1)
      Members of the Church of Norway (12026, year Y), members of the religious and life stance communities outside
      the Church of Norway by religion/philosophy (06326, 1 January Y+1: the communities that apply for state
      subsidy; every published group except 'All', checked to add up to it), and the residual "Not a member of the
      Church of Norway or of a subsidised religious or life stance community (population minus members)" =
      population on 1 January Y+1 (12026 'Total population') minus both. SSB publishes members outside the Church
      of Norway by region in no current table (the county tables ended in 2020), so this variable is national only.

The residual names are not published by SSB (no original exists), so the English name is stored as the category.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "norge"
NAME = "norge_ssb_religion"
LAYER = "religion"
MEMBERS, POPULATION, OTHERS = "KOSmedlemmerdnk0000", "KOSpersoneralle0000", "KOSmedltroslivs0000"
NOT_MEMBER = "Not a member of the Church of Norway (population minus members)"
NO_COMMUNITY = ("Not a member of the Church of Norway or of a subsidised religious or life stance community "
                "(population minus members)")
ALL = "999"


def cube(source: str, table: str, lang: str) -> tuple[pd.DataFrame, dict[str, dict[str, str]], str]:
    j = json.loads((RAW / source / f"{table}.{lang}.json").read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    (year,) = df["Tid"].unique()
    labels = {d: {k: re.sub(r"\s*\((antall|number)\)$", "", v.strip())
                  for k, v in j["dimension"][d]["category"]["label"].items()} for d in dims}
    return df.drop(columns="Tid"), labels, year


def rows_for(variable, levels, cat) -> list[dict]:
    rows = []
    for level, bv, year, source_id, series in levels:
        for rid, s in series.items():
            s = s[s > 0]
            tot = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                          category=name, value=v, share=v / tot, source_id=source_id) for name, v in s.items()]
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=source_id)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in series]
    return rows


# The whole-country 'religion' partition mixes the church register (statistics year) with 06326 (1 January of the
# next year) for its residual: not shown until QUESTIONS.md Q106.2 is answered.
WITH_COMMUNITIES = False


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("NO_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")

    # --- national_church_membership (12026) ---
    kdf, klab_no, kyear = cube("ssb_church_members", "12026", "no")
    _, klab_en, _ = cube("ssb_church_members", "12026", "en")
    reg = kdf.columns[0]
    wide = kdf.pivot(index=reg, columns="ContentsCode", values="value")
    munis = wide[wide.index.str.fullmatch(r"\d{4}") & (wide[POPULATION].fillna(0) > 0)]
    if set(munis.index) != set(lau.index):
        raise ValueError(f"municipalities differ from LAU 2024: {set(munis.index) ^ set(lau.index)}")
    country = wide.loc["EAK"]
    for c in (MEMBERS, POPULATION):
        if abs(munis[c].sum() - country[c]) > 0.5:
            raise ValueError(f"12026 {c}: municipalities do not add up to the whole country")
    member = klab_no["ContentsCode"][MEMBERS]
    lab_m = {member: klab_en["ContentsCode"][MEMBERS], NOT_MEMBER: NOT_MEMBER}

    def split(df: pd.DataFrame) -> pd.DataFrame:
        if (df[POPULATION] < df[MEMBERS]).any():
            raise ValueError("more members than inhabitants")
        return pd.DataFrame({member: df[MEMBERS], NOT_MEMBER: df[POPULATION] - df[MEMBERS]})

    m = split(munis[[MEMBERS, POPULATION]])
    n3 = m.groupby(lau.loc[m.index, "nuts3"].values).sum()
    n2 = n3.groupby(n3.index.str[:4]).sum()
    year_m = int(kyear)
    src_m = "norge/ssb_church_members"
    levels = [("NUTS0", "NUTS2024", year_m, src_m, {"NO": split(country.to_frame().T).iloc[0]}),
              ("NUTS2", "NUTS2024", year_m, src_m, dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", year_m, src_m, dict(n3.iterrows())),
              ("LAU", "LAU2024", year_m, src_m, {lau.at[g, "lau_id"]: s for g, s in m.iterrows()})]
    rows = rows_for("national_church_membership", levels, cat)

    labels = {"national_church_membership": lab_m}
    if WITH_COMMUNITIES:
        # --- religion (12026 + 06326, whole country) ---
        rdf, rlab_no, ryear = cube("ssb_religious_communities", "06326", "no")
        _, rlab_en, _ = cube("ssb_religious_communities", "06326", "en")
        if int(ryear) != year_m + 1:
            raise ValueError(f"06326 year {ryear} is not the population date of 12026 ({year_m + 1})")
        groups = rdf.set_index("ReligionLivs")["value"]
        total = groups.pop(ALL)
        if abs(groups.sum() - total) > 0.5:
            raise ValueError("06326: groups do not add up to 'All'")
        residual = country[POPULATION] - country[MEMBERS] - total
        if residual < 0:
            raise ValueError("members exceed the population")
        s = pd.Series({member: country[MEMBERS], **{rlab_no["ReligionLivs"][k]: v for k, v in groups.items()},
                       NO_COMMUNITY: residual}, dtype=float)
        lab_r = {member: klab_en["ContentsCode"][MEMBERS], NO_COMMUNITY: NO_COMMUNITY,
                 **{rlab_no["ReligionLivs"][k]: rlab_en["ReligionLivs"][k] for k in groups.index}}
        rows += rows_for("religion", [("NUTS0", "NUTS2024", int(ryear), "norge/ssb_religious_communities",
                                       {"NO": s})], cat)
        labels["religion"] = lab_r
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return df, labels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{NAME}.parquet"
    df.to_parquet(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1,
                                                                    sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; years", d.groupby("variable")["year"].unique().to_dict(), "; regions by level",
          d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
