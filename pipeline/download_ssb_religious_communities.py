"""Download Norway's members of the Church of Norway and of other religious and life stance communities (SSB).

Newest official figures for religion in Norway (QUESTIONS.md Q58), Statistics Norway (SSB) StatBank, PxWeb API v0
(no key), English and Norwegian editions, newest year only. Two sources, each with its own SOURCE.md:
  norge/ssb_church_members            12026 "Church users (M)" (KOSTRA): for every region (the whole country,
                                      counties, municipalities, including historical codes) the contents "Members
                                      of the Church of Norway", "Total population" and "Members in religious and
                                      life stance communities outside The Church of Norway" (the last one only for
                                      the whole country)
  norge/ssb_religious_communities     06326 "Members of congregations in religious and philosophical communities
                                      outside the Church of Norway, by religion/philosophy": whole country, every
                                      religion/philosophy, contents "Members"

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_religious_communities.py
Writes data/raw/norge/<source>/<TABLE>.meta.{en,no}.json (variable lists) and <TABLE>.{en,no}.json (json-stat2
answers) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://data.ssb.no/api/v0/{lang}/table/{table}"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
CHURCH_CONTENTS = ["KOSmedlemmerdnk0000", "KOSpersoneralle0000", "KOSmedltroslivs0000"]
# source dir -> (table, region/classification variable, contents, title, selection, reference)
TABLES = {
    "ssb_church_members": (
        "12026", "KOKkommuneregion0000", CHURCH_CONTENTS, "Church users (M)",
        "every region (the whole country, counties, municipalities and groups, including historical codes), "
        "contents 'Members of the Church of Norway (number)', 'Total population (number)' and 'Members in religious "
        "and life stance communities outside The Church of Norway (number)'",
        "statistics year {year}: members of the Church of Norway from the Church's membership register for {year} "
        "(SSB gives no exact day); 'Total population' = registered residents on 1 January {next} (checked: equal to "
        "table 07459, 1 January {next}; SSB divides the members by it for 'Members of The Church of Norway as a "
        "percentage of inhabitants', table 12025); members outside the Church of Norway as counted on 1 January "
        "{year} (equal to table 06326, year {year})"),
    "ssb_religious_communities": (
        "06326", "ReligionLivs", ["Medlemmer"],
        "Members of congregations in religious and philosophical communities outside the Church of Norway, by "
        "religion/philosophy",
        "whole country, every religion/philosophy (including 'All'), contents 'Members in religious and "
        "philosophical communities'",
        "1 January {year} (members of the religious and life stance communities outside the Church of Norway that "
        "apply for state subsidy, as reported by the communities and checked by the County Governor)"),
}

SOURCE_MD = """# SSB (Statistics Norway) — {table}: {title}, {year}

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: {table} — {title} (https://www.ssb.no/en/statbank/table/{table}/)
- **API**: PxWeb v0, {api} (POST query, json-stat2), English (`en`) and Norwegian (`no`) editions (same query).
- **Selection**: {selection}; year {year} (newest year on the download date).
- **Download date**: {today}
- **Reference date**: {reference}.
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256):
{files}
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    for source, (table, var, contents, title, selection, reference) in TABLES.items():
        out = schema.RAW_DIR / "norge" / source
        out.mkdir(parents=True, exist_ok=True)
        files, year = [], None
        for lang in ("en", "no"):
            url = API.format(lang=lang, table=table)
            r = requests.get(url, headers=HEADERS, timeout=120)
            r.raise_for_status()
            meta = r.json()
            files.append(write(out / f"{table}.meta.{lang}.json", meta))
            year = year or max(next(v for v in meta["variables"] if v["code"] == "Tid")["values"])
            query = [{"code": var, "selection": {"filter": "all", "values": ["*"]}},
                     {"code": "ContentsCode", "selection": {"filter": "item", "values": contents}},
                     {"code": "Tid", "selection": {"filter": "item", "values": [year]}}]
            r = requests.post(url, json={"query": query, "response": {"format": "json-stat2"}}, headers=HEADERS,
                              timeout=600)
            r.raise_for_status()
            files.append(write(out / f"{table}.{lang}.json", r.json()))
            print(f"{table} ({lang}): {year}, {len(r.json()['value'])} cells")
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            table=table, title=title, year=year, api=API.format(lang="{en,no}", table=table), selection=selection,
            today=date.today().isoformat(), reference=reference.format(year=year, next=int(year) + 1),
            files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
