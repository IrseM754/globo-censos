"""Validador del formato común. Obligatorio antes de cada commit con datos.

Uso:  .venv\\Scripts\\python.exe pipeline/validate.py [ficheros...]
Sin argumentos valida todo data/processed/*.csv|parquet (si no hay nada, OK).

Convenciones:
- source_id = "<pais>/<fuente>" -> data/raw/<pais>/<fuente>/SOURCE.md
- Catálogo de regiones de geometría: data/boundaries/*.regions.csv con columnas
  boundary_version, level, region_id.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402


def load_region_catalog(boundaries_dir: Path = schema.BOUNDARIES_DIR) -> dict:
    """{(boundary_version, level): set(region_id)} desde *.regions.csv."""
    catalog: dict = {}
    if not Path(boundaries_dir).is_dir():
        return catalog
    for f in sorted(Path(boundaries_dir).glob("*.regions.csv")):
        df = pd.read_csv(f, dtype=str)
        for (bv, lv), g in df.groupby(["boundary_version", "level"]):
            catalog.setdefault((bv, lv), set()).update(g["region_id"])
    return catalog


def validate(df: pd.DataFrame, catalog: dict | None = None,
             raw_dir: Path = schema.RAW_DIR) -> list[str]:
    """Devuelve la lista de errores (vacía = válido)."""
    errors: list[str] = []
    try:
        df = schema.coerce(df)
    except ValueError as e:
        return [str(e)]
    if df.empty:
        return errors

    for col in ["region_id", "level", "boundary_version", "year", "layer",
                "variable", "category", "source_id"]:
        n = int(df[col].isna().sum())
        if n:
            errors.append(f"{n} filas con '{col}' vacío")
    bad_layer = set(df["layer"].dropna()) - set(schema.LAYERS)
    if bad_layer:
        errors.append(f"capas no válidas: {sorted(bad_layer)}")

    nodata = df["category"] == schema.NO_DATA_CATEGORY
    data = df[~nodata]

    if data["value"].isna().any() or data["share"].isna().any():
        errors.append("filas con datos sin 'value' o 'share'")
    if ((data["share"] < 0) | (data["share"] > 1)).any():
        errors.append("share fuera de [0, 1]")
    if (data["value"] < 0).any():
        errors.append("value negativo")
    if df[nodata][["value", "share"]].notna().any().any():
        errors.append("rows 'no data' with value/share rellenos (no se estima)")

    dup_cols = ["region_id", "layer", "variable", "year", "category"]
    dups = df.duplicated(dup_cols, keep=False)
    if dups.any():
        errors.append(f"{int(dups.sum())} filas duplicadas en {dup_cols}")

    sums = data.groupby(schema.KEY_COLS, dropna=False)["share"].sum()
    for key, s in sums[(sums - 1).abs() > schema.SHARE_TOLERANCE].items():
        errors.append(f"proporciones suman {s:.4f} != 1 en {key}")

    for sid in sorted(set(df["source_id"].dropna())):
        parts = str(sid).split("/")
        if len(parts) != 2 or not all(parts) or ".." in parts:
            errors.append(f"source_id '{sid}' no tiene la forma <pais>/<fuente>")
        elif not (Path(raw_dir) / parts[0] / parts[1] / "SOURCE.md").is_file():
            errors.append(f"falta SOURCE.md para source_id '{sid}'")

    if catalog is not None:
        for (bv, lv), g in df.groupby(["boundary_version", "level"]):
            valid = catalog.get((bv, lv))
            if valid is None:
                errors.append(f"sin catálogo de regiones para ({bv}, {lv})")
                continue
            unknown = set(g["region_id"]) - valid
            if unknown:
                errors.append(f"{len(unknown)} region_id no válidos en ({bv}, {lv}): "
                              f"{sorted(unknown)[:5]}")
            for (layer, var, year), gg in g.groupby(["layer", "variable", "year"]):
                missing = valid - set(gg["region_id"])
                if missing:
                    errors.append(f"{len(missing)} regions with neither data nor a 'no data' mark in "
                                  f"({bv}, {lv}, {layer}, {var}, {year}): {sorted(missing)[:5]}")
    return errors


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or sorted(
        p for p in schema.PROCESSED_DIR.glob("*") if p.suffix in (".csv", ".parquet"))
    if not files:
        print("validate: no hay ficheros en data/processed (OK)")
        return 0
    catalog = load_region_catalog()
    failed = False
    for f in files:
        errs = validate(schema.read_table(f), catalog)
        if errs:
            failed = True
            print(f"FALLO {f}:")
            for e in errs:
                print("  -", e)
        else:
            print(f"OK {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
