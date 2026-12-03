r"""Download Spain's 2001 census (INE, Censos de Población y Viviendas 2001) by nationality and country of birth, for
the timeline (QUESTIONS.md Q84).

INE's 2001 census query system (https://www.ine.es/censo/es/inicio.jsp, "Censos de Población y Viviendas 2001.
Resultados definitivos") builds tables on request; its export to PC-Axis is what is saved here, unchanged.
Geographic scope "Nacional", population "Todas las personas" (all residents, also in collective dwellings), unit
"Personas", no filters. Tables (rows x columns):
  PROVINCIA x PAIS      province of residence x country of nationality
  PROVINCIA x PAIS_LN   province of residence x country of birth
  CCAA x PAIS           autonomous community of residence x country of nationality
  CCAA x PAIS_LN        autonomous community of residence x country of birth
each in the Spanish edition (labels kept as published) and the English one (labels for the sidecar).
Municipalities are not downloaded: the system refuses country detail by municipality (statistical confidentiality:
"no se satisfacen las especificaciones programadas"); it only allows continents there.

Usage:  .venv\Scripts\python.exe pipeline/download_ine_spain_censo2001_timeline.py
Writes data/raw/espana/ine_censo2001_timeline/<ROWS>_<COLS>[_en].px + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import ssl
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

import certifi
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "espana" / "ine_censo2001_timeline"
BASE = "https://www.ine.es/censo"
COLLECTIVE = "MDDB.COLECTIVO_P1"   # Personas: Todas las personas
TABLES = [("PROVINCIA", "PAIS"), ("PROVINCIA", "PAIS_LN"), ("CCAA", "PAIS"), ("CCAA", "PAIS_LN")]
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
# www.ine.es sends only its own certificate, without the intermediate CA ("AC Componentes Informáticos" of FNMT-RCM),
# so Python cannot build the chain (browsers fetch the intermediate themselves from the certificate's AIA URL). The
# script does the same: it downloads that intermediate from the AIA URL and adds it to certifi's roots; the chain is
# still verified up to the trusted root "AC RAIZ FNMT-RCM" (TLS verification is never skipped).
INTERMEDIATE_URL = "http://www.cert.fnmt.es/certs/ACCOMP.crt"
# SHA-256 of that certificate (issuer AC RAIZ FNMT-RCM, valid to 24 Jun 2028), pinned because it is fetched over plain
# HTTP and then trusted: any other bytes are refused.
INTERMEDIATE_SHA256 = "f038421f07f20d63a20d3691e5a178ab8459ebe570c1647b7690554ef23876ab"

SOURCE_MD = """# INE (Spain) — Censos de Población y Viviendas 2001: nationality and country of birth (timeline)

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **System**: 2001 census query system, "Censos de Población y Viviendas 2001. Resultados definitivos"
  ({base}/es/inicio.jsp). Session: GET {base}/es/seleccion_colectivo.jsp?fType=1 (geographic scope "Nacional"),
  GET {base}/es/estructura.jsp?k={coll} (population "Todas las personas"), then the PC-Axis export
  POST {base}/PcAxis with `cache=false&k={coll}&_IDIOMA=<ES|EN>&s=1&m=SPERSONAS&r=<rows>&c=<columns>`.
- **Tables** (rows x columns; unit: persons; no filters):
{tables}
  `_en` files: the same tables in INE's English edition (labels only; figures identical, checked by the transform).
- **Reference date**: 1 November 2001 (census day).
- **Download date**: {today}
- **Licence / reuse**: INE open data, free reuse citing INE as the source (https://www.ine.es/dyngs/AYU/index.htm?cid=1304).
- **Not available**: country detail by municipality (refused by the system for statistical confidentiality).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files** (SHA-256):
{files}
"""


def ca_bundle() -> str:
    der = requests.get(INTERMEDIATE_URL, headers=HEADERS, timeout=60)
    der.raise_for_status()
    if hashlib.sha256(der.content).hexdigest() != INTERMEDIATE_SHA256:
        raise RuntimeError("FNMT intermediate certificate does not match the pinned SHA-256")
    pem = ssl.DER_cert_to_PEM_cert(der.content)
    f = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False, encoding="ascii")
    f.write(Path(certifi.where()).read_text(encoding="ascii", errors="ignore") + "\n" + pem)
    f.close()
    return f.name


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    s.verify = ca_bundle()
    for url in (f"{BASE}/es/seleccion_colectivo.jsp?fType=1", f"{BASE}/es/estructura.jsp?k={COLLECTIVE}"):
        s.get(url, timeout=120).raise_for_status()
    return s


def fetch(s: requests.Session, rows: str, cols: str, lang: str) -> bytes:
    data = {"cache": "false", "k": COLLECTIVE, "_IDIOMA": lang, "s": "1", "m": "SPERSONAS", "r": rows, "c": cols}
    for attempt in range(3):
        r = s.post(f"{BASE}/PcAxis", data=data, timeout=600,
                   headers={"Referer": f"{BASE}/{lang.lower()}/consulta.jsp"})
        r.raise_for_status()
        if r.content.startswith(b"AXIS-VERSION") and b"DATA=" in r.content:
            return r.content
        time.sleep(10)
    raise RuntimeError(f"{rows} x {cols} ({lang}): no PC-Axis file: {r.content[:200]!r}")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = session()
    files = []
    for rows, cols in TABLES:
        for lang, suffix in (("ES", ""), ("EN", "_en")):
            path = OUT / f"{rows}_{cols}{suffix}.px"
            path.write_bytes(fetch(s, rows, cols, lang))
            files.append(f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
            print(path.name, path.stat().st_size)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        base=BASE, coll=COLLECTIVE, tables="\n".join(f"  - {r} x {c}" for r, c in TABLES),
        today=date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
