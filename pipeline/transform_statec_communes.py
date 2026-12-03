"""Luxembourg, STATEC 2021 census by commune: citizenship and country of birth (LUSTAT DF_B1625 / DF_B1626).

Reads   data/raw/luxembourg/statec_communes/   (download_statec_communes.py)
Writes  <out dir>/luxembourg_statec_communes.parquet and the .labels_en.json sidecar
        (default out dir data/processed; `--out-dir DIR` writes elsewhere)

Newest official figures by commune that partition the population (QUESTIONS.md Q58; see the download script for
why the annual register figures cannot be used): census of 8 November 2021, both sexes, population of usual
residence. Variables (groups, as STATEC publishes them by commune; the country-level detail stays in the
luxembourg/statec_lustat source):
  culture / citizenship_group       DF_B1625 CITIZEN: Luxembourg, Foreign (EU-27), Foreign (non EU-27), Stateless,
                                    Not stated
  culture / country_of_birth_group  DF_B1626 C_BIRTH: Luxembourg, Other EU-27 Member State, Foreign (non EU-27),
                                    Other, Not stated
The categories are the leaves of the published hierarchy (the aggregate "Foreign" is left out); they must add up
exactly to the published total of every area (checked), so share = value / total. `category` = the French name of
the STATEC code list (as the other STATEC sources); English display names from the English names of the same
code list (sidecar).

Levels:
- LAU (LAU 2024, ids LU_<canton><commune> = the last four digits of STATEC's GEO code, names checked against the
  LAU catalogue). The census has the 102 communes of 2021; two pairs merged on 1 September 2023 (Grosbous + Wahl =
  Groussbus-Wal, LU_0711; Bous + Waldbredimus = Bous-Waldbriedemes, LU_1209). STATEC's own geography hierarchy lists
  the former communes as children of the merged ones, so with SUM_MERGED = True (the setting used, QUESTIONS.md Q103)
  those two LAU regions get the exact sum of their former communes (counts without rounding; nothing is split). With
  SUM_MERGED = False they would be 'no data'.
- NUTS 0 / 2 / 3 (LU = LU00 = LU000, one area): the published national total (GEO "_T").
Every other region of those levels and boundary versions: explicit 'no data'.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "luxembourg/statec_communes"
RAW = schema.RAW_DIR / "luxembourg" / "statec_communes"
NAME = "luxembourg_statec_communes"
LAYER = "culture"
YEAR = 2021
SUM_MERGED = True
# variable -> (data file, dimension, code list, leaf codes)
VARIABLES = {
    "citizenship_group": ("DF_B1625.csv", "CITIZEN", "CL_CITIZEN.xml", ["NAT", "EU_FOR", "NEU", "STLS", "UNK"]),
    "country_of_birth_group": ("DF_B1626.csv", "C_BIRTH", "CL_POB.xml", ["NAT", "EU_OTH", "NEU", "OTH", "UNK"]),
}
NUTS = {"NUTS0": "LU", "NUTS2": "LU00", "NUTS3": "LU000"}
GEO_CODELIST = "CL_CANTON_MUNICIPALITY.xml"


def codelist(path: Path) -> dict[str, dict]:
    """code -> {"parent": code or None, "fr": name, "en": name}."""
    text = path.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'<structure:Code id="([^"]+)"[^>]*>(.*?)</structure:Code>', text, re.S):
        body = m.group(2)
        parent = re.search(r'<structure:Parent>\s*<Ref id="([^"]+)"', body)
        names = dict(re.findall(r'<common:Name xml:lang="(\w+)">([^<]*)</common:Name>', body))
        out[m.group(1)] = {"parent": parent.group(1) if parent else None,
                           "fr": names.get("fr", "").strip(), "en": names.get("en", "").strip()}
    return out


def table(variable: str) -> tuple[pd.DataFrame, dict[str, str]]:
    """(counts: GEO x French category name incl. column '_T', {French: English})."""
    fname, dim, cl, leaves = VARIABLES[variable]
    d = pd.read_csv(RAW / fname, dtype=str, keep_default_na=False)
    d = d[d["SEX"] == "_T"]
    if set(d["TIME_PERIOD"]) != {str(YEAR)}:
        raise ValueError(f"{fname}: unexpected periods {sorted(set(d['TIME_PERIOD']))}")
    if set(d["UNIT_MULT"]) != {"0"}:
        raise ValueError(f"{fname}: unexpected unit multiplier")
    d = d.assign(v=pd.to_numeric(d["OBS_VALUE"]))
    p = d.pivot_table(index="GEO", columns=dim, values="v", aggfunc="first")
    missing = set(leaves) - set(p.columns)
    if missing:
        raise ValueError(f"{fname}: leaf codes missing {missing}")
    p = p[leaves + ["_T"]].fillna(0.0)
    bad = (p[leaves].sum(axis=1) - p["_T"]).abs() > 0.5
    if bad.any():
        raise ValueError(f"{fname}: leaves do not add up to the total in {sorted(p.index[bad])[:5]}")
    codes = codelist(RAW / cl)
    p = p.rename(columns={c: codes[c]["fr"] for c in leaves})
    return p, {codes[c]["fr"]: codes[c]["en"] for c in leaves}


def commune_map(geo_codes: set[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """({STATEC GEO code: LAU 2024 id} for unchanged communes, {merged LAU id: [former GEO codes]})."""
    geo = codelist(RAW / GEO_CODELIST)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = lau[lau["region_id"].str.startswith("LU_")].set_index("region_id")["name"]
    direct, merged = {}, {}
    for lid, name in lau.items():
        code = "LU000" + lid[3:]
        if geo.get(code, {}).get("fr") != name:
            raise ValueError(f"{lid} {name!r}: STATEC code {code} is {geo.get(code)}")
        if code in geo_codes:
            direct[code] = lid
        else:
            merged[lid] = sorted(k for k, c in geo.items() if c["parent"] == code)
            if not merged[lid] or not set(merged[lid]) <= geo_codes:
                raise ValueError(f"{lid} {name!r}: no census figures for it or its former communes")
    communes = {g for g in geo_codes if len(g) == 9}
    used = set(direct) | {c for v in merged.values() for c in v}
    if communes != used:
        raise ValueError(f"census communes not mapped to LAU 2024: {sorted(communes - used)}")
    return direct, merged


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    rows, labels = [], {}
    for variable in VARIABLES:
        p, labels[variable] = table(variable)
        direct, merged = commune_map(set(p.index))
        communes = [g for g in p.index if len(g) == 9]
        if (p.loc[communes].sum() - p.loc["_T"]).abs().max() > 0.5:
            raise ValueError(f"{variable}: communes do not add up to the published national total")
        lau = {lid: p.loc[g] for g, lid in direct.items()}
        if SUM_MERGED:
            lau.update({lid: p.loc[parts].sum() for lid, parts in merged.items()})
        levels = [(lv, "NUTS2024", {rid: p.loc["_T"]}) for lv, rid in NUTS.items()] + [("LAU", "LAU2024", lau)]
        for level, bv, series in levels:
            for rid, s in series.items():
                total = s["_T"]
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER,
                              variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                         for c, v in s.drop("_T").items() if v > 0]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in series]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{NAME}.parquet"
    df.to_parquet(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1,
                                                                   sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; regions with data by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
