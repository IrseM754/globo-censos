"""Czech census 2011 open data (ČSÚ, download_czso_census2011_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/cesko/czso_census2011_timeline/{sldb_obyvatelstvo.zip, sldb2011_vou.xls}
Writes  data/processed/cesko_czso_census2011_timeline.csv and the .labels_en.json sidecar

The 2011 file publishes only a SELECTION of the categories, so each variable gets one explicit residual, the
published total minus the published items (a difference of official figures, QUESTIONS.md Q16 = B; it never paints):
  culture/ethnicity  VSE4111 = population; items VSE4121 ... VSE41111 = nationality Czech, Moravian, Silesian,
                     Slovak, German, Polish, Roma, Ukrainian, Vietnamese, not stated (persons who declared that one
                     nationality only, unlike the "celkem" counts of 2021); residual RESIDUAL_ETHNICITY = other
                     nationalities and persons who declared two.
  religion/religion  VSE5111 = population; items VSE5121 (believers not affiliated with a church), the churches
                     VSE5141 ... VSE5181 (members of VSE5131, believers affiliated with a church or religious
                     society, which is not used as such), VSE5191 (no religious belief), VSE51101 (not stated);
                     residual RESIDUAL_RELIGION = the other churches and religious societies and the rest.
  language/mother_tongue  not in the open-data file: Tab. 614 of each kraj's census volume (tab614_<code>.xls), block
                     "1. Muži a ženy celkem", column "Obyvatelstvo celkem", section "Mateřský jazyk": the 26
                     languages and sign language listed under "osoby s jedním mateřským jazykem" ("z toho"), the
                     persons with two mother tongues as ONE category ("osoby se dvěma mateřskými jazyky", as in the
                     2021 census; its "z toho" combinations are not categories) and "nezjištěno"; residual
                     RESIDUAL_LANGUAGE = the single mother tongues not listed (published total of persons with one
                     mother tongue minus the listed languages). Each kraj must add up to its population in the
                     open-data file. There is no national Tab. 614: the country is the sum of the 14 kraje (they
                     cover it exactly; checked against the national population of the open-data file), NUTS 2 as
                     for the other variables.
`category` = the indicator's meaning in ČSÚ's description (sldb2011_vou.xls) without the leading "Obyvatelstvo";
English labels: the ones of the same categories in the 2021 census where the wording is the same, otherwise the
plain English name (ČSÚ publishes no English labels for this file).

Geography: the file is on the territorial structure of 26 March 2011. The country and the kraje (NUTS 3, matched by
name and checked to add up to the country) are used, and the NUTS 2 cohesion regions as sums of their kraje. Kraje whose
boundary changed on 1 January 2016 are left as 'no data' (Act No. 15/2015 Coll.): Středočeský and Plzeňský, when the
Brdy military area (27 inhabitants in this file) was abolished and its land shared among municipalities of both;
Karlovarský and Ústecký (Hradiště area), Jihomoravský and Olomoucký (Březina area), Olomoucký and Moravskoslezský
(Libavá area), whose military areas were reduced and land handed to municipalities across the kraj boundary. NUTS 2
regions containing a changed kraj are 'no data' too (CZ02, CZ03, CZ06, CZ07, CZ08), except Severozápad (CZ04), whose
only change is between its own two kraje, so the sum of both is still exact. Municipalities are not used (no 2011 municipal boundaries to
check the many changes since 2011 against). Every other region of the levels used gets 'no data'.
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cesko/czso_census2011_timeline"
RAW = schema.RAW_DIR / "cesko" / "czso_census2011_timeline"
OUT = schema.PROCESSED_DIR / "cesko_czso_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "cesko_czso_census2011_timeline.labels_en.json"
YEAR = 2011
RESIDUAL_ETHNICITY = "Not published (other or two nationalities)"
RESIDUAL_RELIGION = "Not published (other churches and religious societies, other)"
RESIDUAL_LANGUAGE = "Not published (other single mother tongues)"
ONE_TONGUE, TWO_TONGUES, TONGUE_NOT_STATED = ("osoby s jedním mateřským jazykem",
                                              "osoby se dvěma mateřskými jazyky", "nezjištěno")
LANGUAGES_EN = {
    "český": "Czech", "moravský": "Moravian", "slovenský": "Slovak", "polský": "Polish", "německý": "German",
    "romský": "Romani", "anglický": "English", "arabský": "Arabic", "běloruský": "Belarusian",
    "bosenský": "Bosnian", "bulharský": "Bulgarian", "čínský": "Chinese", "francouzský": "French",
    "chorvatský": "Croatian", "italský": "Italian", "maďarský": "Hungarian", "moldavský": "Moldovan",
    "mongolský": "Mongolian", "rumunský": "Romanian", "rusínský": "Ruthenian", "ruský": "Russian",
    "řecký": "Greek", "srbský": "Serbian", "španělský": "Spanish", "ukrajinský": "Ukrainian",
    "vietnamský": "Vietnamese", "znaková řeč": "Sign language",
    TWO_TONGUES: "Persons with two mother tongues", TONGUE_NOT_STATED: "Not stated",
    RESIDUAL_LANGUAGE: RESIDUAL_LANGUAGE,
}
# layer, variable, total column, item columns, residual, {item: English}
VARIABLES = [
    ("culture", "ethnicity", "vse4111",
     {"vse4121": "Czech", "vse4131": "Moravian", "vse4141": "Silesian", "vse4151": "Slovak", "vse4161": "German",
      "vse4171": "Polish", "vse4181": "Roma", "vse4191": "Ukrainian", "vse41101": "Vietnamese",
      "vse41111": "Not stated"}, RESIDUAL_ETHNICITY),
    ("religion", "religion", "vse5111",
     {"vse5121": "Believers – not affiliated with any church or religious society",
      "vse5141": "Roman Catholic Church", "vse5151": "Czechoslovak Hussite Church",
      "vse5161": "Evangelical Church of Czech Brethren", "vse5171": "Jehovah's Witnesses",
      "vse5181": "Orthodox Church in the Czech Lands", "vse5191": "No religious belief", "vse51101": "Not stated"},
     RESIDUAL_RELIGION),
]
CHURCHES_OF = ("vse5131", ["vse5141", "vse5151", "vse5161", "vse5171", "vse5181"])
CHANGED_NUTS3 = {"CZ020", "CZ032",          # Středočeský, Plzeňský: Brdy military area abolished 2016
                 "CZ041", "CZ042",          # Karlovarský, Ústecký: Hradiště military area reduced 2016
                 "CZ064", "CZ071", "CZ080"}  # Jihomoravský, Olomoucký, Moravskoslezský: Březina, Libavá reduced 2016
INTERNAL_NUTS2 = {"CZ04"}                   # changes only between its own kraje: the sum is still exact
NUTS3_TO_NUTS2 = lambda r: r[:4]            # noqa: E731


def read() -> pd.DataFrame:
    raw = zipfile.ZipFile(RAW / "sldb_obyvatelstvo.zip").read("SLDB_OBYVATELSTVO.CSV")
    return pd.read_csv(io.BytesIO(raw), encoding="cp1250", dtype={"uzcis": str, "uzkod": str})


def labels() -> dict[str, str]:
    """{indicator column: meaning without the leading 'Obyvatelstvo'} from ČSÚ's description."""
    x = pd.read_excel(RAW / "sldb2011_vou.xls", sheet_name="Obyvatelstvo", header=None)
    return {str(c).lower(): re.sub(r"^Obyvatelstvo\s*[-–]?\s*", "", str(m).strip()).strip()
            for c, m in zip(x[0], x[1]) if str(c).upper().startswith("VSE")}


