"""Tests for pipeline/transform_boundaries_gisco_lau.py helpers and its versioned outputs."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

from transform_boundaries_gisco_lau import NON_LATIN, eu_lau_code, round_coords  # noqa: E402


def test_eu_lau_code_uses_published_code_or_rebuilds_formula():
    assert eu_lau_code("EE", 141, "EE_0141") == "EE_0141"  # leading zero kept from published code
    assert eu_lau_code("MK", "MK00101", '=CONCATENATE(LEFT(A2,2),"_",B2)') == "MK_MK00101"
    assert eu_lau_code("MK", None, "=X") is None


def test_round_coords_and_script_detection():
    assert round_coords([[1.1234567, 2.0], [3.0, 4.9999999]]) == [[1.12346, 2.0], [3.0, 5.0]]
    assert NON_LATIN.search("Велес") and NON_LATIN.search("Λευκωσία")
    assert not NON_LATIN.search("Anija vald")


def test_versioned_catalog_and_correspondence_consistent():
    cat = ROOT / "data" / "boundaries" / "LAU2024.regions.csv"
    corr = ROOT / "data" / "boundaries" / "LAU2024.nuts2024.csv"
    with cat.open(encoding="utf-8") as fh:
        ids = {r["region_id"]: r for r in csv.DictReader(fh)}
    with corr.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert all(r["lau_id"] in ids for r in rows)
    mk = [r for r in rows if r["lau_id"].startswith("MK_")]
    assert len(mk) == 80 and len({r["nuts3"] for r in mk}) == 8
