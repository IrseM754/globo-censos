r"""Download Portugal's 2001 census (Statistics Portugal, INE, Censos 2001 - Resultados definitivos) workbooks for the
timeline (QUESTIONS.md Q84).

INE's database (BDD) has no 2001 indicator by nationality, place of birth or religion, so the figures come from the
published tables of the definitive results (one volume for Portugal and one per NUTS II region of 2002, each with an
XLS workbook of all its tables):
  Portugal          https://www.ine.pt/xurl/pub/133411   population workbook 06_Populacao.xls
  Região Norte      https://www.ine.pt/xurl/pub/377623   c_<region>.xls
  Região Centro     https://www.ine.pt/xurl/pub/377711
  Região Lisboa     https://www.ine.pt/xurl/pub/377750
  Região Alentejo   https://www.ine.pt/xurl/pub/377789
  Algarve           https://www.ine.pt/xurl/pub/377828
  Açores            https://www.ine.pt/xurl/pub/377867
  Madeira           https://www.ine.pt/xurl/pub/377906
Tables used by the transform: 6.06 (resident population by nationality), 6.07 (by naturalidade = country of birth),
6.48 (population aged 15+ by religion) and 6.06.1 (nationality by municipality, used only to read which
municipalities make up each 2002 NUTS III region).

Usage:  .venv\Scripts\python.exe pipeline/download_ine_portugal_census2001_timeline.py
Writes data/raw/portugal/ine_census2001_timeline/<name>.xls (as served) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "portugal" / "ine_census2001_timeline"
ATTACH = "https://www.ine.pt/ngt_server/attachfileu.jsp?look_parentBoui={boui}&att_display=n&att_download=y"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# file name -> (publication id, attachment id, volume)
FILES = {
    "portugal_06_populacao.xls": (133411, 483761175, "Resultados definitivos: Portugal (population tables)"),
    "norte.xls": (377623, 484855570, "Resultados definitivos: Região Norte"),
    "centro.xls": (377711, 484854085, "Resultados definitivos: Região Centro"),
    "lisboa.xls": (377750, 484792052, "Resultados Definitivos: Região Lisboa"),
    "alentejo.xls": (377789, 58521411, "Resultados definitivos: Região Alentejo"),
    "algarve.xls": (377828, 58520131, "Resultados definitivos: Algarve"),
    "acores.xls": (377867, 484794312, "Resultados definitivos: Açores"),
    "madeira.xls": (377906, 484789688, "Resultados Definitivos: Madeira"),
}

SOURCE_MD = """# Statistics Portugal (INE) — Censos 2001, definitive results: nationality, place of birth, religion (timeline)

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal).
- **Publication**: Censos 2001. XIV Recenseamento Geral da População. IV Recenseamento Geral da Habitação.
  Resultados definitivos (Lisboa: INE, 2002), national volume and one volume per NUTS II region (2002 division).
- **Files** (attachment URL {attach}; SHA-256):
{files}
- **Tables used**: 6.06 (resident population by age group, nationality and sex), 6.07 (... by naturalidade, i.e.
  country of birth), 6.48 (resident population aged 15 and over by answer to the religion question), 6.06.1
  (nationality by municipality: only its list of municipalities under each NUTS III region is used).
- **Reference date**: 12 March 2001 (census moment, 0h).
- **Download date**: {today}
- **Licence**: INE's terms of use (cite "Fonte: INE"), as `../ine_census2021_religion/SOURCE.md`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=300)
            r.raise_for_status()
            if not r.content.startswith(b"\xd0\xcf\x11\xe0"):
                raise ValueError(f"not an XLS workbook: {r.content[:100]!r}")
            return r.content
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(10)
    raise RuntimeError(url)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (pub, boui, title) in FILES.items():
        path = OUT / name
        path.write_bytes(get(ATTACH.format(boui=boui)))
        lines.append(f"  - `{name}` — {title}, https://www.ine.pt/xurl/pub/{pub}, attachment {boui} — "
                     f"{hashlib.sha256(path.read_bytes()).hexdigest()}")
        print(name, path.stat().st_size)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(attach=ATTACH, files="\n".join(lines),
                                                    today=date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
