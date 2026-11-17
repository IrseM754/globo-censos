"""Descarga datasets de Eurostat (API de difusion, sin clave) a data/raw/europa/eurostat_<dataset>/.

Uso: python download_eurostat.py cens_21cob_r3
"""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"


def download(dataset: str) -> Path:
    out = schema.RAW_DIR / "europa" / ("eurostat_" + dataset) / (dataset + ".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T"}
    r = requests.get(URL + dataset, params=params, timeout=300)
    r.raise_for_status()
    out.write_bytes(r.content)
    print(out, len(r.content), "bytes")
    return out


if __name__ == "__main__":
    for ds in sys.argv[1:] or ["cens_21cob_r3"]:
        download(ds)
