/**
 * Model of the "Sources & methodology" page (pure, no DOM).
 *
 * The source list comes from src/generated/sources.json, written by pipeline/build_sources_page.py
 * from the SOURCE.md files and the processed data (never typed by hand, rule 1).
 */

export interface SourceEntry {
  source_id: string;
  title: string;
  downloaded?: string;
  licence?: string;
  reference?: string;
  url?: string;
  raw_versioned?: boolean;
  variables?: string[];
  levels?: string[];
  years?: string[];
  boundary_versions?: string[];
}

export interface SourcesFile {
  data_sources: SourceEntry[];
  reference_sources: SourceEntry[];
}

/** A piece of text that is either plain or a link (licences quote URLs inline). */
export type TextPart = { text: string; href?: string };

const URL_RE = /https?:\/\/[^\s<>"'`{}|]+/g;

/** Split a text into plain parts and http(s) links; trailing punctuation stays outside the link. */
export function linkify(text: string): TextPart[] {
  const parts: TextPart[] = [];
  let last = 0;
  for (const m of text.matchAll(URL_RE)) {
    let url = m[0];
    const trailing = /[.,;:)\]]+$/.exec(url);
    if (trailing) url = url.slice(0, -trailing[0].length);
    const start = m.index ?? 0;
    if (start > last) parts.push({ text: text.slice(last, start) });
    parts.push({ text: url, href: url });
    last = start + url.length;
  }
  if (last < text.length) parts.push({ text: text.slice(last) });
  return parts;
}

/** "culture/country_of_birth" -> "country of birth" (layer kept out: the variable is what the census names). */
export function variableLabel(layerVariable: string): string {
  const variable = layerVariable.includes("/") ? layerVariable.split("/")[1] : layerVariable;
  return variable.replace(/_/g, " ");
}

/** Usable link of a source: a URL without template placeholders. */
export function sourceLink(entry: SourceEntry): string | undefined {
  return entry.url && !/[<>{}|]/.test(entry.url) ? entry.url : undefined;
}

/** Element id of a source's card on the sources page (the map's region panel links to it). */
export function sourceAnchor(sourceId: string): string {
  return `src-${sourceId.replace(/[^a-z0-9]+/gi, "-")}`;
}

/** Fill "{name}" placeholders. */
export function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (all, name: string) => values[name] ?? all);
}
