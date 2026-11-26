/**
 * Overlapping boundary versions in one development GeoJSON (pure, no MapLibre / DOM).
 *
 * The European NUTS levels carry two geometries: NUTS 2021 for the Eurostat Census 2021 hub
 * tables (their own classification, never recoded) and NUTS 2024 for the national sources.
 * pipeline/build_dev_geojson.py then adds `default_version` and `mode_versions` to the
 * collection; only the features of the current mode's version are drawn.
 */

export interface VersionedFeature {
  properties: Record<string, unknown> | null;
}

export interface VersionedCollection<F extends VersionedFeature> {
  features: F[];
  default_version?: string;
  mode_versions?: Record<string, string>;
}

/** Boundary version drawn for a mode, or null when the collection has a single geometry. */
export function versionFor(col: VersionedCollection<VersionedFeature>, modeKey: string): string | null {
  if (!col.mode_versions) return null;
  return col.mode_versions[modeKey] ?? col.default_version ?? null;
}

/** Features to draw for a mode. */
export function visibleFeatures<F extends VersionedFeature>(col: VersionedCollection<F>, modeKey: string): F[] {
  const v = versionFor(col, modeKey);
  if (v === null) return col.features;
  // Features without a version (pipeline COMPLEMENTARY_VERSIONS: regions outside NUTS) complete every version.
  return col.features.filter((f) => f.properties?.boundary_version == null || f.properties.boundary_version === v);
}
