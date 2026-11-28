"""Region properties of the tiled development levels (pipeline/build_dev_tiles.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import build_dev_tiles  # noqa: E402


def test_columnar_keeps_feature_order_and_absent_properties():
    out = build_dev_tiles.columnar([{"region_id": "A", "name": "a"}, {"region_id": "B", "population": [5, 2025, "s"]}])
    assert out["columns"] == ["region_id", "name", "population"]
    assert out["rows"] == [["A", "a", None], ["B", None, [5, 2025, "s"]]]


def test_props_file_has_version_info_and_no_geometry(tmp_path):
    gj = {"type": "FeatureCollection", "default_version": "NUTS2024", "mode_versions": {"m": "NUTS2021"},
          "modes": ["m"],
          "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [1, 2]},
                        "properties": {"region_id": "DE1", "boundary_version": "NUTS2024"}}]}
    out = tmp_path / "x.props.json"
    build_dev_tiles.write_props(gj, out)
    props = json.loads(out.read_text(encoding="utf-8"))
    assert props["count"] == 1 and props["modes"] == ["m"] and props["default_version"] == "NUTS2024"
    assert props["mode_versions"] == {"m": "NUTS2021"}
    assert "coordinates" not in out.read_text(encoding="utf-8")
    assert props["properties"] == {"v": 2, "columns": {"region_id": {"k": "const", "value": "DE1"},
                                                       "boundary_version": {"k": "const", "value": "NUTS2024"}}}


def decode(col: dict, n: int) -> list:
    """What web/src/devdata.ts decodeColumn gives back."""
    k = col["k"]
    if k == "const":
        return [col["value"]] * n
    if k == "plain":
        return col["values"]
    if k == "dict":
        return [None if c is None else col["values"][c] for c in col["codes"]]
    if k == "sparse":
        out = [None] * n
        for i, v in zip(col["idx"], decode(col["of"], len(col["idx"]))):
            out[i] = v
        return out
    fields = [decode(f, n) for f in col["fields"]]
    return [None if all(f[i] is None for f in fields) else [f[i] for f in fields] for i in range(n)]


def test_encoded_columns_round_trip():
    n = 40
    props = [{"region_id": f"R{i}", "level": "LAU", "country": "AT" if i % 2 else "DE",
              "population": None if i % 5 == 0 else [100 + i, 2026 if i % 3 else 2025, "src/a" if i < 30 else "src/b"],
              **({"derived": True} if i == 7 else {})} for i in range(n)]
    enc = build_dev_tiles.encode_props(props)
    cols = enc["columns"]
    assert list(cols) == ["region_id", "level", "country", "population", "derived"]
    assert [cols[c]["k"] for c in cols] == ["plain", "const", "dict", "tuple", "sparse"]
    assert [f["k"] for f in cols["population"]["fields"]] == ["plain", "dict", "dict"]
    back = [{} for _ in range(n)]
    for name, col in cols.items():
        for i, v in enumerate(decode(col, n)):
            if v is not None:
                back[i][name] = v
    assert back == [{k: v for k, v in p.items() if v is not None} for p in props]
