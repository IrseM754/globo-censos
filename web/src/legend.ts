/** Legend model and threshold bounds (pure, no DOM). */
import { FULL_INTENSITY_SHARE, HATCH_LEVELS, hatchIntensity, hatchOpacity } from "./styling.ts";

export const THRESHOLD_MIN = 0.05;
export const THRESHOLD_MAX = 0.3;
export const THRESHOLD_STEP = 0.01;

export function clampThreshold(value: number): number {
  if (!Number.isFinite(value)) return THRESHOLD_MIN;
  return Math.min(THRESHOLD_MAX, Math.max(THRESHOLD_MIN, value));
}

export function formatPercent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

export interface HatchStep {
  /** Hatch density level 1..HATCH_LEVELS (matches styling.ts). */
  level: number;
  /** Share outside the majority category at which this level starts. */
  fromShare: number;
  /** Line opacity at the start of the level. */
  opacity: number;
}

/** One step per discrete hatch density, with the runner-up share where it begins. */
export function hatchSteps(threshold: number): HatchStep[] {
  const span = FULL_INTENSITY_SHARE - threshold;
  const steps: HatchStep[] = [];
  for (let level = 1; level <= HATCH_LEVELS; level++) {
    const fromShare = threshold + (span * (level - 1)) / HATCH_LEVELS;
    steps.push({ level, fromShare, opacity: hatchOpacity(hatchIntensity(fromShare, threshold)) });
  }
  return steps;
}
