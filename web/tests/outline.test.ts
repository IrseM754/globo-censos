import { test } from "node:test";
import assert from "node:assert/strict";
import { HOVER_OUTLINE, SAME_MAJORITY_OUTLINE, OUTLINE_COLOR, REGION_OUTLINE_STOPS, SELECTED_OUTLINE, regionOutlinePaint } from "../src/outline.ts";

test("plain region outlines are constant colour with zoom-interpolated width and opacity", () => {
  const p = regionOutlinePaint();
  assert.equal(p["line-color"], OUTLINE_COLOR);
  assert.deepEqual(p["line-width"], ["interpolate", ["linear"], ["zoom"], ...REGION_OUTLINE_STOPS.flatMap(([z, w]) => [z, w])]);
});

test("tiled outlines: selected and hovered regions from feature-state, gated by the drawn flag", () => {
  const p = regionOutlinePaint(true);
  const text = JSON.stringify(p);
  assert.ok(text.includes('["feature-state","sel"]') && text.includes('["feature-state","hover"]'));
  const color = p["line-color"] as unknown[];
  assert.equal(color[0], "case");
  assert.deepEqual(color.slice(2), [SELECTED_OUTLINE.color, ["boolean", ["feature-state", "hover"], false], HOVER_OUTLINE.color,
    ["boolean", ["feature-state", "same"], false], SAME_MAJORITY_OUTLINE.color, OUTLINE_COLOR]);
  // Every opacity stop is multiplied by the feature-state `v` (undrawn features stay in the tiles, R6).
  const opacity = p["line-opacity"] as unknown[];
  for (let i = 3; i < opacity.length; i += 2) {
    const stop = opacity[i + 1] as unknown[];
    assert.equal(stop[0], "*");
    assert.deepEqual(stop[1], ["number", ["coalesce", ["feature-state", "v"], 0]]);
  }
  // The base width too (zero-width lines cost no GPU fill); selected and hovered widths stay as they are.
  const width = p["line-width"] as unknown[];
  for (let i = 3; i < width.length; i += 2) {
    const stop = width[i + 1] as unknown[];
    assert.deepEqual(stop.slice(0, 5), ["case", ["boolean", ["feature-state", "sel"], false], SELECTED_OUTLINE.width,
      ["boolean", ["feature-state", "hover"], false], HOVER_OUTLINE.width]);
    assert.deepEqual(stop.slice(5, 7), [["boolean", ["feature-state", "same"], false], SAME_MAJORITY_OUTLINE.width]);
    assert.deepEqual((stop[7] as unknown[]).slice(0, 2), ["*", ["number", ["coalesce", ["feature-state", "v"], 0]]]);
  }
});
