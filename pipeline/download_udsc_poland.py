"""Download Poland's stock of valid residence documents of foreigners by citizenship and voivode office (UdSC).

Newest official figures on foreign residents in Poland (QUESTIONS.md Q58, Q67): the Office for Foreigners
(Urzad do Spraw Cudzoziemcow, UdSC) publishes on https://migracje.gov.pl/statystyki/ the number of persons holding a
**valid residence document** ("Aktualne dokumenty"), updated daily, through a public REST API (no key) behind its
Flutter statistics app. dane.gov.pl dataset 948 points to it, licence CC0 1.0.

What the stock covers (checked 2026-11-26 with groupBy=status): temporary residence, permanent residence, EU long-term
resident, subsidiary protection and refugee status only. It does **not** include temporary protection (Ukrainians
under the special act), registrations of EU/EEA citizens or their family members: it is a subset of foreign
residents, not all of them (see Q67). The regional key is the **issuing authority**: the 16 voivodes (one per
voivodeship) plus the Head of the Office (institution 810, second instance, not regional).

Saved as-is: stock by institution x country, by status, the country and institution dictionaries.

Usage:  .venv\\Scripts\\python.exe pipeline/download_udsc_poland.py
Writes data/raw/polska/udsc_statuses/*.json + SOURCE.md.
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

OUT = schema.RAW_DIR / "polska" / "udsc_statuses"
API = "https://migracje.gov.pl/wp-json/udscmap/v1"
QUERIES = {
    "statuses_by_institution_country.json":
        ("statuses/poland", {"fields": "total,institution,country", "groupBy": "institution,country",
                             "limit": 100000}),
    "statuses_by_status.json": ("statuses/poland", {"fields": "total,status", "groupBy": "status"}),
    "status.json": ("status", {"limit": 1000}),
    "country.json": ("country", {"limit": 1000}),
    "institution_voivodes.json": ("institution", {"authorityCode": "WOJ", "limit": 1000}),
    "institution_810.json": ("institution/810", {}),
}

SOURCE_MD = """# UdSC — valid residence documents of foreigners by citizenship and voivode office (Office for Foreigners, Poland)

- **Publisher**: Urząd do Spraw Cudzoziemców (UdSC, Office for Foreigners), Poland — statistics portal
  https://migracje.gov.pl/statystyki/ («Aktualne dokumenty» = persons holding a valid residence document).
- **API**: {api} (public WordPress REST API of the statistics app, no key). Queries: {queries}.
- **Catalogue**: dane.gov.pl dataset 948 «Wnioski decyzje oraz liczba aktualnych dokumentów pobytowych z zakresu
  migracji cudzoziemców» (https://dane.gov.pl/pl/dataset/948), update frequency daily, **licence CC0 1.0**.
- **Download date / reference date**: {today} (live stock of documents valid on the download day; the API gives no
  other reference date).
- **Coverage**: statuses present in the stock: {statuses}. Total {total:,} persons. **Not included**: temporary
  protection (ochrona czasowa), registration of EU citizens' stay and residence cards of EU citizens' family members
  — a subset of foreign residents (QUESTIONS.md Q67).
- **Regional key**: issuing authority — 16 voivodes (one per voivodeship, field `region`/`area` = ISO 3166-2:PL) and
  the Head of the Office (institution 810, second instance; only in the national total).
- **Files** (SHA-256):
{files}
- Transform: `pipeline/transform_udsc_poland.py` (nationality-mode variant, QUESTIONS.md Q67).
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "census-globe-pipeline"
    files = {}
    for name, (route, params) in QUERIES.items():
        r = s.get(f"{API}/{route}", params=params, timeout=300)
        r.raise_for_status()
        data = json.loads(r.content.decode("utf-8"))
        if not data:
            raise RuntimeError(f"empty answer for {route} {params}")
        path = OUT / name
        path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    status_names = {d["id"]: d["status"] for d in json.loads((OUT / "status.json").read_text(encoding="utf-8"))}
    by_status = json.loads((OUT / "statuses_by_status.json").read_text(encoding="utf-8"))
    by_ic = json.loads((OUT / "statuses_by_institution_country.json").read_text(encoding="utf-8"))
    total = sum(d["total"] for d in by_status)
    if sum(d["total"] for d in by_ic) != total:
        raise RuntimeError("institution x country stock does not add up to the status totals")
    statuses = "; ".join(f"{status_names.get(d['status'], d['status'])} ({d['total']:,})" for d in by_status)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=API, queries=", ".join(f"`{r}` {p}" for r, p in QUERIES.values()), today=date.today().isoformat(),
        statuses=statuses, total=total,
        files="\n".join(f"  - `{n}` — {h}" for n, h in files.items())), encoding="utf-8")
    print(f"{len(by_ic)} institution x country rows, total {total:,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
