/**
 * Older years of a source for the timeline (QUESTIONS.md Q84) have the source id "<source>_timeline": same variables,
 * categories and rules as the source itself, so its per-source settings (native categories, panel notes, source kind,
 * name of the rest of the population) are looked up under the source's own id. Pure module.
 */
export const TIMELINE_SUFFIX = "_timeline";

export function baseSource<T extends string | null | undefined>(sourceId: T): T {
  return (typeof sourceId === "string" && sourceId.endsWith(TIMELINE_SUFFIX)
    ? sourceId.slice(0, -TIMELINE_SUFFIX.length) : sourceId) as T;
}
