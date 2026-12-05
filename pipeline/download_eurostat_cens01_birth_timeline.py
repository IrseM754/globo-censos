r"""Download Eurostat's 2001 census round by country of birth (cens_01nscbirth) for the countries that have no
country-of-birth figure near 2000 in the project, for the start of the timeline (QUESTIONS.md Q125).

Austria, Bulgaria, Greece, Italy, Romania and Slovakia: their own offices publish no machine-readable table of the
whole population by country of birth for the censuses of 2001/2002 (Austria: only language by citizenship and
"born in Austria" for Austrian citizens; Italy: ISTAT's digital library answers 403, QUESTIONS.md Q137; Romania:
the republished 2002 volumes only carry the ethnicity series; Greece, Bulgaria, Slovakia: no table on the offices'
sites). Eurostat holds what the national statistical institutes transmitted for the 2001 census round, national
level, every country of birth. The other countries of the dataset keep their own national sources.

Licence: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU): raw file versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_eurostat_cens01_birth_timeline.py
Also the same round by citizenship (cens_01nsctz) for Bulgaria and Romania, which have no citizenship figure
before their 2011 censuses in the project.

Writes data/raw/europa/eurostat_census2001_{birth,citizenship}_timeline/{<dataset>.json, SOURCE.md}.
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

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
HEADERS = {"User-Agent": "Mozilla/5.0 (census data pipeline)"}
# dataset -> (raw folder, countries, title, transform script)
DATASETS = {
    "cens_01nscbirth": ("eurostat_census2001_birth_timeline", ["AT", "BG", "EL", "IT", "RO", "SK"],
                        "Population by sex, age group and country of birth",
                        "transform_eurostat_cens01_birth_timeline.py"),
    # citizenship: Bulgaria and Romania have no figure by citizenship before their 2011 censuses in the project
    "cens_01nsctz": ("eurostat_census2001_citizenship_timeline", ["BG", "RO"],
                     "Population by sex, age group and country of citizenship",
                     "transform_eurostat_cens01_citizenship_timeline.py"),
}

SOURCE_MD = """# Eurostat — {dataset}: {title}, 2001 census round ({geos})

- **URL**: {url}
- **Query**: {params}
- **Download date**: {today} (dataset last updated by Eurostat {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU). Raw file versioned.
- **Reference date**: the national census of the 2001 round (Eurostat's time label is 2001 for every country):
  Austria 15 May 2001, Bulgaria 1 March 2001, Greece 18 March 2001, Italy 21 October 2001, Slovakia 26 May 2001,
  Romania 18 March 2002 (its total, 21 680 974, is that of the 2002 census, `romania/ins_census2002_timeline`).
  Figures transmitted to Eurostat by the national statistical institutes, national level, whole population (age
  TOTAL, sex T). Eurostat flags the totals of Austria and Romania "d" (definition differs, see metadata).
- **File** (SHA-256): `{dataset}.json` — {sha}
- **Use**: start of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/{transform}`.
"""


def main() -> int:
    for dataset, (folder, geos, title, transform) in DATASETS.items():
        out = schema.RAW_DIR / "europa" / folder
        out.mkdir(parents=True, exist_ok=True)
        url = API + dataset
        params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "PER", "geo": geos,
                  "time": "2001"}
        r = requests.get(url, params=params, timeout=300, headers=HEADERS)
        r.raise_for_status()
        d = json.loads(r.content.decode("utf-8"))
        if list(d["dimension"]["time"]["category"]["index"]) != ["2001"] \
                or sorted(d["dimension"]["geo"]["category"]["index"]) != geos:
            raise ValueError(f"{dataset}: unexpected years or countries in the answer")
        (out / f"{dataset}.json").write_bytes(r.content)
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            dataset=dataset, title=title, geos=", ".join(geos), url=url, params=params, transform=transform,
            today=date.today().isoformat(), updated=d.get("updated", "?"),
            sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
        print(out / f"{dataset}.json", len(r.content), "bytes;", len(d["value"]), "values")
    return 0


if __name__ == "__main__":
    sys.exit(main())
