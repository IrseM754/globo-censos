"""pipeline/prune_site_for_prototype.py: excluded sources are blanked, everything else is kept."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import prune_site_for_prototype as prune  # noqa: E402


def test_blank_excluded_rows_only():
    encoded = {"v": 2, "names": ["A"], "sources": ["eeuu/asarb_usrc2020", "eeuu/acs5_2024"],
               "rows": [[2020, 0, [0, 5]], [2024, 1, [0, 7]], None, [2020, 0]]}
    assert prune.blank_excluded(encoded, ("eeuu/asarb_",)) == 2
    assert encoded["rows"] == [None, [2024, 1, [0, 7]], None, None]


def test_prune_site(tmp_path):
    dev = tmp_path / "dev"
    (dev / "us_nation").mkdir(parents=True)
    (dev / "us_nation.geojson").write_text("{}", encoding="utf-8")
    (dev / "world_admin0.geojson").write_text("{}", encoding="utf-8")
    (dev / "us_nation.pmtiles").write_bytes(b"x")
    mode = dev / "us_nation" / "religion__religious_adherents.json"
    mode.write_text(json.dumps({"v": 2, "names": ["A"], "sources": ["eeuu/asarb_usrc2020"],
                                "rows": [[2020, 0, [0, 5]]]}), encoding="utf-8")
    cfg = {"excluded_source_prefixes": ["eeuu/asarb_"], "keep_geojson": ["world_admin0.geojson"], "drop_dirs": []}
    stats = prune.prune(tmp_path, cfg)
    assert stats["geojson_removed"] == 1 and stats["rows_blanked"] == 1
    assert not (dev / "us_nation.geojson").exists()
    assert (dev / "world_admin0.geojson").exists() and (dev / "us_nation.pmtiles").exists()
    assert json.loads(mode.read_text(encoding="utf-8"))["rows"] == [None]
    assert prune.remaining_excluded(tmp_path, cfg) == 0


def test_config_lists_prefixes():
    cfg = prune.load_config()
    assert cfg["excluded_source_prefixes"] and "world_admin0.geojson" in cfg["keep_geojson"]
