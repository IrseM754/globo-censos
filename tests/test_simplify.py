"""Topology-preserving simplification (pipeline/simplify.py, Phase 0b R3)."""
import sys
from pathlib import Path

import shapely
from shapely.geometry import MultiPolygon, Polygon, box, mapping

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_tiles  # noqa: E402
from simplify import clean_coverage, drop_small_parts, simplify_coverage, simplify_features  # noqa: E402

# A wiggly shared border x = 1 + small zigzag, between a left and a right region.
_ZIG = [(1 + (0.01 if i % 2 else -0.01), i / 50) for i in range(51)]
LEFT = Polygon([(0, 0)] + _ZIG + [(0, 1)])
RIGHT = Polygon(_ZIG + [(2, 1), (2, 0)])


def _gap_area(geoms) -> float:
    """Area of the bounding box not covered by the union (slivers between neighbours)."""
    union = shapely.union_all(geoms)
    return shapely.envelope(union).area - union.area


def test_inputs_form_a_coverage():
    assert LEFT.is_valid and RIGHT.is_valid
    assert shapely.coverage_is_valid([LEFT, RIGHT])


def test_per_polygon_simplify_opens_gaps_but_coverage_simplify_does_not():
    naive = [LEFT.simplify(0.05), RIGHT.simplify(0.05)]
    assert not shapely.coverage_is_valid(naive) or _gap_area(naive) > 1e-6
    out = simplify_coverage([LEFT, RIGHT], 0.05)
    assert shapely.coverage_is_valid(out)
    assert abs(sum(g.area for g in out) - 2.0) < 1e-9  # no gap, no overlap
    assert shapely.get_num_coordinates(out).sum() < shapely.get_num_coordinates([LEFT, RIGHT]).sum()


def test_clean_coverage_closes_a_sliver_between_independently_generalised_neighbours():
    # a and b leave a 0.0004-wide sliver, closed above and below by c and d (an interior gap).
    a, b = box(0, 0, 1, 1), box(1.0004, 0, 2, 1)
    c, d = box(0, 1, 2, 2), box(0, -1, 2, 0)
    assert len(shapely.union_all([a, b, c, d]).interiors) == 1
    out = clean_coverage([a, b, c, d], gap_width=0.001)
    assert shapely.coverage_is_valid(out)
    union = shapely.union_all(out)
    assert union.geom_type == "Polygon" and len(union.interiors) == 0


def test_drop_small_parts_keeps_largest_and_big_islands():
    mp = MultiPolygon([box(0, 0, 1, 1), box(2, 2, 2.001, 2.001), box(3, 3, 3.5, 3.5)])
    out = drop_small_parts(mp, 1e-4)
    assert len(out.geoms) == 2 and abs(out.area - 1.25) < 1e-12
    assert drop_small_parts(box(0, 0, 0.001, 0.001), 1).area > 0  # a lone small polygon stays


def test_simplify_features_in_place():
    feats = [{"type": "Feature", "properties": {"id": i}, "geometry": mapping(g)} for i, g in enumerate([LEFT, RIGHT])]
    simplify_features(feats, 0.05)
    out = [shapely.geometry.shape(f["geometry"]) for f in feats]
    assert shapely.coverage_is_valid(out)


def test_tippecanoe_detects_shared_borders():
    assert "--detect-shared-borders" in build_tiles.TIPPECANOE_OPTIONS
