import { rmSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig, loadEnv, type Plugin } from "vite";
import { tilesUrlProblem } from "./src/data-urls.ts";

/**
 * Deployment build (`npm run build:deploy` = `vite build --mode deploy`, Phase 7 / Q29):
 * - requires VITE_TILES_URL (absolute https URL of the folder holding the .pmtiles files),
 *   read from the environment or from web/.env.deploy (see web/.env.deploy.example);
 * - VITE_BASE (optional, default "/") sets the public base path for hosting under a subfolder;
 * - leaves out public/dev/ (development GeoJSON, tens of MB, never deployed).
 * The output in web/dist/ is plain static files for any host (docs/deploy.md).
 */
function dropDevData(outDir: string): Plugin {
  return {
    name: "drop-dev-data",
    apply: "build",
    closeBundle() {
      rmSync(resolve(outDir, "dev"), { recursive: true, force: true });
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, "VITE_");
  const deploy = mode === "deploy";
  const outDir = resolve(import.meta.dirname, "dist");
  if (deploy) {
    const problem = tilesUrlProblem(env.VITE_TILES_URL);
    if (problem) throw new Error(`deploy build: ${problem} (see web/.env.deploy.example)`);
  }
  return {
    // VITE_BASE also applies to the plain build: the GitHub Pages prototype (docs/deploy.md) is a plain build
    // served under a sub-path that keeps public/dev/. The development server never sets it, so it stays "/".
    base: env.VITE_BASE || "/",
    plugins: deploy ? [dropDevData(outDir)] : [],
    build: {
      outDir,
      emptyOutDir: true,
      // Two pages: the globe (index.html) and "Sources & methodology" (sources.html).
      rollupOptions: {
        input: {
          main: resolve(import.meta.dirname, "index.html"),
          sources: resolve(import.meta.dirname, "sources.html"),
        },
      },
    },
  };
});
