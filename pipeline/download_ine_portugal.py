"""Download Portugal's resident population by nationality from Statistics Portugal (INE) annual estimates.

Newest official figures for Portugal (QUESTIONS.md Q58): the Annual Estimates of Resident Population, based on
administrative sources from 2021 onwards, published by INE (Instituto Nacional de Estatística) in its database:
  0006029  Resident population (No.) by Sex, Age group and Nationality (Country); Annual
Whole resident population (Portuguese and foreign nationals), Portugal only (the indicator has no regional
breakdown), both sexes, all ages, newest year (reference date 31 December).

The INE JSON API (no key) answers in Portuguese (lang=PT, the labels kept as published) and in English (lang=EN,
INE's own English edition, used for the display names).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal.py
Writes data/raw/portugal/ine_estimativas/0006029.meta.json, 0006029.PT.json, 0006029.EN.json + SOURCE.md.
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

OUT = schema.RAW_DIR / "portugal" / "ine_estimativas"
API = "https://www.ine.pt/ine/json_indicador"
VARCD = "0006029"

SOURCE_MD = """# Statistics Portugal (INE) — resident population by nationality, annual estimates {year}

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicator**: {varcd} — {name}
  (https://www.ine.pt/xurl/indx/{varcd}; metadata https://www.ine.pt/xurl/metax/{varcd}).
- **API**: {api}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{year}&Dim2=PT&Dim3=T&Dim4=T&lang=PT|EN (JSON, no key);
  metadata {api}/pindicaMeta.jsp?varcd={varcd}&lang=EN.
- **Selection**: Portugal, both sexes (HM), all ages (Total), every nationality, year {year} (newest year,
  last updated {updated}).
- **Download date**: {today}
- **Reference date**: 31 December {year} (annual estimates of resident population; from 2021 onwards based on
  administrative sources, series revised in June 2026).
- **Licence**: INE's terms of use of its portal and database, which ask for the source to be cited ("Fonte: INE");
  the terms page could not be read by script during the download (the portal answers scripts with an anti-bot
  check), so the exact terms are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
{files}
"""


def get(url: str):
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    return json.loads(r.content.decode("utf-8"))


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = get(f"{API}/pindicaMeta.jsp?varcd={VARCD}&lang=EN")
    files = [write(OUT / f"{VARCD}.meta.json", meta)]
    year = meta[0]["UltimoPeriodo"]
    for lang in ("PT", "EN"):
        data = get(f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{year}&Dim2=PT&Dim3=T&Dim4=T&lang={lang}")
        if not data[0].get("Sucesso") or year not in data[0]["Dados"]:
            raise RuntimeError(f"{VARCD} {lang}: no data for {year}: {str(data)[:300]}")
        files.append(write(OUT / f"{VARCD}.{lang}.json", data))
        print(f"{VARCD} {lang}: {year}, {len(data[0]['Dados'][year])} cells")
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=year, varcd=VARCD, name=meta[0]["IndicadorNome"], api=API,
                         updated=meta[0]["DataUltimaAtualizacao"], today=date.today().isoformat(),
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
