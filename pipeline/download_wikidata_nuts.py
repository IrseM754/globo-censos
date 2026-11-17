"""Download English labels of NUTS regions from Wikidata (property P605, NUTS code).

Usage:  .venv\\Scripts\\python.exe pipeline/download_wikidata_nuts.py

Writes:
  data/raw/wikidata/nuts_labels/nuts_labels_en.json   (SPARQL JSON result, untransformed)
  data/raw/wikidata/nuts_labels/SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "wikidata" / "nuts_labels"
URL = "https://query.wikidata.org/sparql"
FILENAME = "nuts_labels_en.json"
QUERY = """SELECT ?code ?label WHERE {
  ?item wdt:P605 ?code .
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}"""

SOURCE_MD = """# Wikidata — English labels of NUTS regions

- **URL**: {url} (SPARQL endpoint; query below)
- **Download date**: {fecha}
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date; codes are NUTS identifiers (P605)
  and are matched against `NUTS_ID` of the NUTS2024 boundaries.
- **Use**: English exonyms (`name_en`) for regions; the official name stays in `name`.

```sparql
{query}
```
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    resp = requests.get(
        URL, params={"query": QUERY, "format": "json"},
        headers={"User-Agent": "census-globe-pipeline/0.1", "Accept": "application/sparql-results+json"},
        timeout=180)
    resp.raise_for_status()
    out_path = OUT_DIR / FILENAME
    out_path.write_bytes(resp.content)
    print(f"Saved: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, fecha=date.today().isoformat(), query=QUERY),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
