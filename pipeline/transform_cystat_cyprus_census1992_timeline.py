"""Cyprus, Census of Population 1992 (CYSTAT) -> common format: what Cyprus shows at the first step of the timeline
(QUESTIONS.md Q125, the last census up to 2000).

Reads   data/raw/cyprus/cystat_census2001_timeline/CENSUS_OF_POPULATION_2001-VOL.1.pdf
        (download_cystat_cyprus_census2001_timeline.py; no file of its own)
Writes  <out-dir>/cyprus_cystat_census1992_timeline.csv and the .labels_en.json sidecar; <out-dir> = data/processed.

CYSTAT publishes no machine-readable table of the 1992 census itself; Volume I of the 2001 census carries
"Comparative tables as at 1992 and 2001 censuses", and its Table I "Selected indicators as at 1992 and 2001 censuses"
gives, for the whole enumerated population of the census of 1 October 1992 (Government-controlled area):
    Enumerated population                         602 025
    Citizenship             Cypriots / Non Cypriots
    Ethnic/Religious group  Greek Cypriot, Armenian, Maronite, Latin, Turkish Cypriot, Not Stated
Text: `pdftotext -raw -enc UTF-8` (xpdf, shipped with Git for Windows), as for the 2001 source: one table row per
line, "<Greek label, garbled> total % males females  total % males females <English label>" (1992, then 2001;
"." = thousands separator). The row is found by its English label; males + females must equal the total in both
censuses, and the 2001 figures of the same rows must be the ones of the 2001 source's own tables (689 565
enumerated, 624 755 Cypriots).

  culture/citizenship_group             "Cypriots", "Non Cypriots" as printed. The two rows add up to 601 743, 282
                                        short of the enumerated population (the table prints no "not stated" row
                                        for citizenship): the difference is written as the explicit residual
                                        "Not published (not in the citizenship rows)" (a difference of two published
                                        figures, QUESTIONS.md Q16 = B), so shares are over the enumerated population.
  culture/ethnicity_cypriot_citizens    the six ethnic/religious groups, which add up exactly to the "Cypriots" row
                                        (the question was asked of Cypriot citizens only, as in 2001): shares over
                                        the Cypriot citizens. Same variable name as the 2001 source.
Whole country only: NUTS 0 "CY" (NUTS2024); no table of 1992 by district carries these variables (Table II has the
population by district only). The census covered the Government-controlled area. Every other NUTS 0 region gets
'no data'. English labels = the labels as printed (the volume is bilingual).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cyprus/cystat_census1992_timeline"
VOL1 = schema.RAW_DIR / "cyprus" / "cystat_census2001_timeline" / "CENSUS_OF_POPULATION_2001-VOL.1.pdf"
STEM = "cyprus_cystat_census1992_timeline"
YEAR = 1992
VERSION, LEVEL, REGION = "NUTS2024", "NUTS0", "CY"
TITLE = "SELECTED INDICATORS AS AT 1992 AND 2001 CENSUSES"
TOTAL_LABEL = "Enumareted population"            # as printed
CITIZENSHIP = ["Cypriots", "Non Cypriots"]
ETHNIC = ["Greek Cypriot", "Armenian", "Maronite", "Latin", "Turkish Cypriot", "Not Stated"]
RESIDUAL = "Not published (not in the citizenship rows)"
CHECK_2001 = {TOTAL_LABEL: 689565, "Cypriots": 624755}
NUM = r"\d{1,3}(?:\.\d{3})*"
ROW = re.compile(rf"({NUM}) (\d+,\d) ({NUM}) ({NUM}) ({NUM}) (\d+,\d) ({NUM}) ({NUM}) (\D+)$")


def have_raw() -> bool:
    return VOL1.is_file() and (shutil.which("pdftotext") or Path("/mingw64/bin/pdftotext.exe").exists()) is not None


def indicator_page() -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", "-f", "20", "-l", "60", str(VOL1), "-"],
                         capture_output=True, check=True)
    pages = [p for p in res.stdout.decode("utf-8", "replace").split("\f")
             if TITLE in p and "(cont'd)" not in p.split(TITLE)[0][-40:] and TOTAL_LABEL in p]
    if len(pages) != 1:
        raise ValueError(f"expected one page with '{TITLE}', found {len(pages)}")
    return pages[0]


def read_rows(page: str) -> dict[str, tuple[int, int]]:
    """{English label: (1992 total, 2001 total)} for every indicator row of the page."""
    out = {}
    for line in page.splitlines():
        m = ROW.search(line.strip())
        if not m:
            continue
        n = [int(m.group(i).replace(".", "")) for i in (1, 3, 4, 5, 7, 8)]
        label = m.group(9).strip()
        if n[1] + n[2] != n[0] or n[4] + n[5] != n[3]:
            raise ValueError(f"{label}: males + females != total ({n})")
        if label in out:
            raise ValueError(f"{label}: printed twice")
        out[label] = (n[0], n[3])
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    rows_in = read_rows(indicator_page())
    missing = {TOTAL_LABEL, *CITIZENSHIP, *ETHNIC} - set(rows_in)
    if missing:
        raise ValueError(f"rows not found: {sorted(missing)}")
    for label, expected in CHECK_2001.items():
        if rows_in[label][1] != expected:
            raise ValueError(f"{label}: 2001 column reads {rows_in[label][1]}, expected {expected}")
    total = rows_in[TOTAL_LABEL][0]
    citizenship = {c: rows_in[c][0] for c in CITIZENSHIP}
    rest = total - sum(citizenship.values())
    if not 0 <= rest < 0.001 * total:
        raise ValueError(f"citizenship rows {citizenship} against the enumerated population {total}")
    if rest:
        citizenship[RESIDUAL] = rest
    ethnic = {c: rows_in[c][0] for c in ETHNIC}
    if sum(ethnic.values()) != citizenship["Cypriots"]:
        raise ValueError("ethnic/religious groups do not add up to the Cypriot citizens")

    rows = []
    for variable, part in (("citizenship_group", citizenship), ("ethnicity_cypriot_citizens", ethnic)):
        tot = sum(part.values())
        rows += [dict(region_id=REGION, level=LEVEL, boundary_version=VERSION, year=YEAR, layer="culture",
                      variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                 for c, v in part.items() if v]
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    gaps = [dict(region_id=rid, level=LEVEL, boundary_version=VERSION, year=YEAR, layer="culture", variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable in ("citizenship_group", "ethnicity_cypriot_citizens")
            for rid in reg.loc[reg["level"] == LEVEL, "region_id"] if rid != REGION]
    labels = {"citizenship_group": {c: c for c in citizenship}, "ethnicity_cypriot_citizens": {c: c for c in ethnic}}
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{STEM}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows")
    print(d[["variable", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
