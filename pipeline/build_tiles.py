"""Geometría + datos (formato común) -> GeoJSON -> PMTiles (tippecanoe en Docker).

Uso:
  .venv\\Scripts\\python.exe pipeline/build_tiles.py GEOMETRIA.geojson DATOS.csv SALIDA.pmtiles [--geojson-only]

Por cada modo (layer, variable) la feature recibe la propiedad "<layer>__<variable>"
con un JSON {"year":..,"source_id":..,"cats":[[categoria, share, value], ...]} ordenado
por share descendente y con el desglose COMPLETO tal como lo publica el censo.
Si la región no tiene datos para un modo, la propiedad queda ausente o con "nodata": true
(el frontend la pinta gris rayado). Nunca se estima.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402


def mode_key(layer: str, variable: str) -> str:
    return f"{layer}__{variable}"


def mode_properties(df: pd.DataFrame) -> dict[str, dict[str, dict]]:
    """{region_id: {mode_key: payload}}. Usa el año más reciente por (región, modo)."""
    out: dict[str, dict[str, dict]] = {}
    df = schema.coerce(df)
    for (rid, layer, var), g in df.groupby(["region_id", "layer", "variable"]):
        g = g[g["year"] == g["year"].max()]
        sid, year = str(g["source_id"].iloc[0]), int(g["year"].iloc[0])
        if (g["category"] == schema.NO_DATA_CATEGORY).any():
            payload = {"year": year, "source_id": sid, "nodata": True}
        else:
            g = g.sort_values("share", ascending=False)
            cats = [[c, float(s), float(v)] for c, s, v in
                    zip(g["category"], g["share"], g["value"])]
            payload = {"year": year, "source_id": sid, "cats": cats}
        out.setdefault(str(rid), {})[mode_key(layer, var)] = payload
    return out


def build_geojson(geometry: dict, df: pd.DataFrame, id_field: str = "region_id") -> dict:
    props = mode_properties(df)
    feats = []
    for f in geometry["features"]:
        p = dict(f.get("properties") or {})
        rid = str(p.get(id_field))
        for k, payload in props.get(rid, {}).items():
            p[k] = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        feats.append({"type": "Feature", "geometry": f["geometry"], "properties": p})
    return {"type": "FeatureCollection", "features": feats}


def run_tippecanoe(geojson: Path, out: Path, layer_name: str = "regions") -> None:
    """tippecanoe vía imagen Docker `tippecanoe` (ver CLAUDE.md)."""
    probe = subprocess.run(["docker", "info"], capture_output=True)
    if probe.returncode != 0:
        raise RuntimeError("Docker no está disponible (docker info falla); ver PROGRESS.md Fase 0")
    work = geojson.parent.resolve()
    cmd = ["docker", "run", "--rm", "-v", f"{work}:/work", "tippecanoe", "tippecanoe",
           "-o", f"/work/{out.name}", "-l", layer_name, "-zg", "--force",
           "--drop-densest-as-needed", "--coalesce-densest-as-needed",
           f"/work/{geojson.name}"]
    subprocess.run(cmd, check=True)
    if out.parent.resolve() != work:
        (work / out.name).replace(out)


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 3:
        print(__doc__)
        return 2
    geom_path, data_path, out_path = map(Path, args)
    geometry = json.loads(geom_path.read_text(encoding="utf-8"))
    gj = build_geojson(geometry, schema.read_table(data_path))
    gj_path = out_path.with_suffix(".geojson")
    gj_path.parent.mkdir(parents=True, exist_ok=True)
    gj_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"GeoJSON: {gj_path} ({len(gj['features'])} features)")
    if "--geojson-only" not in argv:
        run_tippecanoe(gj_path, out_path)
        print(f"PMTiles: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
