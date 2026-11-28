import { test } from "node:test";
import assert from "node:assert/strict";
import { isSoftwareRendering } from "../src/gpu.ts";

test("software WebGL renderers are recognised; real GPUs are not", () => {
  for (const r of [
    "ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)",
    "ANGLE (Microsoft, Microsoft Basic Render Driver (0x0000008C) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    "llvmpipe (LLVM 15.0.7, 256 bits)",
  ]) assert.equal(isSoftwareRendering(r, false), true, r);
  for (const r of [
    "ANGLE (NVIDIA, NVIDIA GeForce RTX 4060 Laptop GPU (0x000028E0) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    "ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x000046A6) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    "Apple M2",
  ]) assert.equal(isSoftwareRendering(r, false), false, r);
});

test("a refused performance-caveat context means software even when the renderer name is hidden", () => {
  assert.equal(isSoftwareRendering(null, true), true);
  assert.equal(isSoftwareRendering(null, false), false);
});
