"""Download Portugal's foreign population with legal status of residence by place of residence and nationality from
Statistics Portugal (INE).

Newest official nationality figures below NUTS 2 for Portugal (QUESTIONS.md Q58; config/freshness_candidates.yaml,
PT entry): INE indicator
  0013219  Foreign population with legal status of residence (No.) by Place of residence (NUTS - 2024) and
           Nationality; Annual  (source data: AIMA, formerly SEF, residence permits; FOREIGN RESIDENTS ONLY)
for every published place of residence (Portugal, NUTS 1, NUTS 2, NUTS 3 of NUTS 2024 and the 308 municipalities)
and every published nationality (the 11 most numerous countries + "Other countries" + Total), newest year.
The neighbouring indicator 0013220 (same series, by sex and groups of countries) has the same newest year and only
groups of countries, so it is not downloaded. Checked on 2026-12-03: no INE indicator of this series has a year
after 2023 (INE last updated it on 2024-09-20).

The INE JSON API (no key) answers in Portuguese (lang=PT, the labels kept as published) and in English (lang=EN,
INE's own English edition, used for the display names).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_foreign_residents.py
Writes data/raw/portugal/ine_foreign_residents/0013219.{meta.EN,meta.PT,PT,EN}.json + SOURCE.md.
pipeline/transform_ine_portugal_foreign_residents.py reads them.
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

OUT = schema.RAW_DIR / "portugal" / "ine_foreign_residents"
API = "https://www.ine.pt/ine/json_indicador"
VARCD = "0013219"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# Statistics Portugal (INE) — foreign population with legal status of residence by place of residence and nationality, {year}

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD); statistical operation
  "População estrangeira com estatuto legal de residente" (Foreign population with legal residence status), built
  by INE from the administrative records of AIMA (Agência para a Integração, Migrações e Asilo; formerly SEF).
- **Indicator**: {varcd} — {name}, last updated {updated}
  (https://www.ine.pt/xurl/indx/{varcd}; metadata https://www.ine.pt/xurl/metax/{varcd}).
- **API**: {api}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{year}&lang=PT|EN (JSON, no key);
  metadata {api}/pindicaMeta.jsp?varcd={varcd}&lang=PT|EN.
- **Selection**: year {year} (newest published year; series 2021–{year}), every place of residence (Portugal,
  NUTS 1, NUTS 2, NUTS 3 of NUTS 2024 and the 308 municipalities), every nationality category as published
  (11 countries, "Outros países" and "Total").
- **Coverage**: FOREIGN RESIDENTS ONLY — foreign citizens holding a valid residence title. Portuguese citizens are
  not in this table.
- **Download date**: {today}
- **Reference date**: 31 December {year} (stock of foreign citizens with legal status of residence; annual).
- **Licence**: INE's terms of use of its portal and database, which ask for the source to be cited ("Fonte: INE");
  the terms page could not be read by script (the portal answers scripts with an anti-bot check), so the exact
  terms are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
{files}
"""


def get(url: str):
    r = requests.get(url, timeout=180, headers=HEADERS)
    r.raise_for_status()
    return json.loads(r.content.decode("utf-8"))


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    meta = {}
    for lang in ("EN", "PT"):
        meta[lang] = get(f"{API}/pindicaMeta.jsp?varcd={VARCD}&lang={lang}")
        files.append(write(OUT / f"{VARCD}.meta.{lang}.json", meta[lang]))
    m = meta["EN"][0]
    year = m["UltimoPeriodo"]
    for lang in ("PT", "EN"):
        data = get(f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{year}&lang={lang}")
        if not data[0].get("Sucesso", {}).get("Verdadeiro") or year not in data[0].get("Dados", {}):
            raise RuntimeError(f"{VARCD} {lang}: no data for {year}: {str(data)[:300]}")
        files.append(write(OUT / f"{VARCD}.{lang}.json", data))
        print(f"{VARCD} {lang}: {year}, {len(data[0]['Dados'][year])} cells")
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=year, varcd=VARCD, name=m["IndicadorNome"], updated=m["DataUltimaAtualizacao"],
                         api=API, today=date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
