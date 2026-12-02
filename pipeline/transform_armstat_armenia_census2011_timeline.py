"""Armenia 2011 census (Armstat national tables, Armenian and English editions; download_armstat_armenia_census2011_
timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/armenia/armstat_census2011_timeline/national_{hy,en}_<table>.pdf   (text read with pdf_text.py)
Writes  data/processed/armenia_armstat_census2011_timeline.csv and the .labels_en.json sidecar

  5.1   population by ethnicity, sex and age           -> culture/ethnicity: rows of the first block, column Total
  5.2-1 by ethnicity, sex and mother tongue            -> language/mother_tongue: first row (RA), one column per tongue
  5.4   by ethnicity, sex and religious belief         -> religion/religion: first row; the column "follower of a
        religious belief" is the subtotal of the religions (checked) and is not a category
  6.2-1 by country of citizenship, residence status    -> culture/citizenship_country: first block, column Total;
        "Dual citizens" is not part of the partition (the other rows add up to the total, checked) and is not used
  6.4   by place of birth and marz of permanent residence -> culture/place_of_birth: rows Yerevan city and the 10
        marzes (the "birthplace RA" subtotal is replaced by them), Nagorno-Karabakh and the countries + Other (the
        "other country" subtotal is replaced by them), for the Republic (column Total) and for each marz of residence
Levels: the Republic of Armenia (AM, NUTS0 on AMADM2024, as for the ILCS 2024 survey) for the five variables, and
the 11 marzes (AMADM2023, as for the 2022 census) for place of birth only; the other variables are 'no data' by
marz (the marz publications of 2011 cannot be read reliably, see the download script). Marz boundaries unchanged
since 1995.

Labels: `category` = the Armenian label as published (Armenian edition); the English label = the 2022 census one for
the same Armenian wording, otherwise Armstat's English label of the same row/column of the English edition (three
adjusted in EN_FIXES). The two
editions are paired by value, not by position (the column order of table 5.2-1 differs between them): every
Armenian row must have the same figures as exactly one English row, every Armenian column header the same value as
exactly one English one. Partitions add up exactly to the published totals (checked); share = value / total.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from pdf_text import extract  # noqa: E402
from transform_boundaries_armenia_marzes import BOUNDARY_VERSION as MARZ_VERSION, LEVEL as MARZ_LEVEL, UNITS  # noqa: E402

SOURCE_ID = "armenia/armstat_census2011_timeline"
RAW = schema.RAW_DIR / "armenia" / "armstat_census2011_timeline"
OUT = schema.PROCESSED_DIR / "armenia_armstat_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "armenia_armstat_census2011_timeline.labels_en.json"
YEAR = 2011
COUNTRY = ("AM", "NUTS0", "AMADM2024")
TOTAL_ROWS = {"RA", "Total", "ՀՀ", "Ընդամենը"}
BLOCK_END = {"Men", "Women", "Urban", "Rural", "Տղամարդ", "Կին", "Քաղաք", "Գյուղ"}
NUMBER = re.compile(r"\d{1,3}(?:[ ,]\d{3})*")
# Armstat English marz name in table 6.4 -> COD-AB unit name (transform_boundaries_armenia_marzes.UNITS)
MARZ_EN = {"Yerevan city": "Yerevan", "Lory": "Lori", "Vayots dzor": "Vayots Dzor", "Shirak": "Shirak"}
# Armstat English label -> display label where the 2022 census has no label for the same Armenian wording: the 2022
# wording (no religion), the 2022 form of the ethnonym, and "Nagorno-Karabakh" as decided in QUESTIONS.md Q76.
EN_FIXES = {"None": "No religion", "Yezidian": "Yezidi", "Place of birth - Nagorno-Karabagh": "Nagorno-Karabakh"}


def items(path: Path) -> list[tuple[int, float, float, bool, str]]:
    return [(p, x, y, v, " ".join(s.split())) for p, x, y, v, s in extract(path) if s.strip()]


def value(s: str) -> int:
    return int(s.replace(",", "").replace(" ", ""))


def rows(path: Path) -> list[tuple[str, list[str]]]:
    """[(label, [number strings in x order])] of the first block of a row table (total row first)."""
    lines: list[list] = []
    for p, x, y, vertical, s in sorted((i for i in items(path) if not i[3]), key=lambda i: (i[0], -i[2], i[1])):
        if lines and lines[-1][0] == p and abs(lines[-1][1] - y) <= 2.5:
            lines[-1][2].append((x, s))
        else:
            lines.append([p, y, [(x, s)]])
    out, prev, started = [], None, False
    for p, y, its in lines:
        its.sort()
        nums = [s for _, s in its if NUMBER.fullmatch(s)]
        label = " ".join(s for _, s in its if not NUMBER.fullmatch(s))
        if not nums:
            prev = (p, y, label, its[0][0])
            continue
        if not label and len(nums) == 1:   # page number
            continue
        if prev and prev[0] == p and prev[1] - y <= 14 and (not label or abs(prev[3] - its[0][0]) <= 2):
            label = (prev[2] + ("" if prev[2].endswith("-") else " ") + label).strip()
        prev = None
        if not started:
            started = label in TOTAL_ROWS
            if not started:
                continue
        elif label.replace(" ", "") in {b.replace(" ", "") for b in BLOCK_END}:
            break
        out.append((label, nums))
    if not out:
        raise ValueError(f"{path.name}: no block starting with a total row")
    return out


def headers(path: Path) -> list[str]:
    """Rotated column headers of the first page, left to right; lines of one header (about 12 pt apart) joined."""
    groups: list[list] = []
    for _, x, _, _, s in sorted((i for i in items(path) if i[0] == 0 and i[3]), key=lambda i: i[1]):
        if groups and x - groups[-1][0] < 15:
            groups[-1][1] = groups[-1][1][:-1] + s if groups[-1][1].endswith("-") else groups[-1][1] + " " + s
            groups[-1][0] = x
        else:
            groups.append([x, s])
    return [s for _, s in groups]


def pair_rows(table: str) -> list[tuple[str, str, list[int]]]:
    """[(Armenian label, English label, values)] of the first block, paired by identical figures."""
    hy, en = rows(RAW / f"national_hy_{table}.pdf"), rows(RAW / f"national_en_{table}.pdf")
    out = []
    for label, nums in hy:
        digits = "".join(nums).replace(" ", "")
        match = [(e, n) for e, n in en if "".join(n).replace(",", "") == digits]
        if len(match) != 1:
            raise ValueError(f"{table}: Armenian row {label!r} matches {len(match)} English rows")
        out.append((label, match[0][0], [value(s) for s in match[0][1]]))
    if len(out) != len(en):
        raise ValueError(f"{table}: {len(hy)} Armenian rows, {len(en)} English rows")
    return out


def segment(digits: list[str], allowed: list[int]) -> list[int]:
    """Split the Armenian number tokens ("2 956 615" written as separate digit groups) into values, each one of
    `allowed` (the English figures, used once each); exactly one split must exist."""
    found: list[list[int]] = []

    def walk(i: int, left: list[int], acc: list[int]) -> None:
        if i == len(digits):
            if not left:
                found.append(acc)
            return
        for j in range(i + 1, len(digits) + 1):
            if j > i + 1 and len(digits[j - 1]) != 3:
                break
            v = int("".join(digits[i:j]))
            if v in left:
                rest = list(left)
                rest.remove(v)
                walk(j, rest, acc + [v])
    walk(0, list(allowed), [])
    if len({tuple(f) for f in found}) != 1:
        raise ValueError(f"{len(found)} ways to read {' '.join(digits)}")
    return found[0]


def pair_columns(table: str) -> list[tuple[str, str, int]]:
    """[(Armenian header, English header, value)] of the first row (total column first), paired by value."""
    out = {}
    for ed in ("en", "hy"):
        path = RAW / f"national_{ed}_{table}.pdf"
        label, nums = rows(path)[0]
        heads = headers(path)
        if ed == "en":
            vals = [value(s) for s in nums]
        else:
            vals = segment(" ".join(nums).split(), out["en"][1])
        if len(vals) == len(heads) + 1:
            heads = [label] + heads
        if len(vals) != len(heads):
            raise ValueError(f"{path.name}: {len(heads)} headers {heads}, {len(vals)} values")
        out[ed] = (heads, vals)
    (hh, hv), (eh, ev) = out["hy"], out["en"]
    if sorted(hv) != sorted(ev) or len(set(ev)) != len(ev):
        raise ValueError(f"{table}: Armenian and English values differ or repeat")
    return [(h, eh[ev.index(v)], v) for h, v in zip(hh, hv)]


def partition_rows(table: str, drop: set[str] = frozenset()) -> tuple[dict, dict, int]:
    """({Armenian label: value}, {Armenian label: English label}, total) from the column Total of a row table."""
    r = pair_rows(table)
    total = r[0][2][0]
    part = {h: v[0] for h, e, v in r[1:] if e not in drop}
    if sum(part.values()) != total:
        raise ValueError(f"{table}: rows add up to {sum(part.values())}, total {total}")
    return part, {h: e for h, e, _ in r[1:] if e not in drop}, total


def religion() -> tuple[dict, dict, int]:
    cols = pair_columns("5.4")
    total, follower = cols[0][2], cols[1][2]
    k = next(k for k in range(3, len(cols) + 1) if sum(v for *_, v in cols[2:k]) == follower)
    part = {h: v for h, _, v in cols[2:]}
    if sum(part.values()) != total or follower + sum(v for *_, v in cols[k:]) != total:
        raise ValueError("5.4: religions do not add up to their subtotal and the total")
    return part, {h: e for h, e, _ in cols[2:]}, total


def mother_tongue() -> tuple[dict, dict, int]:
    cols = pair_columns("5.2-1")
    part = {h: v for h, _, v in cols[1:]}
    if sum(part.values()) != cols[0][2]:
        raise ValueError("5.2-1: mother tongues do not add up to the total")
    return part, {h: e for h, e, _ in cols[1:]}, cols[0][2]


def place_of_birth() -> tuple[dict[str, dict], dict]:
    """{region id: {Armenian label: value}} for AM and the 11 marzes, and the English labels."""
    r = pair_rows("6.4")
    marz_heads = headers(RAW / "national_en_6.4.pdf")
    codes = {name: code for code, name in UNITS.items()}
    cols = ["AM"] + [codes[MARZ_EN.get(h.strip(), h.strip())] for h in marz_heads]
    if len(cols) != 12 or len(set(cols)) != 12:
        raise ValueError(f"6.4: marz columns {marz_heads}")
    if any(len(v) != 12 for *_, v in r):
        raise ValueError("6.4: rows without 12 values")
    labels = [e for _, e, _ in r]
    i_ra = next(i for i, e in enumerate(labels) if e.startswith("Place of birth - RA"))
    i_nk = next(i for i, e in enumerate(labels) if "Karabagh" in e)
    i_ab = next(i for i, e in enumerate(labels) if e.replace(" ", "").startswith("Placeofbirth-other"))
    if not (r[0][1] in TOTAL_ROWS and i_ra == 1 and i_nk > i_ra and i_ab == i_nk + 1):
        raise ValueError(f"6.4: unexpected row order {labels}")
    out = {}
    for j, rid in enumerate(cols):
        col = [v[j] for *_, v in r]
        if sum(col[i_ra + 1:i_nk]) != col[i_ra] or sum(col[i_ab + 1:]) != col[i_ab] or \
                col[i_ra] + col[i_nk] + col[i_ab] != col[0]:
            raise ValueError(f"6.4 {rid}: rows do not add up to their subtotals")
        out[rid] = {h: col[i] for i, (h, _, _) in enumerate(r) if i not in (0, i_ra, i_ab)}
    if any(sum(d[c] for k, d in out.items() if k != "AM") != out["AM"][c] for c in out["AM"]):
        raise ValueError("6.4: the marzes do not add up to the Republic")
    return out, {h: e for i, (h, e, _) in enumerate(r) if i not in (0, i_ra, i_ab)}


def transform() -> tuple[pd.DataFrame, dict]:
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2022 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("armenia/armstat_census2022") or {}).items()}
    eth = partition_rows("5.1")
    cit = partition_rows("6.2", drop={"Dual citizens"})
    national = {("culture", "ethnicity"): eth, ("language", "mother_tongue"): mother_tongue(),
                ("religion", "religion"): religion(), ("culture", "citizenship_country"): cit}
    if len({t for _, _, t in national.values()}) != 1:
        raise ValueError(f"population bases differ: {[t for *_, t in national.values()]}")
    pob, pob_en = place_of_birth()
    rows_, labels = [], {}

    def add(rid, level, version, layer, variable, part):
        total = sum(part.values())
        rows_.extend(dict(region_id=rid, level=level, boundary_version=version, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in part.items() if v)

    for (layer, variable), (part, en, _) in national.items():
        add(*COUNTRY, layer, variable, part)
        labels[variable] = {h: en2022.get(variable, {}).get(h) or EN_FIXES.get(e, e) for h, e in en.items()}
    for rid, part in pob.items():
        add(*(COUNTRY if rid == "AM" else (rid, MARZ_LEVEL, MARZ_VERSION)), "culture", "place_of_birth", part)
    labels["place_of_birth"] = {h: en2022["place_of_birth"].get(h) or EN_FIXES.get(e, e) for h, e in pob_en.items()}
    have = {(r["variable"], r["region_id"]) for r in rows_}
    gaps = [dict(region_id=rid, level=MARZ_LEVEL, boundary_version=MARZ_VERSION, year=YEAR, layer=layer,
                 variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable in national for rid in UNITS if (variable, rid) not in have]
    print("total", eth[2], {v: len(p) for (_, v), (p, _, _) in national.items()}, "place of birth", len(pob_en))
    return schema.coerce(pd.DataFrame(rows_ + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
