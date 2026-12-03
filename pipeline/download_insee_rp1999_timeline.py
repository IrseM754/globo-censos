r"""Download INSEE's 1999 population census tables on nationality and immigration by region (France), for the first
step of the timeline (QUESTIONS.md Q125: the last official figures up to 2000).

"Population immigrée et population étrangère en 1999" (Insee Résultats, Recensement de la population 1999,
exploitation complémentaire), section "Localisation des populations":

  rp99pipe_l1.xls     L1    population by sex, region of residence, place of birth and nationality
  rp99pipe_cd-l2.xls  CD-L2 immigrants by sex, region of residence and detailed country of birth
  rp99pipe_cd-l3.xls  CD-L3 foreigners by sex, region of residence and detailed nationality

Metropolitan France and its 22 regions of 1999 (= the NUTS 2 units of metropolitan France in NUTS 2024). The
publication has no table by department or commune with countries, and none for the overseas departments.

Licence: Licence Ouverte / Open Licence 2.0 (Etalab).

Writes  data/raw/france/insee_rp1999_timeline/*.xls + SOURCE.md
Usage:  .venv\Scripts\python.exe pipeline/download_insee_rp1999_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.insee.fr/fr/statistiques/2118516?sommaire=2118522"
BASE = "https://www.insee.fr/fr/statistiques/fichier/2118516"
RAW = schema.RAW_DIR / "france" / "insee_rp1999_timeline"
UA = {"User-Agent": "Mozilla/5.0 (data pipeline)"}
FILES = {
    "rp99pipe_l1.xls": "L1 – Population selon le sexe, la région de résidence, le lieu de naissance et la nationalité",
    "rp99pipe_cd-l2.xls": "CD-L2 – Immigrés selon le sexe, la région de résidence et le pays de naissance détaillé",
    "rp99pipe_cd-l3.xls": "CD-L3 – Étrangers selon le sexe, la région de résidence et la nationalité détaillée",
}

SOURCE_MD = """# INSEE — Recensement de la population 1999: nationality and immigration by region (timeline)

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), «Population immigrée et
  population étrangère en 1999» (Insee Résultats; Recensement de la population 1999, exploitation complémentaire),
  section «Localisation des populations».
- **Page**: {page}
- **Download date**: {downloaded}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, recensement de la population 1999,
  exploitation complémentaire.
- **Reference date**: 8 March 1999 (census day).
- **Territory**: metropolitan France ("ENSEMBLE") and its 22 regions of 1999, which are the NUTS 2 units of
  metropolitan France in NUTS 2024 (unchanged territories). No overseas departments, no departments or communes.
- **Use**: first step of the timeline (QUESTIONS.md Q125).
- **Reproduce**: `pipeline/download_insee_rp1999_timeline.py`, then `pipeline/transform_insee_rp1999_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, title in FILES.items():
        r = requests.get(f"{BASE}/{name}", headers=UA, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"\xd0\xcf\x11\xe0"):
            raise RuntimeError(f"{name}: not an Excel workbook")
        (RAW / name).write_bytes(r.content)
        lines.append(f"  - `{name}`: {title} — {BASE}/{name} ({len(r.content)} bytes, "
                     f"SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content))
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, downloaded=dt.date.today().isoformat(),
                                                    files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
