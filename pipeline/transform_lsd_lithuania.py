"""Lithuania Population and Housing Census 2021 (Statistics Lithuania SDMX extracts) -> common format.

Dataflows (year 2021 only; see data/raw/lietuva/lsd_census2021/SOURCE.md):
  S3R778_GBS010301   ethnicity by territory, age, sex  -> culture/ethnicity (sex = total, age = total)
  (S3R778_GBS010503  ethnicity, country, extended list: not used since the newer register gives the country's
                     ethnicity, transform_lsd_lithuania_register.py; QUESTIONS.md Q48. NUTS 0 LT ethnicity = 'no data' here.)
  S3R778_GBS010509   mother tongue by territory         -> language/mother_tongue
  S3R778_GBS010306_1 religion by territory              -> religion/religion

`category` = Lithuanian label as published; the English label of the same code (from the codelist) goes to the
.labels_en.json sidecar, with three errata of the published English corrected from the Lithuanian name
(EN_FIXES). The item `TOT` is the total. A region's categories must add up exactly to its total; where some cells
are flagged confidential, the difference (published total - published categories) is written as the residual
"Not published (confidential)" (QUESTIONS.md Q16 = B; nothing estimated). `nebuvo` (category not applicable) = 0.

Geography (codelist SavivaldybesM1411): `00` -> NUTS0 LT; `LT01`, `LT02` -> NUTS2; the 10 counties -> NUTS3 by
name (Lithuanian name = NUTS 2024 name), and each county total must equal the sum of its municipalities under the
official LAU 2024 -> NUTS 2024 correspondence; the 60 municipalities -> LAU 2024 `LT_<code>` (abbreviated name
expanded and checked against the GISCO name). Every other NUTS 2024 NUTS0/2/3 and LAU 2024 region gets 'no data'.

Writes data/processed/lietuva_lsd_census2021.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "lietuva/lsd_census2021"
RAW = schema.RAW_DIR / "lietuva" / "lsd_census2021"
OUT = schema.PROCESSED_DIR / "lietuva_lsd_census2021.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "lietuva_lsd_census2021.labels_en.json"
YEAR = "2021"
TERR = "SavivaldybesM1411"
TOTAL = "TOT"
COUNTRY = "00"
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}
NS = {"g": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic",
      "s": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure",
      "c": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
# dataflow -> (structure id, layer, variable, category dimension, fixed dimensions, territories used)
TABLES = {
    "S3R778_GBS010301": ("GBS010301", "culture", "ethnicity", "GBS_TAUTYBE2_0301",
                         {"Lytis": "0", "GBS_amzius_GBS010301": TOTAL}, "subnational"),
    # S3R778_GBS010503 (ethnicity of the whole country, extended nomenclature) is downloaded but no longer used:
    # the country's ethnicity comes from the newer population register (transform_lsd_lithuania_register.py,
    # QUESTIONS.md Q48), so the census ethnicity is written for NUTS 2, the counties and the municipalities only.
    "S3R778_GBS010509": ("GBS010509", "language", "mother_tongue", "GBS_kalbos_09", {}, "all"),
    "S3R778_GBS010306_1": ("GBS010306_1", "religion", "religion", "GBS_religija_06", {}, "all"),
}
# Published English labels that contradict the Lithuanian name of the same code (codelist, code) -> English.
EN_FIXES = {
    ("GBS_tautybe_05", "ROM"): "Roma",        # lt "Romai", published en "Tatars"
    ("GBS_tautybe_05", "TOR"): "Tatars",      # lt "Totoriai", published en "Romani"
    ("GBS_tautybe_05", "DE"): "Germans",      # lt "Vokiečiai", published en "Vokiečiai"
}
# Ethnicity by territory: the categories differ from the published total by a few persons in 66 of 73
# territories (apparently statistical disclosure control, as in Estonia; the country table adds up exactly).
# Larger differences mean a parsing error.
MAX_NOISE = 20
noise: list[float] = []
ABBREV = [(" m. sav.", " miesto savivaldybė"), (" r. sav.", " rajono savivaldybė"), (" sav.", " savivaldybė")]


def clean(s: str | None) -> str:
    return " ".join((s or "").split())


def codelists(path: Path) -> dict[str, dict[str, dict[str, str]]]:
    """{codelist id: {code: {lang: name}}}."""
    out: dict = {}
    for cl in ET.parse(path).getroot().iter(f"{{{NS['s']}}}Codelist"):
        codes = out.setdefault(cl.get("id"), {})
        for code in cl.findall("s:Code", NS):
            codes[code.get("id")] = {n.get(XML_LANG): clean(n.text) for n in code.findall("c:Name", NS)}
    return out


def observations(path: Path) -> list[tuple[dict[str, str], float | None, str | None]]:
    """[(key {dimension: code}, value or None, OBS_STATUS or None)]."""
    out = []
    for _, obs in ET.iterparse(path):
        if obs.tag != f"{{{NS['g']}}}Obs":
            continue
        key = {v.get("id"): v.get("value") for v in obs.find("g:ObsKey", NS)}
        raw = obs.find("g:ObsValue", NS).get("value")
        attrs = {v.get("id"): v.get("value") for v in obs.iterfind("g:Attributes/g:Value", NS)}
        value = None if raw in (None, "", "NaN") else float(raw)
        out.append((key, value, attrs.get("OBS_STATUS")))
        obs.clear()
    return out


def cells(flow: str) -> dict[str, dict[str, tuple[float | None, str | None]]]:
    """{territory: {category code: (value, status)}} for YEAR and the table's fixed dimensions."""
    _, _, _, cat, fixed, _ = TABLES[flow]
    out: dict = defaultdict(dict)
    for key, value, status in observations(RAW / f"{flow}.data.xml"):
        if key.get("LAIKOTARPIS") != YEAR or any(key.get(d) != v for d, v in fixed.items()):
            continue
        terr = key.get(TERR, COUNTRY)
        if key[cat] in out[terr]:
            raise ValueError(f"{flow} {terr} {key[cat]}: duplicate observation")
        out[terr][key[cat]] = (value, status)
    return dict(out)


