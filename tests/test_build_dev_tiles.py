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
    assert props["properties"]["rows"] == [["DE1", "NUTS2024"]]
