"""Netherlands, CBS StatLine population by nationality and by country of birth at 1 January -> common format.

Reads   data/raw/nederland/cbs_statline/*.json   (download_cbs_netherlands.py)
Writes  data/processed/nederland_cbs_statline.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the municipal population registers. Two variables, as published,
never merged with the Eurostat 2021 census hub (build_dev_geojson.py gives them the "__national" keys, which the
unified modes prefer):
  citizenship_country  nationality (table 85644NED)
  country_of_birth     country of birth (table 85458NED): "Nederland" = persons born in the Netherlands
                       (Geboorteland "Persoon geboren in Nederland"); persons born abroad by their herkomstland, which
                       CBS defines as the person's own country of birth when born abroad.
  country_of_origin    herkomstland of the whole population (table 85458NED, Geboorteland total): the person's own
                       country of birth if born abroad, otherwise the mother's, otherwise the father's; "Nederland" =
                       both born in the Netherlands (or the person and the parents). CBS's official notion of
                       migration origin, second generation included: shown in the Ethnicity mode for the Netherlands
                       only, never merged with the country of birth (QUESTIONS.md Q64 = A).

Categories (rule 3): the leaves of CBS's own hierarchy, checked to add up exactly to the published total in every
region. Each table lists about 50 single countries inside the continental groups it publishes ("Europa (exclusief
Nederland)", "Afrika (exclusief Marokko)", ...; Aruba and Curaçao inside "Nederlandse Cariben"); the people of a group
not in its listed countries are shown as "<group>, overig (niet apart vermeld)" (group total minus its listed
countries, both as published - nothing estimated). The overlapping EU groups and the former countries (Soviet Union,
Yugoslavia, Czechoslovakia: aggregates of listed successor states) are not categories.

Levels: NUTS 0 (the country), LAU (the 342 municipalities of 2026 = LAU 2024 codes NL_GMxxxx) and NUTS 3 / NUTS 2
as exact sums of their municipalities (Eurostat LAU 2024 - NUTS 2024 correspondence; register counts, no rounding,
so a sum is the same figure CBS would publish for that area). Every other region of the NUTS 2024 and LAU 2024
catalogues (other countries included, as the validator requires) gets an explicit 'no data' row.

English labels: CBS's English editions of the national tables (85510ENG, 85384ENG), same codes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "nederland/cbs_statline"
RAW = schema.RAW_DIR / "nederland" / "cbs_statline"
OUT = schema.PROCESSED_DIR / "nederland_cbs_statline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "nederland_cbs_statline.labels_en.json"
LAYER = "culture"
VALUE = "Bevolking_1"
RESIDUAL_NL, RESIDUAL_EN = "{}, overig (niet apart vermeld)", "{}, other (not listed separately)"

# 85644NED Nationaliteit: CategoryGroupID of the leaves, and the group total whose unlisted rest is a residual leaf.
NAT = dict(
    table="85644NED", dim="Nationaliteit", english=("85510ENG", "Nationality"), total="T001059",
    leaf_groups={2, 3, 4, 5, 6, 7, 9},
    residual_of={3: "NAT9272", 5: "NAT9517", 6: "NAT9518", 7: "NAT9519"},
    moved={},
)
# 85458NED Herkomstland for persons born abroad (Geboorteland A051736).
BIRTH = dict(
    table="85458NED", dim="Herkomstland", english=("85384ENG", "CountryOfOrigin"), total="2012605",
    leaf_groups={3, 4, 6, 7, 8, 10},
    residual_of={4: "H007933", 6: "H008860", 7: "H008861", 8: "H008862"},
    # Aruba and Curaçao are listed with the Americas (group 7) but belong to "Nederlandse Cariben" (one of the
    # five large groups), which they are subtracted from instead (checked: the Americas group total excludes them).
    moved={"H008544": "H007119", "H008586": "H007119"},
)
BORN_NL, BORN_ABROAD, BIRTH_TOTAL, ORIGIN_TOTAL = "A051735", "A051736", "T001638", "T001040"


def load(name: str):
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def title(item: dict) -> str:
    t = item["Title"].strip()
    return (item.get("Description") or t).strip() if t.endswith("...") else t


def leaves(spec: dict, values: dict[str, float]) -> dict[str, float]:
    """{CBS code or ('rest', group code): count} for one region; the leaves add up to values[total]."""
    items = load(f"{spec['table']}.{spec['dim']}")
    out = {}
    listed = {g: 0.0 for g in spec["residual_of"].values()}
    for it in items:
        k, g = it["Key"], it["CategoryGroupID"]
        if g not in spec["leaf_groups"]:
            continue
        if k in spec["residual_of"].values():
            continue  # group totals that are also flagged as leaves (none today)
        out[k] = values[k]
        parent = spec["moved"].get(k, spec["residual_of"].get(g))
        if parent is not None:
            listed[parent] = listed.get(parent, 0.0) + values[k]
    for parent, s in listed.items():
        if parent in spec["residual_of"].values():
            out[("rest", parent)] = values[parent] - s
        else:  # a large group with listed parts (Nederlandse Cariben): the group is the leaf, minus its parts
            out[parent] = values[parent] - s
            out[("rest", parent)] = out.pop(parent)
    if any(v < 0 for v in out.values()):
        raise ValueError(f"{spec['table']}: negative leaf {[(k, v) for k, v in out.items() if v < 0]}")
    if abs(sum(out.values()) - values[spec["total"]]) > 0.5:
        raise ValueError(f"{spec['table']}: leaves {sum(out.values())} != total {values[spec['total']]}")
    return out


def names(spec: dict) -> tuple[dict, dict]:
    """(code -> Dutch category name, code -> English label), residual leaves keyed ('rest', group code)."""
    nl = {it["Key"]: title(it) for it in load(f"{spec['table']}.{spec['dim']}")}
    en = {it["Key"]: title(it) for it in load(".".join(spec["english"]))}
    nl_out, en_out = dict(nl), dict(en)
    for parent in set(spec["residual_of"].values()) | set(spec["moved"].values()):
        nl_out[("rest", parent)] = RESIDUAL_NL.format(nl[parent])
        en_out[("rest", parent)] = RESIDUAL_EN.format(en[parent])
    return nl_out, en_out


def municipalities() -> pd.DataFrame:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("NL_")].copy()
    lau["gm"] = lau["lau_id"].str[3:]
    return lau.set_index("gm")


def region_values(rows: list[dict], dim: str, extra: dict | None = None) -> dict[str, dict[str, float]]:
    """{CBS region code: {category code: value}} for the country and the municipalities with data."""
    out: dict[str, dict[str, float]] = {}
    for r in rows:
        if extra and any(r[k].strip() != v for k, v in extra.items()):
            continue
        reg = r["RegioS"].strip()
        if (reg == "NL01" or reg.startswith("GM")) and r[VALUE] is not None:
            out.setdefault(reg, {})[r[dim].strip()] = float(r[VALUE])
    return out


def counts() -> tuple[dict, int]:
    """{variable: {CBS region code: {leaf: count}}}, year."""
    years = set()
    nat_rows, birth_rows = load("85644NED.data"), load("85458NED.data")
    years |= {r["Perioden"][:4] for r in nat_rows} | {r["Perioden"][:4] for r in birth_rows}
    if len(years) != 1:
        raise ValueError(f"periods of different years: {sorted(years)}")
    out = {"citizenship_country": {}, "country_of_birth": {}, "country_of_origin": {}}
    for reg, vals in region_values(nat_rows, "Nationaliteit").items():
        out["citizenship_country"][reg] = leaves(NAT, vals)
    abroad = region_values(birth_rows, "Herkomstland", {"Geboorteland": BORN_ABROAD})
    born_nl = region_values(birth_rows, "Herkomstland", {"Geboorteland": BORN_NL})
    total = region_values(birth_rows, "Herkomstland", {"Geboorteland": BIRTH_TOTAL})
    for reg, vals in abroad.items():
        lv = leaves(BIRTH, vals)
        lv["1012600"] = born_nl[reg][ORIGIN_TOTAL]
        if abs(sum(lv.values()) - total[reg][ORIGIN_TOTAL]) > 0.5:
            raise ValueError(f"{reg}: born in NL + abroad != total")
        out["country_of_birth"][reg] = lv
        origin = leaves(BIRTH, total[reg])
        origin["1012600"] = total[reg]["1012600"]
        if abs(sum(origin.values()) - total[reg][ORIGIN_TOTAL]) > 0.5:
            raise ValueError(f"{reg}: herkomstland leaves != total")
        out["country_of_origin"][reg] = origin
    return out, int(years.pop())


def transform() -> tuple[pd.DataFrame, dict]:
    data, year = counts()
    lau = municipalities()
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    rows, labels = [], {}
    birth_nl, birth_en = names(BIRTH)
    birth_nl["1012600"], birth_en["1012600"] = "Nederland", "The Netherlands"  # born in the Netherlands
    name_of = {"citizenship_country": names(NAT), "country_of_birth": (birth_nl, birth_en),
               "country_of_origin": names(BIRTH)}
    for variable, regs in data.items():
        nl, en = name_of[variable]
        gms = {k: v for k, v in regs.items() if k.startswith("GM")}
        missing = set(lau.index) - set(gms)
        extra = set(gms) - set(lau.index)
        if missing or extra:
            raise ValueError(f"{variable}: municipalities differ from LAU 2024: missing {missing}, extra {extra}")
        frame = pd.DataFrame(gms).T.fillna(0.0)
        if (frame.sum() - pd.Series(regs["NL01"])).abs().max() > 0.5:
            raise ValueError(f"{variable}: municipalities do not add up to the Netherlands")
        n3 = frame.groupby(lau.loc[frame.index, "nuts3"]).sum()
        n2 = n3.groupby(n3.index.str[:4]).sum()
        levels = [("NUTS0", "NUTS2024", {"NL": pd.Series(regs["NL01"])}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                  ("NUTS3", "NUTS2024", dict(n3.iterrows())),
                  ("LAU", "LAU2024", {lau.loc[g, "lau_id"]: s for g, s in frame.iterrows()})]
        labels[variable] = {}
        for level, bv, series in levels:
            for rid, s in series.items():
                tot = s.sum()
                for code, v in s.items():
                    if v <= 0:
                        continue
                    name = nl[code]
                    labels[variable][name] = en[code]
                    rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                     variable=variable, category=name, value=v, share=v / tot, source_id=SOURCE_ID))
            have = set(series)
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
