"""Denmark, members of the National Church at 1 January 2000 (DST) -> common format, timeline (QUESTIONS.md Q125).

Reads   data/raw/danmark/dst_church2000_timeline/   (download_dst_church2000_timeline.py)
Writes  data/processed/danmark_dst_church2000_timeline.csv and the .labels_en.json sidecar

The last official figure for religion in Denmark up to 2000: "Nyt fra Danmarks Statistik" no. 225 (8 June 2000),
table "Folkekirkens medlemmer og de kirkelige handlinger", block "Folkekirkemedlemmer ... i pct. af hele
befolkningen", row "1. januar 2000": 4 536 422 members, 85.1 per cent of the whole country. Same variable as the
current figures (national_church_membership, transform_dst_church_membership.py), Denmark (NUTS 0) only (the other
columns are percentages for parts of the country that are not map regions):

  Folkekirkemedlemmer                                              the published count
  Not member of National Church (population minus members)         population minus that count

The population is that of 1 January 2000 (StatBank BEFOLK1), accepted only because members / population rounds to
the published percentage (85.1). The residual name is not published in the release (no original exists), so the
English name is the category. Text extraction: xpdf `pdftotext -raw -enc UTF-8`.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

RAW = schema.RAW_DIR / "danmark" / "dst_church2000_timeline"
SOURCE_ID = "danmark/dst_church2000_timeline"
NAME = "danmark_dst_church2000_timeline"
YEAR = 2000
VARIABLE = "national_church_membership"
MEMBER = "Folkekirkemedlemmer"
NOT_MEMBER = "Not member of National Church (population minus members)"
LABELS = {VARIABLE: {MEMBER: "Member of National Church", NOT_MEMBER: NOT_MEMBER}}
BLOCK = "Folkekirkemedlemmer i pct. af hele befolkningen"
ROW = re.compile(r"^1\. januar 2000 (\d{1,3}(?: \d{3})+)((?: \d{1,2},\d){5})$")


def pdf_text(pdf: Path) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    probe = subprocess.run([exe, "-v"], capture_output=True, text=True)
    if "Glyph & Cog" not in probe.stdout + probe.stderr:
        raise RuntimeError(f"{exe} is not xpdf's pdftotext (xpdf-tools 4.x expected)")
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8").replace("\r", "")


def members(text: str) -> tuple[int, float]:
    """(members, percentage of the whole country's population) at 1 January 2000."""
    lines = [l.strip() for l in text.split("\n")]
    if BLOCK not in lines:
        raise ValueError(f"block {BLOCK!r} not found")
    hits = [m for m in map(ROW.match, lines[lines.index(BLOCK) + 1:lines.index(BLOCK) + 6]) if m]
    if len(hits) != 1:
        raise ValueError("row '1. januar 2000' not found once in the membership block")
    return int(hits[0].group(1).replace(" ", "")), float(hits[0].group(2).split()[-1].replace(",", "."))


def population() -> int:
    j = json.loads((RAW / "BEFOLK1_2000.json").read_text(encoding="utf-8"))["dataset"]
    if list(j["dimension"]["Tid"]["category"]["index"]) != ["2000"] or len(j["value"]) != 1:
        raise ValueError("BEFOLK1_2000.json: expected the total of 2000 only")
    return int(j["value"][0])


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    n, percent = members(pdf_text(RAW / "NR225.pdf"))
    pop = population()
    if round(n / pop * 100, 1) != percent:
        raise ValueError(f"members {n} / population {pop} is not the published {percent} %")
    parts = tl.Partitions(SOURCE_ID)
    parts.add("DK", "NUTS0", "NUTS2024", YEAR, "religion", VARIABLE, pop, {MEMBER: n, NOT_MEMBER: pop - n},
              where="Nyt 225")
    return parts.frame(), LABELS


def main() -> int:
    df, labels = transform()
    tl.write(df, labels, NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
