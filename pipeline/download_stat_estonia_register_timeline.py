r"""Download older years of Estonia's population register statistics (Statistics Estonia), for the timeline
(QUESTIONS.md Q84).

Same tables and selection as download_stat_estonia_register.py (newest year), for the years of config/timeline.yaml
that each table publishes. RV0222U, RV068 and RV069U start in 2018 (after the 2017 administrative reform, in today's
counties and municipalities), so only 2021 qualifies; RV066 (citizenship by country) starts in 2022 and is left out.
Older tables use the pre-2017 municipalities and counties and are not used (never split figures).

Licence CC BY-SA 4.0: raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_stat_estonia_register_timeline.py
Writes data/raw/estonia/stat_register_timeline/<year>/<table>.{en,et}.json (+ metadata) and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_stat_estonia_register as base  # noqa: E402

OUT = schema.RAW_DIR / "estonia" / "stat_register_timeline"

SOURCE_MD = """# Statistics Estonia — population register statistics, older years (RV0222U, RV068, RV069U)

- **Tables**: as in `../stat_register/SOURCE.md` (RV0222U ethnic nationality by county, RV068 citizenship by place of
  residence, RV069U country of birth by county). RV066 (citizenship by country) starts in 2022 and is not used.
- **API**: Statistics Estonia PxWeb, {api}; English (`en`) and Estonian (`et`).
- **Years**: {years} (population on 1 January, compiled from the population register). The tables start in 2018,
  after the 2017 administrative reform: every year is in today's counties and municipalities.
- **Download date**: {date}
- **Licence**: Creative Commons BY-SA 4.0 (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics
  Estonia, population statistics. Raw files versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""
TABLES = ["RV0222U", "RV068", "RV069U"]


def main() -> int:
    years = [str(y) for y in yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["years"]]
    lines: list[str] = []
    done = set()
    for table in TABLES:
        metas = {}
        for lang in ("en", "et"):
            url = base.API.format(lang=lang, table=table)
            metas[lang] = (url, base.call("GET", url).content)
        meta_en = json.loads(metas["en"][1].decode("utf-8-sig"))
        total_codes = {v["code"] for v in meta_en["variables"] if v["text"] in base.TOTAL_DIMS}
        published = next(v["values"] for v in meta_en["variables"] if v["code"] == base.YEAR_DIM)
        for year in [y for y in years if y in published]:
            out_dir = OUT / year
            out_dir.mkdir(parents=True, exist_ok=True)
            for lang, (url, content) in metas.items():
                meta = json.loads(content.decode("utf-8-sig"))
                base.save(out_dir / f"{table}.meta.{lang}.json", content, lines, url)
                query, _ = base.query_for(meta, total_codes)
                for q in query["query"]:
                    if q["code"] == base.YEAR_DIM:
                        q["selection"]["values"] = [year]
                r = base.call("POST", url, json=query)
                base.save(out_dir / f"{table}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
            done.add(year)
    lines = [l.replace("  - `", "  - `<year>/", 1) for l in lines]
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=base.API.format(lang="{lang}", table="<table>"),
                                                    years=", ".join(sorted(done)), date=dt.date.today().isoformat(),
                                                    files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
