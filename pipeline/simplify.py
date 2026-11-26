"""Topology-preserving cleaning and simplification of polygon coverages (Phase 0b, R3).

A level's regions form a *coverage*: polygons that do not overlap and whose shared borders
have identical vertices. Simplifying each polygon on its own (shapely `simplify`, ArcGIS
`maxAllowableOffset`) moves the two copies of a shared border differently and opens slivers
or overlaps between neighbours. Here every border is simplified once for both sides:

  clean_coverage     GEOS CoverageCleaner: snaps nearly-coincident vertices, removes
                     overlaps and (optionally) gaps narrower than `gap_width`, so shared
                     borders become identical. For sources generalised per polygon.
  simplify_coverage  GEOS CoverageSimplifier (Visvalingam-Whyatt on shared edges): the
                     result is still a valid coverage, with no gaps between neighbours.

Both need GEOS >= 3.14 (shapely 2.2). Tiles get the same guarantee from tippecanoe's
`--detect-shared-borders` (build_tiles.py), which simplifies per zoom level.
"""
from __future__ import annotations

from collections.abc import Sequence

import shapely
from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry


def _polygonal(g: BaseGeometry) -> BaseGeometry:
    """Keep only the polygonal parts (cleaning can leave stray lines/points)."""
    if g is None or g.is_empty or g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.union_all(parts) if parts else shapely.Polygon()


def clean_coverage(geoms: Sequence[BaseGeometry], gap_width: float = 0.0) -> list[BaseGeometry]:
    """Make a near-coverage an exact coverage (identical shared borders, no overlaps)."""
    out = shapely.coverage_clean(list(geoms), gap_width=gap_width)
    return [_polygonal(g) for g in out]


def simplify_coverage(geoms: Sequence[BaseGeometry], tolerance: float) -> list[BaseGeometry]:
    """Simplify a coverage keeping shared borders shared (no gaps or overlaps)."""
    if not geoms:
        return []
    return list(shapely.coverage_simplify(list(geoms), tolerance))


def drop_small_parts(g: BaseGeometry, min_area: float) -> BaseGeometry:
    """Drop the polygon parts (islets) smaller than `min_area`, always keeping the largest one.

    Display-only thinning for development GeoJSON (Canada's Arctic coast has ~150 000 islets
    below 1e-5 square degrees, 0.008 % of its area); islets are not shared borders, so no gap
    opens between neighbours."""
    if min_area <= 0 or g.geom_type != "MultiPolygon":
        return g
    parts = sorted(g.geoms, key=lambda p: p.area, reverse=True)
    kept = [parts[0]] + [p for p in parts[1:] if p.area >= min_area]
    return kept[0] if len(kept) == 1 else shapely.MultiPolygon(kept)


def simplify_features(features: list[dict], tolerance: float, min_part_area: float = 0.0) -> None:
    """In place: coverage-simplify the geometries of GeoJSON features (one coverage), after
    optionally dropping islets smaller than `min_part_area` (square degrees)."""
    if not features:
        return
    geoms = [drop_small_parts(shape(f["geometry"]), min_part_area) for f in features]
    # A few source polygons are invalid (e.g. three German municipalities of the GISCO LAU 2024 file, collapsed rings)
    # and make GEOS coverage simplification fail: repair those, keeping their polygonal parts.
    geoms = [g if g.is_valid else _polygonal(shapely.make_valid(g)) for g in geoms]
    out = simplify_coverage(geoms, tolerance)
    for f, g in zip(features, out):
        if not g.is_empty:
            f["geometry"] = mapping(g)