def partition(flow: str, terr: str, vals: dict) -> tuple[list[tuple[str, float]], float] | None:
    """([(category code or the residual name, value)], share denominator); None if the total is missing or
    the residual would be negative. Without confidential cells the categories may differ from the published
    total by at most MAX_NOISE persons (disclosure-control noise) and the denominator is their sum; with
    confidential cells it is the published total and the residual closes the partition."""
    total, _ = vals.get(TOTAL, (None, None))
    if total is None:
        return None
    out, confidential = [], False
    for code, (value, status) in vals.items():
        if code == TOTAL:
            continue
        if value is None:
            if status == "nebuvo":
                continue
            if status != "konfidencialus":
                raise ValueError(f"{flow} {terr} {code}: no value, status {status!r}")
            confidential = True
            continue
        out.append((code, value))
    published = sum(v for _, v in out)
    residual = total - published
    if confidential:
        if residual < 0:
            return None
        if residual:
            out.append((schema.NOT_PUBLISHED_CONFIDENTIAL, residual))
        return out, total
    if abs(residual) > MAX_NOISE:
        raise ValueError(f"{flow} {terr}: categories {published:.0f} != total {total:.0f}")
    noise.append(residual)
    return out, published


def expand(name: str) -> str:
    for short, full in ABBREV:
        if name.endswith(short):
            return name[: -len(short)] + full
    return name


