r"""Download Zensus 2011 (Germany, reference day 9 May 2011) tables by area from the Zensusdatenbank, for the timeline
(QUESTIONS.md Q84).

Database: https://ergebnisse.zensus2022.de (Statistische Ämter des Bundes und der Länder). Its GENESIS REST API
needs a registered account or token (QUESTIONS.md Q75; no token is used here), but the public web application of
the same database reads and downloads tables anonymously through its own JSON service
(https://ergebnisse.zensus2022.de/proxy/api/rest, base path given by /datenbank/online/environment.json). This
script uses that service exactly as the web page does: `GET tables/<code>/structure` returns the table and its
default layout ("initialState"); the layout is changed only in which regional variable forms the second column
block, which reference day is selected and which value functions are shown (counts only, no percentages), and is
posted to `POST tables/<code>/download/ffcsv/<language>`, which answers a ZIP with the flat CSV of the table. No
login, cookie or token.

Tables (statistics 1000X "Bevölkerung kompakt (Gebietsstand 09.05.2011)" and 1000A "Bevölkerung kompakt", which
also carries Zensus 2011 results recast to the territory of 15 May 2022):
  1000X-1012  Personen: Geburtsländer                    every country of birth      Kreise of 9 May 2011 (GEOLK1)
  1000X-1019  Personen: Staatsangehörigkeit (Länder)     every citizenship           Kreise of 9 May 2011 (GEOLK1)
  1000A-1018  Personen: Religion                         2011, territory 15.05.2022  Kreise (GEOLK4), Gemeinden (GEOGM4)
  1000A-1020  Personen: Staatsangehörigkeit (Gruppen)    2011, territory 15.05.2022  Kreise (GEOLK4), Gemeinden (GEOGM4)
  1000A-1014  Personen: Geburtsland (Gruppen)            2011, territory 15.05.2022  Kreise (GEOLK4), Gemeinden (GEOGM4)
Every download also carries the "Deutschland" row (GEODL1). A second, small download of each table in the
English edition (Germany and Länder, `<table>_GEOBL1_en.zip`) gives the database's official English label of every category.

Licence: Datenlizenz Deutschland – Namensnennung – Version 2.0 (stated in every table: "© Statistische Ämter des
Bundes und der Länder, Deutschland, 2026. Lizenziert unter der Datenlizenz Deutschland - Namensnennung - Version
2.0") -> the files are versioned.

Saves to data/raw/deutschland/zensus2011_timeline/: <table>_<regional variable>.zip, <table>_GEOBL1_en.zip, SOURCE.md.

Usage: .venv\Scripts\python.exe pipeline/download_destatis_germany_zensus2011_timeline.py
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import io
import sys
import time
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SITE = "https://ergebnisse.zensus2022.de"
API = f"{SITE}/proxy/api/rest"
OUT_DIR = schema.RAW_DIR / "deutschland" / "zensus2011_timeline"
STAG_2011 = "2011-05-09"
EN_REGVAR = "GEOBL1"   # small download of the English edition, only for the category labels
# table: (title, regional variables, reference day to select or None when the table only has 9 May 2011)
TABLES = {
    "1000X-1012": ("Personen: Geburtsländer", ["GEOLK1"], None),
    "1000X-1019": ("Personen: Staatsangehörigkeit (Länder)", ["GEOLK1"], None),
    "1000A-1018": ("Personen: Religion", ["GEOLK4", "GEOGM4"], STAG_2011),
    "1000A-1020": ("Personen: Staatsangehörigkeit (Gruppen)", ["GEOLK4", "GEOGM4"], STAG_2011),
    "1000A-1014": ("Personen: Geburtsland (Gruppen)", ["GEOLK4", "GEOGM4"], STAG_2011),
}

SOURCE_MD = """# Destatis / Statistische Ämter des Bundes und der Länder — Zensus 2011 by area (Zensusdatenbank, timeline)

- **Publisher**: Statistische Ämter des Bundes und der Länder (Zensus 2011), represented by the Statistisches
  Bundesamt (Destatis); Zensusdatenbank {site}/datenbank/online/ (statistics 1000X "Bevölkerung kompakt
  (Gebietsstand 09.05.2011)" and 1000A "Bevölkerung kompakt", which also holds Zensus 2011 results recast to the
  territory of 15 May 2022).
