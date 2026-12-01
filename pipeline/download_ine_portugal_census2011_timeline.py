"""Download Portugal's 2011 census by municipality (Statistics Portugal, INE) for the timeline (QUESTIONS.md Q84).

Indicators of INE's database (Censos 2011, reference date 21 March 2011):
  0006396  Resident population aged 15 and over by place of residence and religion
  0006351  Resident population by place of residence, sex, age group and nationality (country)
  0006352  Resident population by place of residence, sex, age group and place of birth (naturalidade, country)
The API cannot return a whole indicator at once (the request for every place fails), so each one is requested per
municipality (the 308 four-digit place codes of the indicator's own classification, 2011) and once for Portugal
(used by the transform to check that the municipalities add up), both sexes and all ages (Dim3=T, Dim4=T for the
last two), in Portuguese (labels kept as published). The English labels are in the metadata (lang=EN).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_census2011_timeline.py
Writes data/raw/portugal/ine_census2011_timeline/<varcd>.meta.json, <varcd>.PT.json (list of the API answers, one
per place, as returned) + SOURCE.md. Raw files versioned (as the other INE downloads).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "portugal" / "ine_census2011_timeline"
API = "https://www.ine.pt/ine/json_indicador"
YEAR = "2011"
# varcd -> extra dimension filters (sex and age totals)
INDICATORS = {"0006396": "", "0006351": "&Dim3=T&Dim4=T", "0006352": "&Dim3=T&Dim4=T"}

SOURCE_MD = """# Statistics Portugal (INE) — Census 2011 by municipality: religion, nationality, place of birth (timeline)

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicators**:
{indicators}
- **API**: {api}/pindica.jsp?op=2&varcd=<varcd>&Dim1=S7A2011&Dim2=<place>[&Dim3=T&Dim4=T]&lang=PT, one request per
  municipality (308) and one for Portugal (`PT`); metadata {api}/pindicaMeta.jsp?varcd=<varcd>&lang=EN.
  `<varcd>.PT.json` is the list of these answers, unchanged.
- **Download date**: {today}
- **Reference date**: 21 March 2011 (Censos 2011).
- **Licence**: INE's terms of use (cite "Fonte: INE"), as `../ine_census2021_religion/SOURCE.md`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files** (SHA-256):
{files}
"""


def get(url: str):
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=300)
            r.raise_for_status()
            return json.loads(r.content.decode("utf-8"))
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(10)


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, names = [], []
    for varcd, dims in INDICATORS.items():
        meta = get(f"{API}/pindicaMeta.jsp?varcd={varcd}&lang=EN")
        files.append(write(OUT / f"{varcd}.meta.json", meta))
        names.append(f"  - {varcd} — {meta[0]['IndicadorNome']} (last updated {meta[0]['DataUltimaAtualizacao']})")
        places = sorted(c[k][0]["cat_id"] for c in meta[0]["Dimensoes"]["Categoria_Dim"] for k in c
                        if k.startswith("Dim_Num2_") and re.fullmatch(r"\d{4}", c[k][0]["cat_id"]))
        if len(places) != 308:
            raise ValueError(f"{varcd}: {len(places)} municipalities")
        answers = []
        for place in ["PT"] + places:
            data = get(f"{API}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{YEAR}&Dim2={place}{dims}&lang=PT")
            if not data[0].get("Sucesso") or YEAR not in data[0]["Dados"]:
                raise RuntimeError(f"{varcd} {place}: no data: {str(data)[:300]}")
            answers.append(data)
        files.append(write(OUT / f"{varcd}.PT.json", answers))
        print(varcd, len(answers), "places")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(indicators="\n".join(names), api=API,
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
