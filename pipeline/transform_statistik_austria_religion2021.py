"""Statistik Austria, population by religion and Bundesland 2021 (download_statistik_austria_religion2021.py) ->
common format: the newest official figure on religion for Austria and its Bundesländer.

Reads   data/raw/osterreich/statistik_austria_religion2021/Religion_2021_Bundesland.ods
Writes  <out-dir>/osterreich_statistik_austria_religion2021.csv and the .labels_en.json sidecar

A sample survey (voluntary additional questions of the Microcensus labour force survey, annual average 2021),
weighted estimates published in thousands with all their decimals. `value` = thousands x 1000 (persons, not
rounded), as for the German Microcensus (transform_destatis_mz.py); `share` = value / "Gesamtbevölkerung".
Rows of the block "absolut in 1 000":
  Gesamtbevölkerung                                  total (not a category)
  Christentum                                        subtotal: checked, not written
    Römisch-katholisch, Evangelisch A.B. und H.B., Orthodox      the three published parts ("selected" churches)
    -> the rest of the subtotal is written as "Not published (rest of «Christentum»)": other Christian churches,
       published only inside the subtotal (never estimated: subtotal minus its published parts)
  Islam
  Andere Religion, Konfession oder Glaubensgemeinschaft
  Keiner Religion, Konfession oder Glaubensgemeinschaft angehörig
Checked: Christentum + Islam + Andere + Keiner = Gesamtbevölkerung (to a person), the nine Bundesländer add up to
Austria in every row, and the block "in Prozent" equals value / total.
`category` = the German label as published. Statistik Austria publishes no English edition of this table: English
labels are the plain translations in ENGLISH.
Regions: Österreich -> NUTS0 AT; the Bundesländer -> NUTS 2 by name (line-break hyphens of the header removed).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "osterreich/statistik_austria_religion2021"
STEM = "osterreich_statistik_austria_religion2021"
RAW = schema.RAW_DIR / "osterreich" / "statistik_austria_religion2021" / "Religion_2021_Bundesland.ods"
BV, YEAR = "NUTS2024", 2021
TITLE = "Bevölkerung 2021 nach ausgewählter Religion bzw. Kirche und Religionsgesellschaft und Bundesland"
TOTAL, CHRISTIAN = "Gesamtbevölkerung", "Christentum"
PARTS = ["Römisch-katholisch", "Evangelisch A.B. und H.B.", "Orthodox"]
OTHERS = ["Islam", "Andere Religion, Konfession oder Glaubensgemeinschaft",
          "Keiner Religion, Konfession oder Glaubensgemeinschaft angehörig"]
REST = "Not published (rest of «Christentum»)"
ABSOLUTE, PERCENT = "absolut in 1 000", "in Prozent"
COUNTRY = "Österreich"
ENGLISH = {
    "Römisch-katholisch": "Roman Catholic", "Evangelisch A.B. und H.B.": "Protestant (Augsburg and Helvetic Confessions)",
    "Orthodox": "Orthodox", "Islam": "Islam", REST: "Not published (other Christian churches)",
    "Andere Religion, Konfession oder Glaubensgemeinschaft": "Other religion, denomination or religious community",
    "Keiner Religion, Konfession oder Glaubensgemeinschaft angehörig":
        "No religion, denomination or religious community",
}
TOLERANCE = 1e-6        # thousands: the published decimals add up exactly, up to floating point


def text(v) -> str:
    return "" if pd.isna(v) else " ".join(str(v).replace("\xa0", " ").split())


def read() -> dict[str, dict[str, float]]:
    """{region name: {row label: thousands}} from the block of absolute figures; the percentages are checked."""
    x = pd.read_excel(RAW, engine="odf", header=None)
    if not text(x.iat[0, 0]).startswith(TITLE) or text(x.iat[2, 1]) != ABSOLUTE:
        raise ValueError(f"unexpected title or unit: {x.iat[0, 0]!r} / {x.iat[2, 1]!r}")
    names = [text(c).replace("-", "") for c in x.iloc[1, 1:]]
    rows = [TOTAL, CHRISTIAN, *PARTS, *OTHERS]
    labels = [text(v) for v in x.iloc[3:3 + len(rows), 0]]
    start = 3 + len(rows)
    percent = [text(v) for v in x.iloc[start + 1:start + len(rows), 0]]
    if labels != rows or text(x.iat[start, 1]) != PERCENT or percent != rows[1:]:
        raise ValueError(f"unexpected rows {labels} / {percent}")
    out = {}
    for j, name in enumerate(names, start=1):
        d = {lab: float(x.iat[3 + i, j]) for i, lab in enumerate(rows)}
        for i, lab in enumerate(rows[1:]):
            if abs(100 * d[lab] / d[TOTAL] - float(x.iat[start + 1 + i, j])) > 1e-6:
                raise ValueError(f"{name}, {lab}: the percentage is not value / total")
        if abs(d[CHRISTIAN] + sum(d[c] for c in OTHERS) - d[TOTAL]) > TOLERANCE or sum(d[p] for p in PARTS) > d[CHRISTIAN]:
            raise ValueError(f"{name}: the religions do not add up to the total")
        out[name] = d
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    data = read()
    nuts = tl.regions(BV)
    at2 = {n.replace("-", ""): r for lv, n, r in zip(nuts["level"], nuts["name"], nuts["region_id"])
           if lv == "NUTS2" and r.startswith("AT")}
    lands = {k: v for k, v in data.items() if k != COUNTRY}
    if COUNTRY not in data or sorted(lands) != sorted(at2):
        raise ValueError(f"regions {sorted(data)} do not match the NUTS 2 regions {sorted(at2)}")
    for lab in data[COUNTRY]:
        if abs(sum(d[lab] for d in lands.values()) - data[COUNTRY][lab]) > TOLERANCE:
            raise ValueError(f"{lab}: the Bundesländer do not add up to Austria")
    rows = []
    for name, d in data.items():
        rid, level = ("AT", "NUTS0") if name == COUNTRY else (at2[name], "NUTS2")
        values = {p: d[p] for p in PARTS} | {REST: d[CHRISTIAN] - sum(d[p] for p in PARTS)} | {c: d[c] for c in OTHERS}
        rows += [dict(region_id=rid, level=level, boundary_version=BV, year=YEAR, layer="religion",
                      variable="religion", category=c, value=v * 1000, share=v / d[TOTAL], source_id=SOURCE_ID)
                 for c, v in values.items() if v > 0]
    have = {(r["level"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=lv, boundary_version=BV, year=YEAR, layer="religion", variable="religion",
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for lv, rid in zip(nuts["level"], nuts["region_id"]) if lv in ("NUTS0", "NUTS2") and (lv, rid) not in have]
    print("Austria", round(data[COUNTRY][TOTAL] * 1000), "persons;", len(lands), "Bundesländer")
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), {"religion": dict(ENGLISH)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_statistik_austria_religion2021.py first")
        return 1
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
