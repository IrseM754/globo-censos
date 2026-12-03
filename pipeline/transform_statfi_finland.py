"""Finnish population structure statistics (Statistics Finland, population register) -> common format.

Files: see data/raw/suomi/statfi_vaerak/SOURCE.md (year = latest in the extracts).
  11rm  language by municipality             -> language/registered_language (LAU, NUTS0)
  11rl  language by region                   -> language/registered_language (NUTS3)
  11rh  citizenship by municipality          -> culture/citizenship_country  (LAU, NUTS0)
  11rq  country of birth by municipality     -> culture/country_of_birth     (LAU, NUTS0)
  11rv  origin and background country        -> culture/country_of_origin    (LAU, NUTS0): "Finland" = persons with
        by municipality                         Finnish background (at least one parent born in Finland); for persons
                                                with foreign background, the parents' country of birth (or their own
                                                when the parents' is unknown), as defined by Statistics Finland
  11rx  religious community, whole country   -> religion/religion            (NUTS0)
Population on 31 December (Population Information System, full count, not a sample). One answer per person:
leaves are every item except the totals and subtotals (language: "SSS", "01" national languages, "02" foreign
languages; countries: "SSS", "ULK" foreign countries and the continents; religion: "SSS" and every "x00" group that
has sub-items). Leaves add up exactly to the total where nothing is suppressed (checked: country rows, regions),
so share = value / total. Municipal cells under 10 persons are published as "..." (confidential): they go to the
residual "Not published (confidential)" = total - sum of the published leaves (QUESTIONS.md Q16 = B), never
estimated. `category` = English label published by Statistics Finland (English edition of the API; the Finnish
metadata is kept in the raw files).

Geography:
  municipality KUnnn  -> GISCO LAU 2024 `FI_nnn` (name checked: GISCO gives "Finnish / Swedish" for bilingual
                         municipalities, the table uses one of them). The tables use the regional division of
                         1 January 2026: municipalities changed by a merger since the LAU 2024 reference date
                         (population on 31 Dec 2023 differs between the 2026 division, 11re, and that year's own
                         division, 11rf, or the 2023 municipality is absent from the 2026 division) get 'no data'
                         on their LAU 2024 polygons, as do LAU 2024 units with no municipality in the table; the
                         merged municipality goes to the derived boundary FIMERGE2026 instead (QUESTIONS.md Q27 = A,
                         transform_boundaries_finland_mergers.py: FI_507M = Mäntyharju + Pertunmaa polygons).
  region MKnn         -> NUTS3: the NUTS 2024 region whose LAU 2024 municipalities (official LAU -> NUTS 2024
                         correspondence) add up to the region's total population; every fully published language
                         is checked to add up as well.
  WHOLE COUNTRY       -> NUTS0 FI.
Citizenship and country of birth are written at LAU and, from the published WHOLE COUNTRY row, at NUTS 0 (newer
than Eurostat's census 2021 tables, and the only national figures for the timeline years before 2011); at NUTS 2/3
Eurostat's cens_21ctz_r3 / cens_21cob_r3 fill these modes, the tables do not publish those levels. Mainland
Finland / Åland (NUTS1) and the NUTS2 regions (groups of regions, not published as such) are not written. Regions of the written levels without data get
'no data' (validator coverage).

Writes data/processed/suomi_statfi_vaerak.parquet.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "suomi/statfi_vaerak"
RAW = schema.RAW_DIR / "suomi" / "statfi_vaerak"
OUT = schema.PROCESSED_DIR / "suomi_statfi_vaerak.parquet"
AREA, LANG, COUNTRY, RELIGION = "alue_23_20260101", "kieli_15_20180102", "valtio_19_20190101", "uskontokunta_10_20190101"
TOTAL, COUNTRY_ROW = "SSS", "SSS"
LANG_SUBTOTALS = {"SSS", "01", "02"}
COUNTRY_SUBTOTALS = {"SSS", "ULK", "EUR", "AFR", "AME", "AAS", "OSE"}
# variable -> (layer, table, category dimension, levels)
TABLES = {
    "registered_language": ("language", "11rm", LANG, ("LAU", "NUTS0")),
    "citizenship_country": ("culture", "11rh", COUNTRY, ("LAU", "NUTS0")),
    "country_of_birth": ("culture", "11rq", COUNTRY, ("LAU", "NUTS0")),
    "country_of_origin": ("culture", "11rv", COUNTRY, ("LAU", "NUTS0")),
}
MUNI_RE = re.compile(r"^KU(\d{3})$")
DERIVED_VERSION = "FIMERGE2026"
DERIVED_GEOJSON = schema.BOUNDARIES_DIR / f"{DERIVED_VERSION}.geojson"


def derived_units() -> dict[str, str]:
    """{municipality number: FIMERGE2026 region_id} from the derived geometry (empty if not built)."""
    if not DERIVED_GEOJSON.exists():
        return {}
    fc = json.loads(DERIVED_GEOJSON.read_text(encoding="utf-8"))
    return {f["properties"]["municipality"]: f["properties"]["region_id"] for f in fc["features"]}


def extract_path(table: str) -> Path:
    files = sorted(RAW.glob(f"{table}.[0-9][0-9][0-9][0-9].json"))
    if len(files) != 1:
        raise FileNotFoundError(f"{RAW}/{table}.<year>.json: {len(files)} files")
    return files[0]


def read_extract(table: str, cat_dim: str) -> tuple[int, dict, dict, dict]:
    """Return (year, {(area or None, category): value or None}, area labels, category labels (ordered))."""
    js = json.loads(extract_path(table).read_text(encoding="utf-8"))
    ids, sizes = js["id"], js["size"]
    orders = []
    for d in ids:
        cat = js["dimension"][d]["category"]
        orders.append(sorted(cat["index"], key=cat["index"].get))
    for d, s in zip(ids, sizes):
        if d not in (AREA, cat_dim) and s != 1:
            raise ValueError(f"{table}: more than one value in {d}")
    years = js["dimension"]["timeperiod_y"]["category"]["index"]
    if len(years) != 1:
        raise ValueError(f"{table}: years {list(years)}")
    out = {}
    for flat, v in enumerate(js["value"]):
        idx, rest = [], flat
        for s in reversed(sizes):
            idx.append(rest % s)
            rest //= s
        idx.reverse()
        area = orders[ids.index(AREA)][idx[ids.index(AREA)]] if AREA in ids else None
        out[(area, orders[ids.index(cat_dim)][idx[ids.index(cat_dim)]])] = None if v is None else int(v)
    areas = js["dimension"][AREA]["category"]["label"] if AREA in ids else {}
    cats = {c: js["dimension"][cat_dim]["category"]["label"][c] for c in orders[ids.index(cat_dim)]}
    return int(next(iter(years))), out, areas, cats


def leaves(cat_dim: str, cats: dict) -> list[str]:
    if cat_dim == LANG:
        return [c for c in cats if c not in LANG_SUBTOTALS]
    if cat_dim == COUNTRY:
        return [c for c in cats if c not in COUNTRY_SUBTOTALS]
    parents = {c for c in cats if re.fullmatch(r"[A-Z]00", c) and any(k[0] == c[0] and k != c for k in cats)}
    return [c for c in cats if c != TOTAL and c not in parents]


def check_hierarchy(table: str, cat_dim: str, values: dict, area, cats: dict) -> None:
    """Leaves add up to the total, and the subtotals to their items (rows without suppressed cells)."""
    get = lambda c: values[(area, c)]  # noqa: E731
    lv = leaves(cat_dim, cats)
    if any(get(c) is None for c in list(cats)):
        raise ValueError(f"{table} {area}: suppressed cell in a fully published row")
    if sum(get(c) for c in lv) != get(TOTAL):
        raise ValueError(f"{table} {area}: leaves do not add up to the total")
    if cat_dim == LANG and get("01") != get("fi") + get("sv") + get("se"):
        raise ValueError(f"{table} {area}: national languages subtotal")
    if cat_dim == COUNTRY and get("ULK") != get(TOTAL) - get("246"):   # ULK includes "Unknown"
        raise ValueError(f"{table} {area}: foreign countries subtotal")
    if cat_dim == RELIGION:
        for p in {c for c in cats if re.fullmatch(r"[A-Z]00", c)} - set(lv):
            if get(p) != sum(get(c) for c in lv if c[0] == p[0]):
                raise ValueError(f"{table}: {p} != its items")


def merged_municipalities() -> set[str]:
    """Municipality numbers whose territory changed between the LAU 2024 reference date and the tables' division.

    Population on 31 Dec 2023 in the municipalities of that year (11rf) vs in the tables' regional division (11re):
    a number whose population differs, or that has population in 2023 but is absent from the tables' division.
    """
    def totals(table: str, dim: str) -> dict[str, int]:
        js = json.loads((RAW / f"{table}.2023.json").read_text(encoding="utf-8"))
        cat = js["dimension"][dim]["category"]
        order = sorted(cat["index"], key=cat["index"].get)
        if len(js["value"]) != len(order):
            raise ValueError(f"{table}: unexpected extract")
        return {MUNI_RE.match(c).group(1): v for c, v in zip(order, js["value"]) if MUNI_RE.match(c) and v}
    old, new = totals("11rf", "kunta_85_20190101"), totals("11re", AREA)
    if sum(old.values()) != sum(new.values()):
        raise ValueError("11rf and 11re totals differ")
    return {n for n in old if new.get(n) != old[n]} | {n for n in new if old.get(n) != new[n]}


def norm(name: str) -> str:
    s = unicodedata.normalize("NFC", str(name)).casefold()
    return re.sub(r"\s+", " ", s).strip()


def row(rid, lvl, bv, year, layer, variable, cat, value, total) -> dict:
    return dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                category=cat, value=value, share=value / total, source_id=SOURCE_ID)


def transform() -> pd.DataFrame:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_names = dict(zip(lau["region_id"], lau["name"]))
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    nuts3_of = dict(zip(corr["lau_id"], corr["nuts3"]))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows, years, written = [], set(), {}
    muni_totals = {}
    merged = merged_municipalities()
    derived = derived_units()
    if not set(derived) <= merged:
        raise ValueError(f"derived units for unchanged municipalities: {sorted(set(derived) - merged)}")
    for variable, (layer, table, cat_dim, levels) in TABLES.items():
        year, values, areas, cats = read_extract(table, cat_dim)
        years.add(year)
        lv = leaves(cat_dim, cats)
        check_hierarchy(table, cat_dim, values, COUNTRY_ROW, cats)
        munis = {}
        for code, label in areas.items():
            m = MUNI_RE.match(code)
            if m:
                munis[m.group(1)] = label
            elif code != COUNTRY_ROW:
                raise ValueError(f"{table}: unexpected area {code} {label!r}")
        # Municipal totals and fully published leaves add up to the country.
        if sum(values[(f"KU{n}", TOTAL)] for n in munis) != values[(COUNTRY_ROW, TOTAL)]:
            raise ValueError(f"{table}: municipalities do not add up to the country")
        for c in lv:
            mv = [values[(f"KU{n}", c)] for n in munis]
            if None not in mv and sum(mv) != values[(COUNTRY_ROW, c)]:
                raise ValueError(f"{table}: municipalities do not add up to the country ({c})")
        for n, label in munis.items():
            rid = f"FI_{n}"
            if rid not in lau_names:
                raise ValueError(f"{table}: municipality {n} {label!r} not in LAU 2024")
            if norm(label) not in {norm(x) for x in lau_names[rid].split(" / ")}:
                raise ValueError(f"{table}: municipality {n} {label!r} != LAU {lau_names[rid]!r}")
            total = values[(f"KU{n}", TOTAL)]
            if variable == "registered_language":
                muni_totals[rid] = total
            if n in merged and n not in derived:
                continue   # its LAU 2024 polygon no longer matches the municipality of the table -> 'no data'
            rid, bv = (derived[n], DERIVED_VERSION) if n in derived else (rid, "LAU2024")
            pub = {cats[c]: values[(f"KU{n}", c)] for c in lv if values[(f"KU{n}", c)] is not None}
            diff = total - sum(pub.values())
            if diff < 0 or (diff > 0 and len(pub) == len(lv)) or total <= 0:
                raise ValueError(f"{table} {rid}: partition {sum(pub.values())} vs total {total}")
            if diff:
                pub[schema.NOT_PUBLISHED_CONFIDENTIAL] = diff
            rows += [row(rid, "LAU", bv, year, layer, variable, c, v, total) for c, v in pub.items() if v]
        if "NUTS0" in levels:
            total = values[(COUNTRY_ROW, TOTAL)]
            rows += [row("FI", "NUTS0", "NUTS2024", year, layer, variable, cats[c], values[(COUNTRY_ROW, c)], total)
                     for c in lv if values[(COUNTRY_ROW, c)]]
        written[variable] = (layer, levels)
        if variable == "registered_language":
            lang_values, lang_cats, lang_munis = values, cats, munis
    # Language by region (11rl) -> NUTS3, matched through the municipalities' NUTS3 in the LAU -> NUTS correspondence.
    year, values, areas, cats = read_extract("11rl", LANG)
    years.add(year)
    if cats != lang_cats:
        raise ValueError("11rl and 11rm language lists differ")
    lv = leaves(LANG, cats)
    check_hierarchy("11rl", LANG, values, COUNTRY_ROW, cats)
    by_nuts3: dict[str, list[str]] = {}
    for n in lang_munis:
        by_nuts3.setdefault(nuts3_of[f"FI_{n}"], []).append(n)
    n3_total = {k: sum(muni_totals[f"FI_{n}"] for n in v) for k, v in by_nuts3.items()}
    regions = [c for c in areas if c.startswith("MK")]
    matched = set()
    for code in regions:
        check_hierarchy("11rl", LANG, values, code, cats)
        total = values[(code, TOTAL)]
        cand = [k for k, t in n3_total.items() if t == total]
        if len(cand) != 1:
            raise ValueError(f"11rl {code}: {len(cand)} NUTS3 regions with total {total}")
        n3 = cand[0]
        for c in lv:
            mv = [lang_values[(f"KU{n}", c)] for n in by_nuts3[n3]]
            if None not in mv and sum(mv) != values[(code, c)]:
                raise ValueError(f"11rl {code} -> {n3}: {c} does not add up")
        matched.add(n3)
        rows += [row(n3, "NUTS3", "NUTS2024", year, "language", "registered_language", cats[c], values[(code, c)],
                     total) for c in lv if values[(code, c)]]
    fi3 = set(nuts.loc[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("FI"), "region_id"])
    if matched != fi3:
        raise ValueError(f"11rl: regions {sorted(matched)} != NUTS3 {sorted(fi3)}")
    written["registered_language"] = ("language", ("LAU", "NUTS3", "NUTS0"))
    # Religious community (11rx) -> NUTS0.
    year, values, _, cats = read_extract("11rx", RELIGION)
    years.add(year)
    check_hierarchy("11rx", RELIGION, values, None, cats)
    total = values[(None, TOTAL)]
    rows += [row("FI", "NUTS0", "NUTS2024", year, "religion", "religion", cats[c], values[(None, c)], total)
             for c in leaves(RELIGION, cats) if values[(None, c)]]
    written["religion"] = ("religion", ("NUTS0",))
    if len(years) != 1:
        raise ValueError(f"extracts of different years: {years}")
    year = years.pop()
    covered = {(r["variable"], r["region_id"]) for r in rows}
    catalogue = pd.concat([lau[["region_id", "level", "boundary_version"]],
                           nuts[["region_id", "level", "boundary_version"]]])
    gaps = [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, levels) in written.items()
            for rid, lvl, bv in zip(catalogue["region_id"], catalogue["level"], catalogue["boundary_version"])
            if lvl in levels and (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(d["year"].unique()))
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("categories:", d.groupby("variable")["category"].nunique().to_dict())
    conf = d[d["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print("confidential residuals:", conf.groupby("variable")["region_id"].nunique().to_dict(),
          "max share", conf.groupby("variable")["share"].max().round(4).to_dict())
    fi_lau = set(df.loc[(df["level"] == "LAU") & df["region_id"].str.startswith("FI_") &
                        (df["category"] == schema.NO_DATA_CATEGORY), "region_id"])
    print("Finnish LAU without data:", sorted(fi_lau))
    return 0


if __name__ == "__main__":
    sys.exit(main())
