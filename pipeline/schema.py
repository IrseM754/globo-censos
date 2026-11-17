"""Esquema del formato común largo (ver CLAUDE.md)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
RAW_DIR = ROOT / "data" / "raw"

COLUMNS = [
    "region_id", "level", "boundary_version", "year", "layer",
    "variable", "category", "value", "share", "source_id",
]
LAYERS = ("culture", "religion", "language")
# Marca explícita de hueco: una fila por (región, capa, variable, año) con esta
# categoría, value/share vacíos. Nunca se estima (regla 3).
NO_DATA_CATEGORY = "sin datos"
SHARE_TOLERANCE = 0.005
KEY_COLS = ["region_id", "layer", "variable", "year"]

DTYPES = {
    "region_id": "string", "level": "string", "boundary_version": "string",
    "year": "Int64", "layer": "string", "variable": "string",
    "category": "string", "value": "Float64", "share": "Float64",
    "source_id": "string",
}


def read_table(path: Path) -> pd.DataFrame:
    """Lee un CSV o Parquet del formato común con los tipos esperados."""
    path = Path(path)
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    return coerce(df)


def coerce(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas: {missing}")
    out = df[COLUMNS].copy()
    for col, dt in DTYPES.items():
        if dt in ("Int64", "Float64"):
            out[col] = pd.to_numeric(out[col], errors="coerce").astype(dt)
        else:
            out[col] = out[col].astype(dt)
    return out
