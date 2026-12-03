"""Monaco, general population census of 2000: residents by nationality (download_monaco_census2000_timeline.py) ->
common format, first step of the timeline (QUESTIONS.md Q125).

Reads   data/raw/monaco/census2000_timeline/Recensement2008.pdf
Writes  <out-dir>/monaco_census2000_timeline.csv and the .labels_en.json sidecar; <out-dir> = data/processed.

The report of the 2008 census prints, in chapter 2, the table "Population recensée suivant le sexe et la
nationalité" for the censuses of 1982, 1990, 2000 and 2008. Text from `pdftotext -raw -enc UTF-8` (xpdf, shipped
with Git for Windows): the page is found by its header line ("Nationalité Monégasque Française ..."), and the row
of 2000 is the "Total" line that precedes the "2000 Masculin" line, a sequence of "figure percentage" pairs (space =
thousands separator), one per nationality of the header, then the total. Checks: the eleven nationalities add up to
the printed total (32 020), every printed percentage equals figure / total (two decimals), and the male and female
lines add up to the total line figure by figure.

  culture/citizenship_country   Monégasque, Française, Italienne, Britannique, Belge, Suisse, Allemande, Portugaise,
                                Néerlandaise, U.S.A., Autres - as printed. "Autres" includes the residents who
                                did not declare a nationality (the 2000 column has no "NR" figure).
Whole Principality only (level "country", boundary version MCADM2017, as the IMSEE 2025 source). English labels:
plain translations of the nationality names.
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

SOURCE_ID = "monaco/census2000_timeline"
PDF = schema.RAW_DIR / "monaco" / "census2000_timeline" / "Recensement2008.pdf"
STEM = "monaco_census2000_timeline"
YEAR = 2000
LEVEL, VERSION, REGION = "country", "MCADM2017", "MC"
HEADER = ["Monégasque", "Française", "Italienne", "Britannique", "Belge", "Suisse", "Allemande", "Portugaise",
          "Néerlandaise", "U.S.A.", "Autres"]
HEADER_LINE = "Nationalité " + " ".join(HEADER) + " NR TOTAL"
LABELS_EN = {"Monégasque": "Monegasque", "Française": "French", "Italienne": "Italian", "Britannique": "British",
             "Belge": "Belgian", "Suisse": "Swiss", "Allemande": "German", "Portugaise": "Portuguese",
             "Néerlandaise": "Dutch", "U.S.A.": "American", "Autres": "Other (including not declared)"}
PAIR = re.compile(r"(\d{1,3}(?: \d{3})*) (\d{1,3},\d\d)")


def have_raw() -> bool:
    return PDF.is_file()


def pairs(line: str, prefix: str) -> list[tuple[int, str]]:
    """[(figure, printed percentage)] of a table line that starts with `prefix`; the whole line must be pairs."""
    if not line.startswith(prefix + " "):
        raise ValueError(f"line does not start with {prefix!r}: {line[:40]!r}")
    body = line[len(prefix) + 1:].strip()
    found = PAIR.findall(body)
    if " ".join(f"{a} {b}" for a, b in found) != body:
        raise ValueError(f"unexpected text in the table line: {body!r}")
    return [(int(a.replace(" ", "")), b) for a, b in found]


def read_2000() -> tuple[int, dict[str, int]]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(PDF), "-"], capture_output=True, check=True)
    pages = [p for p in res.stdout.decode("utf-8").split("\f") if HEADER_LINE in p]
    if len(pages) != 1:
        raise ValueError(f"expected one page with the nationality table, found {len(pages)}")
    lines = [" ".join(ln.split()) for ln in pages[0].splitlines()]
    i = next(k for k, ln in enumerate(lines) if ln.startswith(f"{YEAR} Masculin "))
    total_line, male, female = pairs(lines[i - 1], "Total"), pairs(lines[i], f"{YEAR} Masculin"), \
        pairs(lines[i + 1], "Féminin")
    if not len(total_line) == len(male) == len(female) == len(HEADER) + 1:
        raise ValueError(f"{YEAR}: {len(total_line)} figures, expected {len(HEADER) + 1}")
    total = total_line[-1][0]
    for (t, pct), (m, _), (f, _) in zip(total_line, male, female):
        if m + f != t or f"{100 * t / total:.2f}".replace(".", ",") != pct:
            raise ValueError(f"{YEAR}: figure {t} fails the checks (males {m}, females {f}, printed {pct} %)")
    items = dict(zip(HEADER, (t for t, _ in total_line[:-1])))
    if sum(items.values()) != total:
        raise ValueError(f"{YEAR}: nationalities add up to {sum(items.values())}, printed total {total}")
    return total, items


def transform() -> tuple[pd.DataFrame, dict]:
    total, items = read_2000()
    rows = [dict(region_id=REGION, level=LEVEL, boundary_version=VERSION, year=YEAR, layer="culture",
                 variable="citizenship_country", category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for c, v in items.items() if v]
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    if list(reg.loc[reg["level"] == LEVEL, "region_id"]) != [REGION]:
        raise ValueError(f"{VERSION}: unexpected regions")
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {"citizenship_country": dict(LABELS_EN)}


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
    print(out, len(df), "rows")
    print(df[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
