"""Download Portugal's 2021 census religion (resident population aged 15 and over) from Statistics Portugal (INE).

Religion was a voluntary census question; the newest official figures on religion in Portugal are those of the 2021
census (Censos 2021, reference date 19 April 2021). Indicator, published by INE in its database:
  0012311  Resident population with 15 and more years old (No.) by Place of residence at Census date [2021]
           (NUTS - 2024) and Religion; Decennial
for every published place of residence (Portugal, NUTS 1, NUTS 2, NUTS 3 of NUTS 2024, municipalities and civil
parishes / freguesias) and every religion category. The INE JSON API (no key) answers in Portuguese (lang=PT, the
labels kept as published) and in English (lang=EN, INE's own English edition, used for the display names).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_religion.py
Writes data/raw/portugal/ine_census2021_religion/0012311.meta.json, 0012311.PT.json, 0012311.EN.json + SOURCE.md.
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

OUT = schema.RAW_DIR / "portugal" / "ine_census2021_religion"
API = "https://www.ine.pt/ine/json_indicador"
VARCD = "0012311"
YEAR = "2021"

SOURCE_MD = """# Statistics Portugal (INE) — Census 2021: resident population aged 15 and over by religion

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicator**: {varcd} — {name}, last updated {updated}
  (https://www.ine.pt/xurl/indx/{varcd}; metadata https://www.ine.pt/xurl/metax/{varcd}).
- **API**: {api}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{year}&lang=PT|EN (JSON, no key; every place of residence
  and every religion, no Dim2/Dim3 filter); metadata {api}/pindicaMeta.jsp?varcd={varcd}&lang=EN.
- **Download date**: {today}
- **Reference date**: 19 April 2021 (Censos 2021). Religion was a voluntary question for persons aged 15 and over;
  INE's total is the population that answered it (non-respondents are not in the indicator).
- **Licence**: INE's terms of use of its portal and database, which ask for the source to be cited ("Fonte: INE");
  the terms page could not be read by script (the portal answers scripts with an anti-bot check), so the exact
  terms are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
{files}
"""


def get(url: str):
    r = requests.get(url, timeout=600)
    r.raise_for_status()
    return json.loads(r.content.decode("utf-8"))


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = get(f"{API}/pindicaMeta.jsp?varcd={VARCD}&lang=EN")
    files = [write(OUT / f"{VARCD}.meta.json", meta)]
    for lang in ("PT", "EN"):
        data = get(f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{YEAR}&lang={lang}")
        if not data[0].get("Sucesso") or YEAR not in data[0]["Dados"]:
            raise RuntimeError(f"{VARCD} {lang}: no data for {YEAR}: {str(data)[:300]}")
        files.append(write(OUT / f"{VARCD}.{lang}.json", data))
        print(f"{VARCD} {lang}: {len(data[0]['Dados'][YEAR])} cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        varcd=VARCD, name=meta[0]["IndicadorNome"], updated=meta[0]["DataUltimaAtualizacao"], api=API, year=YEAR,
        today=date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
