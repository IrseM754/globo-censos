/**
 * Software rendering check (2026-11-28). With hardware acceleration turned off (or a blocked graphics driver) the
 * browser draws WebGL on the CPU and the map runs at a few frames per second (measured: 7 fps in Chrome with
 * --disable-gpu, against 87-140 fps on the same laptop's GPUs). The page cannot fix that, but it can say so.
 */

/** Renderer names of CPU-only WebGL implementations (Chrome, Edge, Firefox, Linux Mesa). */
const SOFTWARE_RENDERER = /swiftshader|basic render driver|llvmpipe|softpipe|software (rasterizer|adapter)|microsoft warp/i;

/**
 * Pure decision: `renderer` is the unmasked WebGL renderer name (null when the browser hides it); `caveatRefused`
 * is true when a context requested with failIfMajorPerformanceCaveat was refused although a normal one exists
 * (the browser's own "this would be software" signal, also where the renderer name is hidden).
 */
export function isSoftwareRendering(renderer: string | null, caveatRefused: boolean): boolean {
  return caveatRefused || (renderer !== null && SOFTWARE_RENDERER.test(renderer));
}

/** Probe the browser with two throwaway canvases (no effect on the map's own context). */
export function detectSoftwareRendering(): boolean {
  try {
    const gl = document.createElement("canvas").getContext("webgl");
    if (!gl) return false; // no WebGL at all: MapLibre reports that itself
    const info = gl.getExtension("WEBGL_debug_renderer_info");
    const renderer = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : null;
    const fast = document.createElement("canvas").getContext("webgl", { failIfMajorPerformanceCaveat: true });
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    (fast as WebGLRenderingContext | null)?.getExtension("WEBGL_lose_context")?.loseContext();
    return isSoftwareRendering(renderer, fast === null);
  } catch {
    return false;
  }
}
