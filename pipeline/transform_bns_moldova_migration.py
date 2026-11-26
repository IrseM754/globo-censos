"""Moldova, 2024 census: country of birth and citizenship of the whole enumerated territory -> common format.

Reads   data/raw/moldova/bns_rpl2024_migration/*.xlsx   (download_bns_moldova_migration.py, English edition)
Writes  data/processed/moldova_bns_rpl2024_migration.csv and the .labels_en.json sidecar

The annex gives these variables for the whole enumerated territory only, so they go to region "MD" at level NUTS0 on
the MDADM2024 polygon (the enumerated units; transform_boundaries_moldova_raions.py), with Bender and the Left Bank as
'no data' (not enumerated). The raion data of the census (ethnicity, languages, religion) stay on MDRAI2020.

country_of_birth: the three "born in the country" columns of sheet 3.1 (by the parents' place of birth) and its
  "Not declared" column, as published, with its "born in other countries" column replaced by the countries of birth
  of sheet 3.5 (ten countries + "Alte"), which add up to it (checked).
citizenship_country: "Republic of Moldova" and "Republic of Moldova and another country" (sheet 3.1), with "of another
  country" replaced by the countries of citizenship of sheet 3.8 (nine + "Other countries", stateless persons
  included), which add up to it (checked).
Both add up to the published total. Categories as printed (rule 3: some country names are Romanian, e.g. "Ucraina");
English names in EN for display. build_dev_geojson.py gives the variables the "__national" keys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "moldova/bns_rpl2024_migration"
RAW = schema.RAW_DIR / "moldova" / "bns_rpl2024_migration"
OUT = schema.PROCESSED_DIR / "moldova_bns_rpl2024_migration.csv"
LABELS_OUT = schema.PROCESSED_DIR / "moldova_bns_rpl2024_migration.labels_en.json"
YEAR, LEVEL, BOUNDARY_VERSION, REGION = 2024, "NUTS0", "MDADM2024", "MD"
NOT_ENUMERATED = ["MD-BD", "MD-SN"]
BORN_HERE = ["born in the country with both parents also born in the country",
             "born in the country with one parent born in another country",
             "born in the country with both parents born in another country"]
BORN_ABROAD, NOT_DECLARED = "born in other countries", "Not declared"
CITIZENSHIP_ROWS = ["Republic of Moldova", "Republic of Moldova and another country"]
FOREIGN_ROW = "of another country"
EN = {"Ucraina": "Ukraine", "Rusia": "Russia", "Kazahstan": "Kazakhstan", "Belarus": "Belarus", "Italia": "Italy",
      "România": "Romania", "Germania": "Germany", "Azerbaidjan": "Azerbaijan", "Azerbaijan": "Azerbaijan",
      "Marea Britanie": "United Kingdom", "Franţa": "France", "Alte": "Other countries", "India": "India",
      "Turcia": "Türkiye", "Israel": "Israel", "SUA": "United States", "Other countries": "Other countries",
      "Republic of Moldova": "Republic of Moldova",
      "Republic of Moldova and another country": "Republic of Moldova and another country",
      "Not declared": "Not declared", **{c: c for c in BORN_HERE}}


def clean(v) -> str:
    """Header text without footnote digits."""
    return str(v).strip().rstrip("0123456789 ").strip()


def sheet(wb, name: str) -> list[tuple]:
    return list(wb[name].iter_rows(values_only=True))


def table_31(rows) -> tuple[float, dict[str, float], dict[str, float]]:
    (h,) = [i for i, r in enumerate(rows) if r[1] == "Total" and r[2] == "of which, by country of birth:"]
    cols = [clean(c) for c in rows[h + 1]]
    idx = {c: cols.index(c) for c in [*BORN_HERE, BORN_ABROAD, NOT_DECLARED]}
    (t,) = [r for r in rows[h + 2:] if r[0] == "Total"]
    total = float(t[1])
    birth = {c: float(t[i]) for c, i in idx.items()}
    (s,) = [i for i, r in enumerate(rows) if r[0] == "of the total, by citizenship:"]
    cit = {clean(r[0]): float(r[1]) for r in rows[s + 1:s + 4]}
    if set(cit) != {*CITIZENSHIP_ROWS, FOREIGN_ROW}:
        raise ValueError(f"3.1 citizenship rows: {list(cit)}")
    for name, d in (("birth", birth), ("citizenship", cit)):
        if abs(sum(d.values()) - total) > 0.5:
            raise ValueError(f"3.1 {name} does not add up to the total")
    return total, birth, cit


def table_35(rows) -> dict[str, float]:
    (h,) = [i for i, r in enumerate(rows) if r[0] == "Country of birth"]
    out = {}
    for r in rows[h + 2:]:
        if r[0] is None or not isinstance(r[1], (int, float)):
            break
        out[str(r[0]).strip()] = float(r[1])
    total = out.pop("Total")
    if abs(sum(out.values()) - total) > 0.5:
        raise ValueError("3.5 countries do not add up to the total")
    return out


def table_38(rows) -> dict[str, float]:
    (h,) = [i for i, r in enumerate(rows) if r[0] == "Reason for being in the Republic of Moldova"]
    names = rows[h + 1]
    (t,) = [r for r in rows[h + 2:] if r[0] == "Total"]
    out = {str(n).strip(): float(v) for n, v in zip(names[2:], t[2:]) if n}
    if abs(sum(out.values()) - float(t[1])) > 0.5:
        raise ValueError("3.8 countries do not add up to the total")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    (path,) = RAW.glob("*.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    total, birth, cit = table_31(sheet(wb, "3.1"))
    abroad, foreign = table_35(sheet(wb, "3.5")), table_38(sheet(wb, "3.8"))
    wb.close()
    if abs(sum(abroad.values()) - birth[BORN_ABROAD]) > 0.5 or abs(sum(foreign.values()) - cit[FOREIGN_ROW]) > 0.5:
        raise ValueError("the country breakdowns do not add up to sheet 3.1")
    variables = {
        "country_of_birth": {**{c: birth[c] for c in BORN_HERE}, **abroad, NOT_DECLARED: birth[NOT_DECLARED]},
        "citizenship_country": {**{c: cit[c] for c in CITIZENSHIP_ROWS}, **foreign},
    }
    rows = []
    for var, d in variables.items():
        if abs(sum(d.values()) - total) > 0.5:
            raise ValueError(f"{var} does not add up to the total")
        rows += [dict(region_id=REGION, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                      variable=var, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                 for c, v in d.items() if v > 0]
        rows += [dict(region_id=r, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                      variable=var, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for r in NOT_ENUMERATED]
    missing = sorted({c for d in variables.values() for c in d} - set(EN))
    if missing:
        raise ValueError(f"no English name for {missing}: add them to EN")
    labels = {var: {c: EN[c] for c in d} for var, d in variables.items()}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var, g in d.groupby("variable"):
        print(var, len(g), "categories;", g.nlargest(4, "share")[["category", "share"]].round(3).values.tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
