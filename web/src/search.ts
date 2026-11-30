/**
 * Place search (find "my town" by name). Pure module: parsing of `<file>.search.json`
 * (pipeline/build_search_index.py) and ranking of matches; the box itself is in main.ts.
 *
 * Matching ignores case, accents and punctuation ("munchen" finds München, "sao" finds São), on the display name
 * and the official name. Text after a comma narrows by place: "Springfield, Illinois" keeps the Springfields whose
 * context (parent unit, country) contains "illinois". Order: exact name, name starts with the query, a word of
 * the name starts with it, the name contains it (whole words before parts of words: "München" finds
 * "München, Landeshauptstadt" before "Münchendorf"); ties go to the shorter name, then to the index order.
 */

export interface SearchRow {
  /** Feature index = tile feature id = index in `<file>.props.json`. */
  i: number;
  name: string;
  /** Official name when it differs from `name` (searched, shown in smaller type). */
  other: string;
  /** Parent unit and country, to tell apart regions with the same name. */
  context: string;
  /** [west, south, east, north] in degrees. */
  bbox: [number, number, number, number];
}

export interface IndexedRow extends SearchRow {
  file: string;
  folded: string;
  foldedOther: string;
  foldedContext: string;
}

type RawRow = [number, string, string, number, number, number, number, number];
export interface IndexFile {
  v: number;
  /** Distinct contexts; each row holds an index into this list. */
  contexts: string[];
  rows: RawRow[];
}

/** Letters that do not decompose into a base letter + accent under NFD. */
const SPECIAL: Record<string, string> = { ß: "ss", ł: "l", đ: "d", ð: "d", ø: "o", æ: "ae", œ: "oe", þ: "th", ı: "i", ħ: "h" };

/** Lower case, without accents, punctuation reduced to single spaces. */
export function fold(s: string): string {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[ßłđðøæœþıħ]/g, (c) => SPECIAL[c] ?? c)
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
}

export function parseIndex(file: string, json: IndexFile): IndexedRow[] {
  if (json.v !== 2) throw new Error(`${file}: unknown search index version ${json.v}`);
  const contexts = json.contexts.map((c) => [c, fold(c)] as const);
  return json.rows.map(([i, name, other, c, w, s, e, n]) => ({
    i, name, other, context: contexts[c][0], bbox: [w, s, e, n], file,
    folded: fold(name), foldedOther: fold(other), foldedContext: contexts[c][1],
  }));
}

/** Lower is better: whole name, whole leading word(s), start, whole later word(s), start of a later word, inside. */
export function score(name: string, q: string): number {
  if (!name) return -1;
  if (name === q) return 0;
  if (name.startsWith(`${q} `)) return 1;
  if (name.startsWith(q)) return 2;
  if (` ${name} `.includes(` ${q} `)) return 3;
  if (name.includes(` ${q}`)) return 4;
  if (name.includes(q)) return 5;
  return -1;
}

/** Best matches of `query` among `rows`, at most `limit`; `preferred` rows win ties of the same match quality. */
export function search(rows: IndexedRow[], query: string, limit = 8, preferred: (r: IndexedRow) => boolean = () => true): IndexedRow[] {
  const [head, ...rest] = query.split(",");
  const q = fold(head);
  const where = rest.map(fold).filter(Boolean);
  if (!q) return [];
  const found: [number, number, IndexedRow][] = [];
  for (const r of rows) {
    const a = score(r.folded, q);
    const b = score(r.foldedOther, q);
    const s = a < 0 ? b : b < 0 ? a : Math.min(a, b);
    if (s < 0 || !where.every((w) => r.foldedContext.includes(w))) continue;
    found.push([s, preferred(r) ? 0 : 1, r]);
  }
  found.sort((x, y) => x[0] - y[0] || x[1] - y[1] || x[2].name.length - y[2].name.length);
  // The same place twice (same name and context in two files of a level) is listed once.
  const seen = new Set<string>();
  const out: IndexedRow[] = [];
  for (const [, , r] of found) {
    const key = `${r.folded}|${r.foldedContext}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(r);
    if (out.length === limit) break;
  }
  return out;
}
