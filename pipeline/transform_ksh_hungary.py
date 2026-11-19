"""Hungarian census 2022 settlement data (KSH census database, dataflow WBS003) -> common format.

Files: see data/raw/magyarorszag/ksh_census2022/SOURCE.md.
  WBS003_VALLAS_V1  religion                                    -> religion/religion
  WBS003_EG         nationality (nemzetiség, ethnic group)      -> culture/ethnicity
  WBS003_MT         mother tongue                               -> language/mother_tongue
  WBS003_FMF        language spoken with family members/friends -> language/language_at_home
The group code (VALLAS_V1, EG, MT, FMF) is the total population and is never suppressed.

Religion is one answer per person: the published categories (Katolikus split into római katolikus and
görögkatolikus, plus the other groups) add up exactly to the total (checked where nothing is suppressed).
Catholics not itemized as Roman or Greek Catholic (Katolikus minus both) go to the derived category
"Other Catholic (not itemized)" (it paints like Catholics; QUESTIONS.md Q24). Suppressed cells (OBS_STATUS
"Q", values of 1-2 persons and secondary suppression) go to the residual "Not published (confidential)" = total minus the published categories
(QUESTIONS.md Q16 = B); when a Catholic subtotal involved is suppressed, the unitemized Catholics are part of
that confidential residual.

Nationality, mother tongue and language with family/friends allow up to two answers per person, so the
items add up to more than the population: share = answers / sum of the published answers (as for Poland and
Czechia). Leaves: every item except the subtotals *_D (domestic nationalities) and, in MT/FMF, *_GI (= Romani
or Boyash, itemized as *_GIR and *_GIB). Every person gives at least one answer ("Nem válaszolt…" = no answer
is an item), so where the published answers fall short of the population because of suppressed cells, the
shortfall (a lower bound of the suppressed answers) is the residual "Not published (confidential)".

`category` = Hungarian label as published; the English label published in the same SDMX structure goes to the
.labels_en.json sidecar read by build_categories.py.

Geography (codes of CL_TERUL_GEO5, checked against the catalogues):
  HU                         -> NUTS0 HU
  HU11 ... HU33              -> NUTS2 (same code; name checked without " régió")
  HU110 ... HU333            -> NUTS3 (same code; name checked without " vármegye")
  5-digit settlement code    -> LAU 2024 `HU_<code>` (name checked; its NUTS3 must be the KSH parent county)
  HU110 (Budapest)           -> also LAU HU_13578 (GISCO: Budapest as one LAU). KSH code 13578 is NOT the city
                                but "Budapest kerületre nem bontható adatai" (Budapest data not attributable to a
                                district) and is not used; the 23 Budapest districts and the 3-digit districts
                                (járás) have no geometry in the catalogues and are not written.
Totals of every level are checked to add up to the country. Regions without data get 'no data'.

Writes data/processed/magyarorszag_ksh_census2022.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_census2022"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_census2022"
OUT = schema.PROCESSED_DIR / "magyarorszag_ksh_census2022.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "magyarorszag_ksh_census2022.labels_en.json"
YEAR = 2022
GROUPS = {"VALLAS_V1": ("religion", "religion"),
          "EG": ("culture", "ethnicity"),
          "MT": ("language", "mother_tongue"),
          "FMF": ("language", "language_at_home")}
OTHER_CATHOLIC = "Other Catholic (not itemized)"   # derived: Katolikus minus római and görögkatolikus (Q24)
BUDAPEST_LAU = "HU_13578"
BUDAPEST_UNALLOCATED = "13578"
EMPTY_CODES = {"999", BUDAPEST_UNALLOCATED}   # "Budapest data not disaggregated by district": no observations
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def structure() -> tuple[dict, dict]:
    d = json.loads((RAW / "structure_WBS003.json").read_text(encoding="utf-8"))["data"]
    cl = {c["id"]: c["codes"] for c in d["codelists"]}
    geo = {c["id"]: (c["names"]["hu"], c.get("parent")) for c in cl["CL_TERUL_GEO5"]}
    items = {c["id"]: (c["names"]["hu"], c["names"]["en"], c.get("parent")) for c in cl["CL_TEL_SZ_ADAT"]}
    return geo, items


def load(group: str) -> dict[str, dict[str, int | None]]:
    obs = json.loads((RAW / f"WBS003_{group}.json").read_text(encoding="utf-8"))
    out: dict[str, dict[str, int | None]] = {}
    for o in obs:
        if o["TIME_PERIOD"] != "2022":
            raise ValueError(f"{group}: unexpected period {o}")
        if o["OBS_VALUE"] is None:
            if o["OBS_STATUS"] != "Q":
                raise ValueError(f"{group}: missing value without suppression flag {o}")
            val = None
        else:
            val = int(o["OBS_VALUE"])
        out.setdefault(o["TERUL_GEO5"], {})[o["TEL_SZ_ADAT"]] = val
    return out


def leaves(group: str, items: dict) -> list[str]:
    if group == "VALLAS_V1":
        return ["RE_RC", "RE_GC", "RE_CA", "RE_LU", "RE_OC", "RE_CD", "RE_J", "RE_OCD", "RE_NOT", "RE_NA"]
    members = [k for k, (_, _, p) in items.items() if p == group or items.get(p, ("", "", ""))[2] == group]
    drop = {f"{group}_D"} | ({f"{group}_GI"} if group != "EG" else set())
    return [k for k in members if k not in drop]


def catalog() -> tuple[dict, dict, pd.DataFrame]:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    names = {(bv, r): n for bv, r, n in zip(reg["boundary_version"], reg["region_id"], reg["name"])}
    return names, dict(zip(corr.iloc[:, 0], corr.iloc[:, 1])), reg


def county_of(code: str, geo: dict) -> str:
    while code and not (len(code) == 5 and code.startswith("HU")):
        code = geo[code][1]
    return code


def targets(code: str, geo: dict, names: dict, lau_to_nuts3: dict) -> list[tuple[str, str, str]]:
    name = geo[code][0]
    if code == "HU":
        return [("HU", "NUTS0", "NUTS2024")]
    if code.startswith("HU"):
        level = {4: "NUTS2", 5: "NUTS3"}[len(code)]
        short = name.removesuffix(" régió").removesuffix(" vármegye")
        if names.get(("NUTS2024", code)) != short:
            raise ValueError(f"{code} {name!r} != NUTS {names.get(('NUTS2024', code))!r}")
        out = [(code, level, "NUTS2024")]
        if code == "HU110":
            if names.get(("LAU2024", BUDAPEST_LAU)) != "Budapest":
                raise ValueError("LAU HU_13578 is not Budapest")
            out.append((BUDAPEST_LAU, "LAU", "LAU2024"))
        return out
    if len(code) == 5 and code.isdigit() and code != BUDAPEST_UNALLOCATED:
        rid = f"HU_{code}"
        if rid not in lau_to_nuts3:      # Budapest districts: no LAU geometry
            if not name.startswith("Budapest ") or county_of(code, geo) != "HU110":
                raise ValueError(f"settlement {code} {name!r} not in LAU 2024")
            return []
        if names.get(("LAU2024", rid)) != name:
            raise ValueError(f"settlement {code} {name!r} != LAU {names.get(('LAU2024', rid))!r}")
        if lau_to_nuts3[rid] != county_of(code, geo):
            raise ValueError(f"settlement {code}: LAU in {lau_to_nuts3[rid]}, KSH in {county_of(code, geo)}")
        return [(rid, "LAU", "LAU2024")]
    return []                            # districts (járás) and Budapest's unallocated data


def region_values(group: str, x: dict, leaf: list[str], labels: dict) -> dict[str, int]:
    """Published categories (Hungarian labels) plus explicit residuals, for one territory."""
    total = x[group]
    if total is None or total < 0:
        raise ValueError(f"{group}: total missing")
    vals = {labels[k]: x[k] for k in leaf if x.get(k) is not None}
    published = sum(vals.values())
    if group == "VALLAS_V1":
        cath, rc, gc = x.get("RE_C"), x.get("RE_RC"), x.get("RE_GC")
        if cath is not None and rc is not None and gc is not None:
            if cath < rc + gc:
                raise ValueError(f"Catholic {cath} < Roman {rc} + Greek {gc}")
            vals[OTHER_CATHOLIC] = cath - rc - gc
            published += cath - rc - gc
        suppressed = any(x.get(k) is None for k in leaf + ["RE_C"])
        if not suppressed and published != total:
            raise ValueError(f"religion partition {published} != total {total}")
        if published > total:
            raise ValueError(f"religion: published {published} > total {total}")
        vals[schema.NOT_PUBLISHED_CONFIDENTIAL] = total - published
    else:
        if all(x.get(k) is not None for k in leaf) and published < total:
            raise ValueError(f"{group}: answers {published} < population {total} without suppression")
        vals[schema.NOT_PUBLISHED_CONFIDENTIAL] = max(0, total - published)
    return {c: v for c, v in vals.items() if v}


def transform() -> tuple[pd.DataFrame, dict]:
    geo, items = structure()
    names, lau_to_nuts3, reg = catalog()
    rows, labels_en = [], {}
    for group, (layer, variable) in GROUPS.items():
        data = load(group)
        leaf = leaves(group, items)
        labels = {k: items[k][0] for k in leaf}
        if len(set(labels.values())) != len(labels):
            raise ValueError(f"{group}: duplicated label")
        labels_en[variable] = {items[k][0]: items[k][1].strip() for k in leaf}
        labels_en[variable][schema.NOT_PUBLISHED_CONFIDENTIAL] = schema.NOT_PUBLISHED_CONFIDENTIAL
        if group == "VALLAS_V1":
            labels_en[variable][OTHER_CATHOLIC] = OTHER_CATHOLIC
        if missing := set(geo) - set(data) - EMPTY_CODES:
            raise ValueError(f"{group}: territories without data {sorted(missing)[:5]}")
        # every level's totals add up to the country
        tot = {g: x[group] for g, x in data.items()}
        for lvl, codes in {"NUTS2": [g for g in geo if g.startswith("HU") and len(g) == 4],
                           "NUTS3": [g for g in geo if g.startswith("HU") and len(g) == 5],
                           "settlements": [g for g in geo if g.isdigit() and len(g) == 5]}.items():
            if sum(tot.get(g, 0) for g in codes) != tot["HU"]:
                raise ValueError(f"{group}: {lvl} totals do not add up to the country")
        for code, x in data.items():
            tg = targets(code, geo, names, lau_to_nuts3)
            if not tg:
                continue
            try:
                vals = region_values(group, x, leaf, labels)
            except ValueError as e:
                raise ValueError(f"{group} {code}: {e}") from None
            denom = sum(vals.values())
            for rid, lvl, bv in tg:
                rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=c, value=v, share=v / denom, source_id=SOURCE_ID)
                         for c, v in vals.items()]
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable in GROUPS.values():
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    res = d[d["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print("confidential residual: regions", res.groupby("variable")["region_id"].nunique().to_dict(),
          "max share", res.groupby("variable")["share"].max().round(3).to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
