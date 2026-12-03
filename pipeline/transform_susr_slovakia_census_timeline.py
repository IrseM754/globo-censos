"""Slovak censuses 1991, 2001 and 2011 (ŠÚ SR, STATdata census cubes; download_susr_slovakia_census_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84; 1991 = the last census up to 2000, shown by the timeline at its
first position, Q125: the cubes give 1991 for the country, the NUTS 2 areas and the kraje in the current division).

Reads   data/raw/slovensko/susr_census_timeline/om780{4,5,6,7}rr_SK.zip
Writes  data/processed/slovensko_susr_census_timeline.parquet (parquet: the LAU "no data" rows of all Europe make a
        CSV of ~100 MB) and the .labels_en.json sidecar

Cubes (indicator U_OM_0103 "Stav obyvateľstva k rozhodujúcemu okamihu sčítania", persons; sex = total, age = total;
years 1991, 2001 and 2011; the census moments were 3 March 1991, 26 May 2001 and 21 May 2011):
  om7806rr  národnosť             -> culture/ethnicity
  om7804rr  materinský jazyk      -> language/mother_tongue
  om7805rr  náboženské vyznanie   -> religion/religion
  om7807rr  štátna príslušnosť    -> culture/citizenship_country (not for NUTS 0 in 2011: the national 2011 figures
            of that mode are already in europa/eurostat_migr_pop_timeline, and two sources with data for the same
            region, mode and year are not allowed; 2001 and the sub-national levels of 2011 are new)
The cubes give the same short lists for every census (for ethnicity 10 nationalities + "Iná" + "Nezistená"; for
mother tongue 9 languages + "Iný jazyk" + "Nezistený"; for religion 5 churches + "ostatné", "bez náboženského
vyznania", "nezistené"; for citizenship SK, CZ, "Ostatné", stateless, "Nezistené"): the census's longer lists are
grouped by ŠÚ SR itself into "Iná"/"Iný jazyk"/"ostatné"/"Ostatné". Those lists are kept exactly as published. The
item "Spolu" (TOTAL) is the total, not a category; the items must add up exactly to it in every territory (checked),
share = value / total. Zeros are not written; a territory whose total is 0 stays 'no data'.

`category` = Slovak label of the cube's codelist (`name_sk`) as published; English labels in the sidecar: the names of
the same categories in the 2021 census source (slovensko/susr_census2021, config/categories.yaml) and in the
register source (slovensko/susr_register) where the category is the same (ENGLISH below), otherwise the cube's own
English label (`name_en`).

Geography (cube notes, saved as om780xrr.notes.json): NUTS 2 areas, kraje and okresy in the current administrative
division (valid since 1996); municipalities in the division valid in the census year.
  SK0                         -> NUTS0 SK
  SK01-SK04 (published areas) -> NUTS2 (checked to equal the sum of their kraje)
  kraj SK010-SK042            -> NUTS3 (name checked against the NUTS 2024 catalog; kraje add up to the country)
  municipality SK0xxxx<6>     -> LAU 2024 `SK_<last 6 digits>`, 2011 only (same name and NUTS 3 checks as the 2021
                                 source). In 2011 the cube lists the 2926 municipalities of the 2021 census and of LAU
                                 2024 (all but the uninhabited military district Valaškovce, SK_518638, left out by the
                                 cube and kept 'no data'). In 2001 it lists only 2918: eight municipalities were created
                                 later (2002-2011) from parts of others, and which ones is not in the data, so the 2001
                                 municipal figures are not matched to LAU 2024 (left 'no data').
  okresy (no geometry level in the catalogs) and the Košice I-IV aggregate are not used.
Every other region of the levels used gets 'no data' for each (variable, year).
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_susr_slovakia as base  # noqa: E402  (catalog, name normalisation, LAU checks of the 2021 census)

SOURCE_ID = "slovensko/susr_census_timeline"
RAW = schema.RAW_DIR / "slovensko" / "susr_census_timeline"
OUT = schema.PROCESSED_DIR / "slovensko_susr_census_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "slovensko_susr_census_timeline.labels_en.json"
YEARS = (1991, 2001, 2011)   # 1991 (census of 3 March 1991) = what the timeline shows at year 2000 (Q125)
INDICATOR, UNIT, TOTAL = "U_OM_0103", "UNIT_PERS", "TOTAL"
# cube: (category dimension, layer, variable)
CUBES = {
    "om7806rr": ("e_national", "culture", "ethnicity"),
    "om7804rr": ("e_language", "language", "mother_tongue"),
    "om7805rr": ("e_religion", "religion", "religion"),
    "om7807rr": ("e_country", "culture", "citizenship_country"),
}
LAU_YEARS = {2011}                                  # see the docstring: 2001 municipalities not matched to LAU 2024
SKIP = {("citizenship_country", 2011, "NUTS0")}     # in europa/eurostat_migr_pop_timeline
NUTS2 = ("SK01", "SK02", "SK03", "SK04")
GAP_LEVELS = base.GAP_LEVELS
# English names of the same categories in slovensko/susr_census2021 and slovensko/susr_register (categories.yaml)
ENGLISH = {
    "ethnicity": {"Slovenská": "Slovak", "Maďarská": "Hungarian", "Rómska": "Romani", "Rusínska": "Ruthenian",
                  "Česká": "Czech", "Ukrajinská": "Ukrainian", "Nemecká": "German", "Poľská": "Polish",
                  "Ruská": "Russian", "Iná": "other", "Nezistená": "not found out"},
    "mother_tongue": {"Slovenský": "Slovak", "Maďarský": "Hungarian", "Rómsky": "Romani", "Rusínsky": "Ruthenian",
                      "Český": "Czech", "Ukrajinský": "Ukrainian", "Nemecký": "German", "Poľský": "Polish",
                      "Iný jazyk": "other", "Nezistený": "not found out"},
    "religion": {
        "Rímskokatolícka cirkev v Slovenskej republike (rímskokatolícke) / Rímskokatolícka cirkev":
            "Roman Catholic Church in the Slovak Republic (Roman Catholic)",
        "Evanjelická cirkev augsburského vyznania na Slovensku (evanjelické) / Evanjelická cirkev augsburského "
        "vyznania": "Evangelical Church of the Augsburg Confession in Slovakia",
        "Gréckokatolícka cirkev na Slovensku (gréckokatolícke) / Gréckokatolícka cirkev":
            "Greek Catholic Church in Slovakia (Greek Catholic)",
        "Reformovaná kresťanská cirkev na Slovensku (kalvínske) / Reformovaná kresťanská cirkev":
            "Reformed Christian Church in Slovakia (Calvinist)",
        "Pravoslávna cirkev na Slovensku (pravoslávne) / Pravoslávna cirkev": "Orthodox Church in Slovakia (Orthodox)",
        "ostatné": "other", "bez náboženského vyznania": "with no religious belief", "nezistené": "not found out"},
    "citizenship_country": {"Slovenská republika": "Slovakia", "Česká republika": "Czechia", "Ostatné": "Other",
                            "Bez štátnej príslušnosti": "Stateless", "Nezistené": "Unknown"},
}


def have_raw() -> bool:
    return all((RAW / f"{cube}_SK.zip").is_file() for cube in CUBES)


def read_cube(cube: str, dim: str) -> tuple[pd.DataFrame, dict, dict]:
    """(rows of sex = age = total for YEARS, {category code: (Slovak, English)}, {territory code: Slovak name})."""
    with zipfile.ZipFile(RAW / f"{cube}_SK.zip") as z:
        d = pd.read_csv(io.BytesIO(z.read(f"{cube}_CSV_SK.csv")), dtype=str, keep_default_na=False)
        cl = pd.read_csv(io.BytesIO(z.read(f"codelists/{dim}.csv")), dtype=str, keep_default_na=False)
        terr = pd.read_csv(io.BytesIO(z.read("codelists/e_nuts15.csv")), dtype=str, keep_default_na=False)
    if set(d["e_indic_code"]) != {INDICATOR} or set(d["e_unit_code"]) != {UNIT}:
        raise ValueError(f"{cube}: indicators {set(d['e_indic_code'])}, units {set(d['e_unit_code'])}")
    d = d[(d["e_sex_code"] == TOTAL) & (d["e_age_code"] == TOTAL) & d["e_year_code"].isin(map(str, YEARS))].copy()
    d["value"] = pd.to_numeric(d["hodnota"], errors="raise")
    if d["value"].isna().any() or (d["value"] != d["value"].round()).any() or (d["value"] < 0).any():
        raise ValueError(f"{cube}: values that are not counts")
    if d.duplicated(["e_year_code", "e_nuts15_code", f"{dim}_code"]).any():
        raise ValueError(f"{cube}: duplicate cells")
    names = {c: (sk.strip(), en.strip()) for c, sk, en in zip(cl["code"], cl["name_sk"], cl["name_en"])}
    return d, names, dict(zip(terr["code"], terr["name_sk"]))


def transform() -> tuple[pd.DataFrame, dict]:
    names, lau_to_nuts3, reg = base.catalog()
    rows, labels, totals = [], {}, defaultdict(dict)
    for cube, (dim, layer, variable) in CUBES.items():
        d, cats, terr_names = read_cube(cube, dim)
        lab = labels.setdefault(variable, {})
        for year in YEARS:
            dy = d[d["e_year_code"] == str(year)]
            cells: dict = defaultdict(dict)
            for t, c, v in zip(dy["e_nuts15_code"], dy[f"{dim}_code"], dy["value"]):
                cells[t][c] = int(v)
            parts: dict[str, tuple[dict, int]] = {}
            for t, vals in cells.items():
                if TOTAL not in vals:
                    raise ValueError(f"{cube} {year} {t}: no total")
                items = {c: v for c, v in vals.items() if c != TOTAL}
                if set(items) - set(cats):
                    raise ValueError(f"{cube} {year} {t}: unknown categories {set(items) - set(cats)}")
                if sum(items.values()) != vals[TOTAL]:
                    raise ValueError(f"{cube} {year} {t}: items {sum(items.values())} != total {vals[TOTAL]}")
                parts[t] = (items, vals[TOTAL])
            country = parts["SK0"][1]
            totals[year][cube] = country
            kraje = [t for t in parts if len(t) == 5]
            munis = [t for t in parts if len(t) == 12]
            if len(kraje) != 8 or sum(parts[t][1] for t in kraje) != country:
                raise ValueError(f"{cube} {year}: kraje {sorted(kraje)} do not add up to the country")
            if sum(parts[t][1] for t in munis) != country:
                raise ValueError(f"{cube} {year}: municipalities do not add up to the country")
            for n2 in NUTS2:
                for c in set(parts[n2][0]) | {TOTAL}:
                    got = parts[n2][1] if c == TOTAL else parts[n2][0].get(c, 0)
                    if got != sum((parts[k][1] if c == TOTAL else parts[k][0].get(c, 0))
                                  for k in kraje if k.startswith(n2)):
                        raise ValueError(f"{cube} {year} {n2} {c}: NUTS 2 != sum of its kraje")
            units: list[tuple[str, str, str, str]] = [("SK0", "SK", "NUTS0", "NUTS2024")]
            units += [(n2, n2, "NUTS2", "NUTS2024") for n2 in NUTS2]
            for k in kraje:
                if names.get(("NUTS2024", k)) != terr_names[k]:
                    raise ValueError(f"kraj {k} {terr_names[k]!r} != NUTS3 {names.get(('NUTS2024', k))!r}")
                units.append((k, k, "NUTS3", "NUTS2024"))
            if year in LAU_YEARS:
                for m in munis:
                    # STATdata writes homonyms as "Jablonové, okres Malacky" (GISCO: "(okres Malacky)")
                    (rid, lvl, bv), = base.target("OB", m, terr_names[m].replace(",", " "), names, lau_to_nuts3)
                    units.append((m, rid, lvl, bv))
            for t, rid, lvl, bv in units:
                if (variable, year, lvl) in SKIP:
                    continue
                items, total = parts[t]
                if total == 0:
                    continue
                for c, v in items.items():
                    sk, en = cats[c]
                    lab[sk] = ENGLISH[variable].get(sk) or en
                    if v:
                        rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                                         variable=variable, category=sk, value=v, share=v / total,
                                         source_id=SOURCE_ID))
    for year, t in totals.items():
        if len(set(t.values())) != 1:
            raise ValueError(f"{year}: country totals differ between cubes: {t}")
    covered = {(r["variable"], r["year"], r["region_id"]) for r in rows}
    gaps = []
    for _, layer, variable in CUBES.values():
        for year in YEARS:
            for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
                if (bv, lvl) in GAP_LEVELS:
                    gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                                  variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                                  source_id=SOURCE_ID)
                             for rid in g["region_id"] if (variable, year, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d.groupby(["year", "variable", "level"])["region_id"].nunique().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
