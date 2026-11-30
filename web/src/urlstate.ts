/**
 * The view in the address bar, so a link can be shared or bookmarked and a reload keeps the view. Pure module.
 *
 * Hash parameters (URL fragment, never sent to a server):
 *   mode   map mode (variable type, MODE_KINDS)
 *   var    variant picked inside the mode (a mode key); absent = each country's main variable
 *   level  detail level (WORLD_LEVELS id); absent = the default level
 *   region region whose panel is open, as `<file>:<region_id>` (file = level file stem of that region)
 *   year   timeline year (Q84): figures valid as of that year; absent = today's view; "latest" = timeline open at today
 *   map    zoom/lat/lng, written and read by MapLibre itself (`hash: "map"`); kept untouched here
 * Unknown or invalid values are ignored, so an old or edited link still opens the map.
 */

export interface ViewState {
  mode?: string;
  variant?: string;
  level?: string;
  region?: { file: string; id: string };
  /** Timeline year, or "latest" (timeline open, newest figures). */
  year?: number | "latest";
}

export interface Valid {
  modes: readonly string[];
  /** Variant keys allowed for a mode. */
  variants: (mode: string) => readonly string[];
  levels: readonly string[];
}

function params(hash: string): URLSearchParams {
  return new URLSearchParams(hash.replace(/^#/, ""));
}

export function readState(hash: string, valid: Valid): ViewState {
  const p = params(hash);
  const out: ViewState = {};
  const mode = p.get("mode");
  if (mode && valid.modes.includes(mode)) {
    out.mode = mode;
    const variant = p.get("var");
    if (variant && valid.variants(mode).includes(variant)) out.variant = variant;
  }
  const level = p.get("level");
  if (level && valid.levels.includes(level)) out.level = level;
  const region = p.get("region");
  const m = region?.match(/^([a-z0-9_]+):(.+)$/i);
  if (m) out.region = { file: m[1], id: m[2] };
  const year = p.get("year");
  if (year === "latest") out.year = "latest";
  else if (year && /^(19|20)\d\d$/.test(year)) out.year = Number(year);
  return out;
}

/** The hash with the view written in, other parameters (MapLibre's `map`) kept. Defaults are left out. */
export function writeState(hash: string, state: ViewState, defaults: { mode: string; level: string }): string {
  const p = params(hash);
  const set = (k: string, v: string | undefined): void => (v ? p.set(k, v) : p.delete(k));
  set("mode", state.mode && state.mode !== defaults.mode ? state.mode : undefined);
  set("var", state.variant);
  set("level", state.level && state.level !== defaults.level ? state.level : undefined);
  set("region", state.region ? `${state.region.file}:${state.region.id}` : undefined);
  set("year", state.year === undefined ? undefined : String(state.year));
  // MapLibre writes "map=2/40/-30" with literal slashes; URLSearchParams would escape them.
  const s = p.toString().replace(/%2F/gi, "/").replace(/%3A/gi, ":");
  return s ? `#${s}` : "";
}
