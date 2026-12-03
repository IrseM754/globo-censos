"""Montenegrin census of 31 March 1991, ethnicity (MONSTAT Statistical Yearbook 2010, table 4-7) -> common format:
the figure Montenegro shows at the first position of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/crna_gora/monstat_census1991_timeline/godisnjak2010_table4-7.txt
        (download_monstat_montenegro_census1991_timeline.py: pdftotext -layout of the yearbook page)
Writes  data/processed/crna_gora_monstat_census1991_timeline.csv and the .labels_en.json sidecar

Table "4 - 7. Stanovništvo prema nacionalnoj ili etničkoj pripadnosti - Popis 1981, 1991. i 2003. godine": one row
per group, count columns 1981, 1991, 2003 and the structure (%) of the three censuses. Only the 1991 counts are
used -> culture/ethnicity, written as the other Montenegrin censuses for ME, ME00 and ME000 (NUTS 0, 2 and 3: one
region at every level); "-" = none.

Checks (the text layer of the page has the 2003 and % columns shifted by one or more lines, the 1981 and 1991 count
columns are on their rows): the 1991 counts must add up exactly to the published row UKUPNO, and so must the 1981
counts read with the same rule (first and second cell after the label); every 1991 percentage computed from the
counts must be one of the percentages printed on the page (each printed figure used once).

`category` = the Montenegrin name as published. English label: the label of the 2003/2011/2023 census sidecars of the
project for the same name, otherwise the English name printed on the same row of the yearbook.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "crna_gora/monstat_census1991_timeline"
STEM = "crna_gora_monstat_census1991_timeline"
RAW = schema.RAW_DIR / "crna_gora" / "monstat_census1991_timeline" / "godisnjak2010_table4-7.txt"
YEAR = 1991
LAYER, VARIABLE = "culture", "ethnicity"
REGIONS = {"ME": "NUTS0", "ME00": "NUTS2", "ME000": "NUTS3"}
TITLE, TOTAL_ROW, END = "4 – 7. STANOVNIŠTVO PREMA NACIONALNOJ", "UKUPNO", "1) Broj stanovnika"
SIDECARS = ("crna_gora_monstat_census2003_timeline", "crna_gora_monstat_census2011_timeline",
            "crna_gora_monstat_census2023")
ROW = re.compile(r"^(?P<label>\S.*?)\s{2,}(?P<y1981>\d+|-)\s+(?P<y1991>\d+|-)(?=\s|$)(?P<rest>.*)$")


def have_raw() -> bool:
    return RAW.is_file()


def read() -> tuple[dict[str, tuple[int, int]], dict[str, str], list[float]]:
    """({label: (1981, 1991)} with UKUPNO, {label: English name on the row}, percentages printed in the table)."""
    lines = RAW.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if TITLE in line)
    end = next(i for i, line in enumerate(lines) if i > start and line.startswith(END))
    block = lines[start:end]
    first = next(i for i, line in enumerate(block) if line.startswith(TOTAL_ROW))
    counts, english = {}, {}
    for line in block[first:]:
        m = ROW.match(line)
        if not m:
            if re.match(r"^\S", line):
                raise ValueError(f"unexpected row: {line!r}")
            continue
        label = m["label"].strip()
        if label in counts:
            raise ValueError(f"row twice: {label}")
        counts[label] = tuple(0 if m[k] == "-" else int(m[k]) for k in ("y1981", "y1991"))
        tail = re.search(r"([A-Za-z][A-Za-z ]*)$", m["rest"].rstrip())
        if tail:
            english[label] = tail.group(1).strip()
    percentages = [float(t) for line in block[first:] for t in re.findall(r"(?<![\d.])\d+\.\d+(?![\d.])", line)]
    return counts, english, percentages


def project_labels() -> dict[str, str]:
    out: dict[str, str] = {}
    for stem in SIDECARS:
        path = schema.PROCESSED_DIR / f"{stem}.labels_en.json"
        if path.is_file():
            for name, en in json.loads(path.read_text(encoding="utf-8")).get(VARIABLE, {}).items():
                out.setdefault(name, en)
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    counts, english, percentages = read()
    t1981, total = counts.pop(TOTAL_ROW)
    if sum(v[0] for v in counts.values()) != t1981:
        raise ValueError("the 1981 column does not add up: the count columns are not read from their rows")
    values = {label: v[1] for label, v in counts.items()}
    printed = list(percentages)
    for label, v in values.items():
        if v:
            pct = round(100 * v / total, 2)
            hit = next((p for p in printed if abs(p - pct) < 1e-9), None)
            if hit is None:
                raise ValueError(f"{label}: {pct} % is not printed in the table")
            printed.remove(hit)
    parts = tl.Partitions(SOURCE_ID)
    for rid, level in REGIONS.items():
        parts.add(rid, level, "NUTS2024", YEAR, LAYER, VARIABLE, total, values, where="yearbook 2010, table 4-7")
    known = project_labels()
    labels = {c: known.get(c) or english[c] for c, v in values.items() if v}
    return parts.frame(), {VARIABLE: labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["region_id"] == "ME")]
    print(d.assign(en=d["category"].map(labels[VARIABLE]))[["category", "en", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
