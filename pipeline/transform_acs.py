"""ACS 5 años (raw, Table-Based Summary File) -> formato común largo (data/processed/).

Uso:  .venv\\Scripts\\python.exe pipeline/transform_acs.py [B03002 ...]   (sin args: todas las configuradas)

Lee data/raw/eeuu/acs5_2024/{acsdt5y2024-<tabla>.dat, ACS20245YR_Table_Shells.txt}
Escribe data/processed/eeuu_acs5_<tabla>.csv con los niveles county y state (Q3).

Las categorias son las hojas de la tabla con el nombre publicado por el Census (regla 3);
si la etiqueta es ambigua entre ramas, se antepone la de la rama padre tal cual se publica.
No se agrupa nada. Regiones de la geometria sin dato en la tabla -> categoria 'sin datos'.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

YEAR = 2024
RAW = schema.RAW_DIR / "eeuu" / f"acs5_{YEAR}"
BOUNDARY_VERSION = "CB2024"
SOURCE_ID = f"eeuu/acs5_{YEAR}"
LEVELS = {"county": "0500000US", "state": "0400000US"}  # prefijo de GEO_ID

# tabla -> (layer, variable, variables hoja que suman el total 001)
TABLES = {
    "B03002": {
        "layer": "culture",
        "variable": "race_hispanic_origin",
        # hojas: no hispanos por raza (003-009) + hispanos/latinos (012, total sin desglosar)
        "leaves": [3, 4, 5, 6, 7, 8, 9, 12],
        "total": 1,
    },
}


def load_labels(table: str) -> dict[int, tuple[str, int]]:
    """num -> (etiqueta, indentacion) desde Table_Shells."""
    out = {}
    with open(RAW / f"ACS{YEAR}5YR_Table_Shells.txt", encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("|")
            if parts[0] == table:
                out[int(parts[3].split("_")[1])] = (parts[4], int(parts[2]))
    return out


def category_names(labels: dict[int, tuple[str, int]], leaves: list[int]) -> dict[int, str]:
    """Etiqueta publicada; las hojas bajo un padre (indent 1) llevan 'Padre Hoja'."""
    names = {}
    for n in leaves:
        label, indent = labels[n]
        if indent >= 2:
            parent = next(labels[m][0] for m in range(n - 1, 0, -1) if labels[m][1] == indent - 1)
            label = f"{parent} {label}"
        names[n] = label.rstrip(":")
    return names


def transform(table: str) -> pd.DataFrame:
    cfg = TABLES[table]
    labels = load_labels(table)
    names = category_names(labels, cfg["leaves"])
    raw = pd.read_csv(RAW / f"acsdt5y{YEAR}-{table.lower()}.dat", sep="|", dtype=str)
    rows = []
    for level, prefix in LEVELS.items():
        sub = raw[raw["GEO_ID"].str.startswith(prefix)].copy()
        sub["region_id"] = sub["GEO_ID"].str[len(prefix):]
        total = pd.to_numeric(sub[f"{table}_E{cfg['total']:03d}"], errors="coerce")
        catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv", dtype=str)
        have = set(sub["region_id"])
        base = {"level": level, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                "layer": cfg["layer"], "variable": cfg["variable"], "source_id": SOURCE_ID}
        for i, rid in enumerate(sub["region_id"]):
            t = total.iloc[i]
            if pd.isna(t) or t <= 0:
                rows.append({**base, "region_id": rid, "category": schema.NO_DATA_CATEGORY,
                             "value": None, "share": None})
                continue
            for n in cfg["leaves"]:
                v = pd.to_numeric(sub[f"{table}_E{n:03d}"].iloc[i], errors="coerce")
                rows.append({**base, "region_id": rid, "category": names[n],
                             "value": v, "share": v / t})
        for rid in sorted(set(catalog["region_id"]) - have):
            rows.append({**base, "region_id": rid, "category": schema.NO_DATA_CATEGORY,
                         "value": None, "share": None})
    df = pd.DataFrame(rows)[schema.COLUMNS]
    # Solo regiones del catalogo (la tabla puede traer otras geografias con el mismo prefijo)
    valid = {lv: set(pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{lv}.regions.csv",
                                 dtype=str)["region_id"]) for lv in LEVELS}
    keep = [r in valid[l] for r, l in zip(df["region_id"], df["level"])]
    extra = (~pd.Series(keep)).sum()
    if extra:
        print(f"  aviso: {extra} filas de regiones fuera del catalogo {BOUNDARY_VERSION} descartadas")
    return df[keep]


def main(argv: list[str]) -> int:
    schema.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for table in argv or list(TABLES):
        df = transform(table)
        out = schema.PROCESSED_DIR / f"eeuu_acs5_{table}.csv"
        df.to_csv(out, index=False)
        print(f"Guardado: {out} ({len(df)} filas, {df['region_id'].nunique()} regiones)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
