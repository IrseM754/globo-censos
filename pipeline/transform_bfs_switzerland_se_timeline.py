"""Swiss Structural Survey (FSO), older years -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/switzerland/bfs_structural_survey/{languages,religion}.{d,f}.xlsx (download_bfs_switzerland_se.py:
        the same workbooks as the newest year, one sheet per year since 2010)
Writes  data/processed/switzerland_bfs_structural_survey_timeline.csv

Same tables, checks, suppression rules and geography as transform_bfs_switzerland_se.py (sample survey of the
permanent resident population aged 15+; Switzerland, the major regions and the cantons, unchanged since 1979), using
the sheets of the years of config/timeline.yaml that the workbooks contain (2011, 2016, 2021) instead of the newest
one. A year whose published figures fail the base checks is left out whole (never adjusted): 2011, where the cantons
of Central Switzerland (CH06) add up to 3,631 more members of "Andere christliche Glaubensgemeinschaften" than the
published major-region row (0.6 % of its population) and the German speakers to 37 more. The raw files are those of the base source (data/raw/switzerland/bfs_structural_survey_timeline/SOURCE.md points
to them).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_bfs_switzerland_se as base  # noqa: E402

SOURCE_ID = "switzerland/bfs_structural_survey_timeline"
OUT = schema.PROCESSED_DIR / "switzerland_bfs_structural_survey_timeline.csv"


def sheet_years() -> list[int]:
    wanted = set(yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["years"])
    have = None
    for stem in ("languages", "religion"):
        for lang in ("d", "f"):
            wb = openpyxl.load_workbook(base.RAW / f"{stem}.{lang}.xlsx", read_only=True)
            ys = {int(s) for s in wb.sheetnames if re.fullmatch(r"\d{4}", s)}
            have = ys if have is None else have & ys
    return sorted(wanted & have)


def transform() -> pd.DataFrame:
    frames = []
    saved = base.latest_sheet, base.SOURCE_ID
    try:
        base.SOURCE_ID = SOURCE_ID
        for y in sheet_years():
            def sheet(path: Path, y=y):
                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
                return y, [list(r) for r in wb[str(y)].iter_rows(values_only=True)]
            base.latest_sheet = sheet
            try:
                df = base.transform()
            except ValueError as e:
                if "do not add up" not in str(e):
                    raise
                print(y, "left out:", e)
                continue
            print(y, df[df["category"] != schema.NO_DATA_CATEGORY].groupby("variable")["category"].nunique().to_dict())
            frames.append(df)
    finally:
        base.latest_sheet, base.SOURCE_ID = saved
    return schema.coerce(pd.concat(frames, ignore_index=True))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