def mother_tongue(code: str) -> tuple[int, dict[str, int]]:
    """(population, {category: count}) of one kraj from the first block (both sexes) of its Tab. 614."""
    import xlrd
    sh = xlrd.open_workbook(RAW / f"tab614_{code}.xls").sheet_by_index(0)
    lab = [" ".join(str(sh.cell_value(r, 1)).split()) for r in range(sh.nrows)]
    if "Muži a ženy celkem" not in lab[2] or lab[5:6] == [] or "Obyvatelstvo" not in str(sh.cell_value(5, 2)):
        raise ValueError(f"Tab. 614 {code}: unexpected layout")

    def count(r: int) -> int:
        v = sh.cell_value(r, 2)
        if isinstance(v, str) and v.strip() == "-":
            return 0
        if not isinstance(v, float) or v != int(v) or v < 0:
            raise ValueError(f"Tab. 614 {code}, row {r}: not a count: {v!r}")
        return int(v)

    start, end = lab.index("Mateřský jazyk"), lab.index("Náboženská víra")
    one, two, unknown = (lab.index(x, start, end) for x in (ONE_TONGUE, TWO_TONGUES, TONGUE_NOT_STATED))
    if not (one < two < unknown) or lab[one + 1].replace(" ", "") != "ztoho:":
        raise ValueError(f"Tab. 614 {code}: unexpected mother tongue section")
    items = {lab[r]: count(r) for r in range(one + 2, two)}
    unknown_languages = sorted(set(items) - set(LANGUAGES_EN))
    if unknown_languages or len(items) != two - one - 2:
        raise ValueError(f"Tab. 614 {code}: languages {unknown_languages}")
    rest = count(one) - sum(items.values())
    if rest < 0:
        raise ValueError(f"Tab. 614 {code}: listed languages exceed the persons with one mother tongue")
    items |= {RESIDUAL_LANGUAGE: rest, TWO_TONGUES: count(two), TONGUE_NOT_STATED: count(unknown)}
    total = count(lab.index("Obyvatelstvo celkem"))
    if sum(items.values()) != total:
        raise ValueError(f"Tab. 614 {code}: mother tongue adds up to {sum(items.values())}, population {total}")
    return total, items