def territories(terr_codes: dict[str, dict[str, str]], reg: pd.DataFrame,
                lau_nuts: dict[str, str]) -> dict[str, tuple[str, str, str]]:
    """{territory code: (region_id, level, boundary_version)}."""
    lt = reg[reg["region_id"].str.startswith("LT")]
    nuts = {(lvl, clean(n)): rid for lvl, n, rid in zip(lt["level"], lt["name"], lt["region_id"])
            if lvl.startswith("NUTS")}
    lau = {rid: clean(n) for rid, n, bv in zip(lt["region_id"], lt["name"], lt["boundary_version"])
           if bv == "LAU2024"}
    out = {COUNTRY: ("LT", "NUTS0", "NUTS2024")}
    for code, names in terr_codes.items():
        name = names.get("lt", "")
        if code in ("LT01", "LT02"):
            out[code] = (code, "NUTS2", "NUTS2024")
        elif name.endswith("apskritis"):
            out[code] = (nuts[("NUTS3", name)], "NUTS3", "NUTS2024")
        elif code != COUNTRY:
            rid = f"LT_{code}"
            if lau.get(rid) != expand(name):
                raise ValueError(f"{code}: {expand(name)!r} != LAU name {lau.get(rid)!r}")
            out[code] = (rid, "LAU", "LAU2024")
    if sorted(r for r, lvl, _ in out.values() if lvl == "LAU") != sorted(lau):
        raise ValueError("municipalities do not match LAU 2024")
    if {lau_nuts[r] for r in lau} != {r for r, lvl, _ in out.values() if lvl == "NUTS3"}:
        raise ValueError("counties do not match the LAU -> NUTS3 correspondence")
    return out


def check_counties(flow: str, data: dict, terr: dict, lau_nuts: dict[str, str]) -> None:
    """Each county total = sum of its municipalities' totals (LAU 2024 -> NUTS 2024), and the country total = sum
    of all municipalities, within MAX_NOISE persons (the mother-tongue municipal totals add up to 3 less than the
    country)."""
    sums: dict[str, float] = defaultdict(float)
    for code, (rid, lvl, _) in terr.items():
        if lvl == "LAU":
            sums[lau_nuts[rid]] += data[code][TOTAL][0]
    for code, (rid, lvl, _) in terr.items():
        if lvl == "NUTS3" and abs(data[code][TOTAL][0] - sums[rid]) > MAX_NOISE:
            raise ValueError(f"{flow} {rid}: total {data[code][TOTAL][0]} != municipalities {sums[rid]}")
        if lvl == "NUTS0" and abs(data[code][TOTAL][0] - sum(sums.values())) > MAX_NOISE:
            raise ValueError(f"{flow}: country total != municipalities")


def catalog() -> pd.DataFrame:
    return pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str,
                                  keep_default_na=False) for v in ("NUTS2024", "LAU2024")])


def lau_to_nuts3() -> dict[str, str]:
    t = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    t = t[t["lau_id"].str.startswith("LT_")]
    return dict(zip(t["lau_id"], t["nuts3"]))


def transform() -> tuple[pd.DataFrame, dict, dict]:
    reg = catalog()
    lau_nuts = lau_to_nuts3()
    labels: dict = {}
    rows, report, country_totals = [], {}, {}
    for flow, (dsd, layer, variable, cat, _, scope) in TABLES.items():
        cls = codelists(RAW / f"{dsd}.structure.xml")
        names = cls[cat]
        data = cells(flow)
        terr = territories(cls[TERR], reg, lau_nuts) if TERR in cls else {COUNTRY: ("LT", "NUTS0", "NUTS2024")}
        if scope != "country":
            check_counties(flow, data, terr, lau_nuts)
        country_totals[flow] = data[COUNTRY][TOTAL][0]
        n_resid = 0
        for code, (rid, lvl, bv) in terr.items():
            if (scope == "country") != (lvl == "NUTS0") and scope != "all":
                continue
            res = partition(flow, code, data[code])
            if res is None:
                continue
            part, total = res
            for c, value in part:
                if c == schema.NOT_PUBLISHED_CONFIDENTIAL:
                    category = c
                    n_resid += 1
                else:
                    category = names[c]["lt"]
                    labels.setdefault(variable, {})[category] = EN_FIXES.get((cat, c), names[c].get("en") or category)
                if value:
                    rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=int(YEAR), layer=layer,
                                     variable=variable, category=category, value=value, share=value / total,
                                     source_id=SOURCE_ID))
        report[flow] = n_resid
    if len(set(country_totals.values())) != 1:
        raise ValueError(f"country totals differ between tables: {country_totals}")
    covered = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable in {(t[1], t[2]) for t in TABLES.values()}:
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=int(YEAR), layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (layer, variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels, report


def main() -> int:
    df, labels, report = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("confidential residual rows per table:", report)
    print("disclosure-control differences (total - categories): n =", len(noise), "max |d| =",
          max(map(abs, noise), default=0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
