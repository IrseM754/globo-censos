import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import e2e_smoke as e2e  # noqa: E402

EXPECTED = {"R1": {"culture__x": {"year": 2002, "source_id": "s/x",
                                  "cats": [["A", 0.75, 3.0], ["B", 0.25, 1.0]]}}}


def feat(rid, payload):
    return {"properties": {"region_id": rid, "culture__x": json.dumps(payload)}}


def test_identical_payload_passes():
    assert e2e.compare(EXPECTED, [feat("R1", EXPECTED["R1"]["culture__x"])]) == []


def test_missing_region_and_changed_value_are_reported():
    changed = {"year": 2002, "source_id": "s/x", "cats": [["A", 0.75, 3.0], ["B", 0.25, 2.0]]}
    errs = e2e.compare(EXPECTED, [feat("R1", changed), feat("R9", changed)])
    assert any("'B'" in e for e in errs)
    assert any("unexpected regions" in e for e in errs)
    assert e2e.compare(EXPECTED, []) == ["regions missing from the tiles: ['R1']"]


def test_header_zooms(tmp_path):
    p = tmp_path / "t.pmtiles"
    head = bytearray(127)
    head[:7], head[7], head[100], head[101] = b"PMTiles", 3, 0, 6
    p.write_bytes(bytes(head))
    assert e2e.header_zooms(p) == (0, 6)