def transform() -> tuple[pd.DataFrame, dict]:
    df = read()
    lab = labels()
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cz = reg[reg["region_id"].str.startswith("CZ")]
    nuts3_by_name = {n: r for lv, n, r in zip(cz["level"], cz["name"], cz["region_id"]) if lv == "NUTS3"}
    country = df[df["uzcis"] == "97"]
    kraje = df[df["uzcis"] == "100"]
    if len(country) != 1 or len(kraje) != 14:
        raise ValueError(f"{len(country)} country rows, {len(kraje)} kraje")
    missing = sorted(set(kraje["nazev"]) - set(nuts3_by_name))
    if missing:
        raise ValueError(f"kraje without a NUTS 3 region of that name: {missing}")
    brdy = df[(df["uzcis"] == "43") & (df["nazev"] == "Brdy")]
    if len(brdy) != 1:
        raise ValueError("Brdy military area not found")

    units = {"CZ": ("NUTS0", country.iloc[0])}
    for _, r in kraje.iterrows():
        rid = nuts3_by_name[r["nazev"]]
        if rid not in CHANGED_NUTS3:
            units[rid] = ("NUTS3", r)
    rows, out_labels = [], {}
    for layer, variable, total_col, items, residual in VARIABLES:
        out_labels[variable] = {lab[c]: en for c, en in items.items()} | {residual: residual}
        cols = [total_col, *items] + ([CHURCHES_OF[0]] if variable == "religion" else [])
        if int(kraje[total_col].sum()) != int(country.iloc[0][total_col]):
            raise ValueError(f"{variable}: kraje do not add up to the country")
        values = {rid: {c: int(r[c]) for c in cols} for rid, (_, r) in units.items()}
        # NUTS 2 = sums of their (unchanged) kraje
        for _, r in kraje.iterrows():
            n2 = NUTS3_TO_NUTS2(nuts3_by_name[r["nazev"]])
            if n2 in INTERNAL_NUTS2 or not any(NUTS3_TO_NUTS2(x) == n2 for x in CHANGED_NUTS3):
                acc = values.setdefault(n2, {c: 0 for c in cols})
                for c in cols:
                    acc[c] += int(r[c])
        for rid, v in values.items():
            level = "NUTS0" if rid == "CZ" else "NUTS2" if len(rid) == 4 else "NUTS3"
            total = v[total_col]
            cats = {lab[c]: v[c] for c in items}
            if variable == "religion" and sum(v[c] for c in CHURCHES_OF[1]) > v[CHURCHES_OF[0]]:
                raise ValueError(f"{rid}: listed churches exceed the affiliated believers")
            rest = total - sum(cats.values())
            if rest < 0:
                raise ValueError(f"{variable} {rid}: items {sum(cats.values())} exceed total {total}")
            cats[residual] = rest
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=c, value=n, share=n / total, source_id=SOURCE_ID)
                     for c, n in cats.items() if n]
        cz_rest = values["CZ"][total_col] - sum(values["CZ"][c] for c in items)
        print(variable, len(values), "regions; residual share in CZ", round(cz_rest / values["CZ"][total_col], 4))
    # mother tongue (Tab. 614 by kraj)
    tongues: dict[str, dict[str, int]] = {}
    for _, r in kraje.iterrows():
        rid = nuts3_by_name[r["nazev"]]
        total, items = mother_tongue(rid)
        if total != int(r["vse4111"]):
            raise ValueError(f"Tab. 614 {rid}: population {total}, open data {int(r['vse4111'])}")
        acc = tongues.setdefault("CZ", {})                    # the country: all 14 kraje
        n2 = NUTS3_TO_NUTS2(rid)
        targets = [acc] + ([tongues.setdefault(n2, {})] if n2 in INTERNAL_NUTS2
                           or not any(NUTS3_TO_NUTS2(x) == n2 for x in CHANGED_NUTS3) else [])
        if rid not in CHANGED_NUTS3:
            targets.append(tongues.setdefault(rid, {}))
        for target in targets:
            for c, n in items.items():
                target[c] = target.get(c, 0) + n
    if sum(tongues["CZ"].values()) != int(country.iloc[0]["vse4111"]):
        raise ValueError("Tab. 614: the kraje do not add up to the national population")
    for rid, cats in tongues.items():
        level = "NUTS0" if rid == "CZ" else "NUTS2" if len(rid) == 4 else "NUTS3"
        total = sum(cats.values())
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer="language",
                      variable="mother_tongue", category=c, value=n, share=n / total, source_id=SOURCE_ID)
                 for c, n in cats.items() if n]
    out_labels["mother_tongue"] = dict(LANGUAGES_EN)
    print("mother_tongue", len(tongues), "regions; residual share in CZ",
          round(tongues["CZ"][RESIDUAL_LANGUAGE] / sum(tongues["CZ"].values()), 5))
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, *_ in [*VARIABLES, ("language", "mother_tongue")]
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), out_labels


def main() -> int:
    df, lab = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(lab, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
