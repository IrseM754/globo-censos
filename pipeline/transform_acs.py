"""ACS 5 años (raw, Table-Based Summary File) -> formato común largo (data/processed/).

Uso:  .venv\\Scripts\\python.exe pipeline/transform_acs.py [B03002 ...]   (sin args: todas las configuradas)

Lee data/raw/eeuu/acs5_2024/{acsdt5y2024-<tabla>.dat, ACS20245YR_Table_Shells.txt}
Escribe data/processed/eeuu_acs5_<tabla>.{csv,parquet} con los niveles county y state (Q3).

Las categorias son las hojas de la tabla con el nombre publicado por el Census (regla 3),
precedidas de la cadena de ramas padre tal cual se publican. No se agrupa nada.
Regiones de la geometria sin dato (total vacio o 0) -> categoria 'sin datos'.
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
TOTAL = 1

# tabla -> configuracion. "leaves": lista explicita de variables hoja o "auto" (toda fila cuya
# siguiente fila no es mas profunda). "fmt": csv|parquet (parquet para tablas grandes).
TABLES = {
    "B03002": {
        "layer": "culture",
        "variable": "race_hispanic_origin",
        # no hispanos por raza (003-009, 009 sin desglosar) + hispanos/latinos (012, total sin desglosar)
        "leaves": [3, 4, 5, 6, 7, 8, 9, 12],
        "fmt": "csv",
    },
    "B04006": {
        # Ascendencia: una persona puede declarar hasta dos; B04006_001 es la poblacion total y
        # las hojas suman MAS que eso (respuestas, no personas) -> share = respuestas / suma de
        # respuestas publicadas (suma 1). Las cifras `value` son las publicadas, intactas.
        "layer": "culture",
        "variable": "ancestry",
        "share_base": "leaf_sum",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "B05006": {
        # Poblacion nacida en el extranjero por pais de nacimiento (universo: solo extranjeros;
        # los nacidos en EE. UU. no figuran en la tabla). En condados pequenos las hojas publicadas
        # no suman exactamente B05006_001 (ruido de muestreo/controles ACS) -> share = valor /
        # suma de hojas publicadas; `value` intacto.
        "layer": "culture",
        "share_base": "leaf_sum",
        "variable": "foreign_born_place_of_birth",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "C16001": {
        # Lengua hablada en casa, poblacion de 5+ anos. Categorias = filas de nivel 1 publicadas
        # (cada lengua/grupo de lenguas con su total); se omite el subdesglose por dominio del
        # ingles (nivel 2), que no es una lengua. No se agrupa nada.
        # B16001 (mas detallada, ~40 lenguas) solo trae datos a nivel estado: los condados vienen
        # vacios, por eso se usa C16001 que cubre condado y estado.
        "layer": "language",
        "variable": "language_at_home",
        "leaves": [2, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36],
        "fmt": "csv",
    },
    "B05001": {
        # Estatus de ciudadania (nativity and citizenship status). NO es nacionalidad por pais: el
        # Census no publica ciudadania por pais a nivel condado/estado (B05002/B05007 solo
        # nacidos en el extranjero). Particion exhaustiva de la poblacion total.
        "layer": "culture",
        "variable": "citizenship",
        "leaves": "auto",
        "fmt": "csv",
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


def auto_leaves(labels: dict[int, tuple[str, int]]) -> list[int]:
    nums = sorted(labels)
    return [n for i, n in enumerate(nums)
            if n != TOTAL and (i + 1 == len(nums) or labels[nums[i + 1]][1] <= labels[n][1])]


def category_names(labels: dict[int, tuple[str, int]], leaves: list[int]) -> dict[int, str]:
    """Etiqueta publicada precedida de la cadena de ramas padre (tal cual se publican)."""
    names = {}
    for n in leaves:
        label, indent = labels[n]
        chain = [label.rstrip(":")]
        want = indent - 1
        for m in range(n - 1, 0, -1):
            if want >= 1 and labels[m][1] == want:
                chain.append(labels[m][0].rstrip(":"))
                want -= 1
        names[n] = ": ".join(reversed(chain))
    return names


def transform(table: str) -> pd.DataFrame:
    cfg = TABLES[table]
    labels = load_labels(table)
    leaves = auto_leaves(labels) if cfg["leaves"] == "auto" else cfg["leaves"]
    names = category_names(labels, leaves)
    assert len(set(names.values())) == len(leaves), "nombres de categoria duplicados"
    tcol = f"{table}_E{TOTAL:03d}"
    lcols = [f"{table}_E{n:03d}" for n in leaves]
    raw = pd.read_csv(RAW / f"acsdt5y{YEAR}-{table.lower()}.dat", sep="|", dtype=str,
                      usecols=["GEO_ID", tcol] + lcols)
    frames = []
    for level, prefix in LEVELS.items():
        sub = raw[raw["GEO_ID"].str.startswith(prefix)].copy()
        sub["region_id"] = sub["GEO_ID"].str[len(prefix):]
        catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv", dtype=str)
        valid = set(catalog["region_id"])
        extra = (~sub["region_id"].isin(valid)).sum()
        if extra:
            print(f"  aviso: {extra} regiones {level} fuera del catalogo {BOUNDARY_VERSION} descartadas")
        sub = sub[sub["region_id"].isin(valid)].reset_index(drop=True)
        if cfg.get("share_base") == "leaf_sum":
            total = sub[lcols].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
        else:
            total = pd.to_numeric(sub[tcol], errors="coerce")
        ok = total.notna() & (total > 0)
        wide = sub.loc[ok, ["region_id"] + lcols].copy()
        wide.columns = ["region_id"] + [names[n] for n in leaves]
        long = wide.melt(id_vars="region_id", var_name="category", value_name="value")
        long["value"] = pd.to_numeric(long["value"], errors="coerce")
        long["share"] = long["value"] / long["region_id"].map(dict(zip(sub.loc[ok, "region_id"], total[ok])))
        nodata_ids = sorted(valid - set(sub.loc[ok, "region_id"]))
        nodata = pd.DataFrame({"region_id": nodata_ids, "category": schema.NO_DATA_CATEGORY,
                               "value": float("nan"), "share": float("nan")})
        part = pd.concat([long, nodata], ignore_index=True)
        part["level"] = level
        part["boundary_version"] = BOUNDARY_VERSION
        part["year"] = YEAR
        part["layer"] = cfg["layer"]
        part["variable"] = cfg["variable"]
        part["source_id"] = SOURCE_ID
        frames.append(part)
    return pd.concat(frames, ignore_index=True)[schema.COLUMNS]


def main(argv: list[str]) -> int:
    schema.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for table in argv or list(TABLES):
        df = transform(table)
        out = schema.PROCESSED_DIR / f"eeuu_acs5_{table}.{TABLES[table]['fmt']}"
        if out.suffix == ".parquet":
            schema.coerce(df).to_parquet(out, index=False)
        else:
            df.to_csv(out, index=False)
        print(f"Guardado: {out} ({len(df)} filas, {df['region_id'].nunique()} regiones, "
              f"{out.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