- **Access**: the public JSON service of the database's web application ({api}), anonymously, as the web page
  itself uses it: `GET tables/<code>/structure`, then `POST tables/<code>/download/ffcsv/<de|en>` with the table's
  default layout, changed only in the regional variable of the second column block, the selected reference day and
  the value functions (counts only). Answer: a ZIP with the flat CSV ("ffcsv"), saved unchanged.
- **Tables**:
{tables}
- **Regional variables**: GEODL1 Deutschland (in every file; includes members of the armed forces, police and
  foreign service working abroad and their families, so it is larger than the sum of the Länder); GEOLK1
  "Landkreise u. krsfr. Städte (Stand 09.05.11)" (412 units); GEOLK4 "Landkreise u. krsfr. Städte (Stand
  15.05.22)" (400 units); GEOGM4 "Gemeinden (Gebietsstand 15.05.2022)" (10 786 units).
- **Reference date**: 9 May 2011 (Zensus 2011 reference day).
- **Confidentiality**: the database applies the cell-key method: counts are slightly perturbed, so the items of a
  table do not necessarily add up to the published totals; the official population counts ("Insgesamt") are
  unperturbed. "-" = exactly zero or adjusted to zero; "." = unknown or secret; "()" = limited reliability.
- **Download date**: {date}
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0);
  "© Statistische Ämter des Bundes und der Länder, Deutschland, 2026".
- **Files** (versioned):
{files}
- **Reproduce**: `pipeline/download_destatis_germany_zensus2011_timeline.py`; transform:
  `pipeline/transform_destatis_germany_zensus2011_timeline.py` (QUESTIONS.md Q84).
"""


def layout(structure: dict, regvar: str, stag: str | None) -> dict:
    """The table's default layout with `regvar` as the second column block."""
    init = structure["initialState"]
    blocks = init["variableBlocks"]
    by_var = {b["mainVariable"]: code for code, b in blocks.items()}
    if stag is not None:
        b = blocks[by_var["STAG"]]
        if stag not in structure["variables"]["STAG"]["variableValues"]:
            raise ValueError(f"reference day {stag} not in the table")
        b["mainAttributes"] = [dict(b["mainAttributes"][0], attribute=stag)]
    elif structure["variables"]["STAG"]["variableValues"] != [STAG_2011]:
        raise ValueError(f"unexpected reference days {structure['variables']['STAG']['variableValues']}")
    cols = init["tableStructure"]["colTitle"]
    if [c["blockCode"] for c in cols[:1]] != [by_var["GEODL1"]] or len(cols) != 2:
        raise ValueError("unexpected default layout (columns)")
    if by_var[regvar] not in cols[1]["possibleBlocks"]:
        raise ValueError(f"{regvar} cannot replace the second column block")
    cols[1]["blockCode"] = by_var[regvar]
    for c in init["contentBlocks"].values():   # counts only ("ID…"), no percentages ("PO…")
        c["functions"] = [f for f in c["functions"] if f.startswith("ID")]
    return init


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (compatible; census-data-fetcher)"
    files, tables = [], []
    for table, (title, regvars, stag) in TABLES.items():
        r = s.get(f"{API}/tables/{table}/structure", params={"language": "de"}, timeout=300)
        r.raise_for_status()
        structure = r.json()
        if structure["table"]["label"]["de"].replace("\n", " ") != title:
            raise ValueError(f"{table}: unexpected title {structure['table']['label']['de']!r}")
        tables.append(f"  - `{table}` {title} — regional variables {', '.join(regvars)}; reference day 9 May 2011")
        for regvar, lang in [(rv, "de") for rv in regvars] + [(EN_REGVAR, "en")]:
            body = layout(copy.deepcopy(structure), regvar, stag)
            d = s.post(f"{API}/tables/{table}/download/ffcsv/{lang}", json=body, timeout=900)
            d.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(d.content))   # raises if the answer is not a ZIP
            if len(z.namelist()) != 1 or not z.namelist()[0].endswith(".csv"):
                raise ValueError(f"{table}: unexpected ZIP content {z.namelist()}")
            name = f"{table}_{regvar}{'_en' if lang == 'en' else ''}.zip"
            (OUT_DIR / name).write_bytes(d.content)
            files.append(f"  - `{name}` — {table}, GEODL1 + {regvar}, {lang} ({len(d.content)} bytes, "
                         f"SHA-256 {hashlib.sha256(d.content).hexdigest()})")
            print(name, len(d.content), "bytes")
            time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(site=SITE, api=API, date=dt.date.today().isoformat(),
                                                        tables="\n".join(tables), files="\n".join(files)),
                                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
