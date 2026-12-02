"""Serbian 2011 census (SORS dissemination database; download_rzs_serbia_census2011_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/srbija/rzs_census2011_timeline/{ethnicity,mother_tongue,religion,country_of_birth_citizenship}.json
Writes  data/processed/srbija_rzs_census2011_timeline.csv and the .labels_en.json sidecar

  3102010403 ethnicity (sex and age Total)        -> culture/ethnicity
  3102010401 mother tongue (sex Total)            -> language/mother_tongue
  3102010402 religion (sex Total)                 -> religion/religion
  3102010903 country of birth x citizenship       -> culture/place_of_birth (citizenship Total),
                                                     culture/citizenship (country of birth Total)
Same variables and levels as the 2022 census (transform_rzs_serbia.py): the Republic (NUTS0 RS), the four regions
(NUTS2) and the 25 areas (NUTS3), by their NSTJ code, which is the NUTS 2024 code (names checked); the two NUTS 1
parts are not used. Religion: the subtotal "Свега хришћанска" (Christian, all) is not a category; it is larger than its four
published parts (orthodox, catholic, protestant, other Christian), and the difference is the residual "Not
published (rest of «Christian, all»)" (Q16 = B). `category` = the
label as published (Serbian Cyrillic). Every partition must add up exactly to the published Total, and the areas
to their region and to the country (checked); share = value / Total. The census was not conducted in Kosovo and
Metohija (outside Serbia's NUTS 2024 regions). English labels: those of the 2022 census for the same wording,
otherwise ENGLISH below (translations of the published labels). The other NUTS 2024 regions of the same levels get
'no data' for 2011.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_rzs_serbia import norm  # noqa: E402

SOURCE_ID = "srbija/rzs_census2011_timeline"
RAW = schema.RAW_DIR / "srbija" / "rzs_census2011_timeline"
OUT = schema.PROCESSED_DIR / "srbija_rzs_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "srbija_rzs_census2011_timeline.labels_en.json"
YEAR = 2011
LEVELS = ("NUTS0", "NUTS2", "NUTS3")
TOTAL = "Укупно"
TERRITORY = "Територија - НСТЈ"
# subtotal: (its published parts, residual name for subtotal minus parts; Q16 = B)
SUBTOTALS = {"Свега хришћанска": (("Православна", "Католичка", "Протестантска", "Остале хришћанске"),
                                  "Not published (rest of «Christian, all»)")}
# variable: (layer, file, category field, {field: code or label that must hold})
VARIABLES = {
    "ethnicity": ("culture", "ethnicity.json", "Националност", {}),
    "mother_tongue": ("language", "mother_tongue.json", "Матерњи језик", {}),
    "religion": ("religion", "religion.json", "Вероисповест", {}),
    "place_of_birth": ("culture", "country_of_birth_citizenship.json", "Врста податка", {"Држављанство": TOTAL}),
    "citizenship": ("culture", "country_of_birth_citizenship.json", "Држављанство", {"Врста податка": "1"}),
}
CODE_LISTS = {"Врста податка": "agg-6"}   # fields whose records carry only the code
ENGLISH = {   # 2011 wordings not in the 2022 tables
    "ethnicity": {"Не желе да се изјасне": "Do not wish to declare",
                  "Изјаснили се у смислу регионалне припадности": "Declared in terms of regional affiliation"},
    "mother_tongue": {"Није се изјаснио": "Did not declare"},
    "religion": {"Православна": "Orthodox", "Католичка": "Catholic", "Протестантска": "Protestant",
                 "Остале хришћанске": "Other Christian"},
    "place_of_birth": {
        "Рођени у бившим републикама СФРЈ пре проглашења самосталности":
            "Born in the former SFRY republics, before the declaration of independence",
        "Рођени у бившим републикама СФРЈ након проглашења самосталности":
            "Born in the former SFRY republics, after the declaration of independence"},
    "citizenship": {"Републике Србије": "Citizenship of the Republic of Serbia",
                    "Републике Србије и друге државе": "Citizenship of the Republic of Serbia and another country",
                    "Друге државе": "Citizenship of another country"},
}


def label(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(s)).split())


def table(variable: str) -> dict[str, dict[str, int]]:
    """{NSTJ code: {category: value}} including the Total, for the variable's slice."""
    _, fname, field, fixed = VARIABLES[variable]
    raw = json.loads((RAW / fname).read_text(encoding="utf-8"))
    names = raw["labels"].get(CODE_LISTS.get(field, ""), {})
    out: dict[str, dict[str, int]] = {}
    for r in raw["records"]:
        if any(str(r[k]).strip() != v for k, v in fixed.items()):
            continue
        cat = label(names.get(str(r[field]), r[field]))
        v = str(r["Vrednost"]).strip()
        if not v.isdigit():
            raise ValueError(f"{variable}: value {v!r} for {r[TERRITORY]} / {cat}")
        d = out.setdefault(r[TERRITORY].strip(), {})
        if cat in d:
            raise ValueError(f"{variable}: duplicate {r[TERRITORY]} / {cat}")
        d[cat] = int(v)
    for d in out.values():
        for sub, (parts, residual) in SUBTOTALS.items():
            if sub in d:
                rest = d.pop(sub) - sum(d[p] for p in parts)
                if rest < 0:
                    raise ValueError(f"{variable}: {sub} smaller than its parts")
                d[residual] = rest
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rs = reg[reg["region_id"].str.startswith("RS") & reg["level"].isin(LEVELS)]
    level_of = dict(zip(rs["region_id"], rs["level"]))
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2022 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("srbija/rzs_census2022") or {}).items()}
    rows, labels_en = [], {}
    for variable, (layer, *_rest) in VARIABLES.items():
        data = table(variable)
        if set(level_of) - set(data):
            raise ValueError(f"{variable}: missing {sorted(set(level_of) - set(data))}")
        cats_seen: list[str] = []
        for rid, d in data.items():
            total = d.pop(TOTAL)
            if sum(d.values()) != total:
                raise ValueError(f"{variable} {rid}: categories {sum(d.values())} vs total {total}")
            d[TOTAL] = total
            cats_seen += [c for c in d if c != TOTAL and c not in cats_seen]
        for parent, n in (("RS", 4), *((r, 5) for r in level_of if len(r) == 4)):   # areas -> regions -> country
            kids = [r for r in level_of if len(r) == n and r.startswith(parent)]
            if sum(data[k][TOTAL] for k in kids) != data[parent][TOTAL]:
                raise ValueError(f"{variable}: {parent} != sum of {kids}")
        for rid, level in level_of.items():
            d = dict(data[rid])
            total = d.pop(TOTAL)
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in d.items() if v]
        labels_en[variable] = {c: (c if c.startswith("Not published") else
                                   en2022.get(variable, {}).get(c) or ENGLISH[variable].get(c) or "") for c in cats_seen}
        print(variable, len(level_of), "regions,", len(cats_seen), "categories")
    published = json.loads((RAW / "ethnicity.json").read_text(encoding="utf-8"))["labels"]["agg-102"]
    for rid, name in zip(rs["region_id"], rs["name"]):
        if rid != "RS" and norm(published[rid]) != norm(name):
            raise ValueError(f"{rid}: NSTJ name {published[rid]!r} vs NUTS name {name!r}")
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, *_r) in VARIABLES.items()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in LEVELS and rid not in level_of]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    missing = {v: [c for c, e in d.items() if not e] for v, d in labels.items()}
    if any(missing.values()):
        raise ValueError(f"categories without an English label: {missing}")
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
