import { resolve } from "node:path";
import { defineConfig } from "vite";

// Two pages: the globe (index.html) and "Sources & methodology" (sources.html).
export default defineConfig({
  build: {
    rollupOptions: {
      input: {
        main: resolve(import.meta.dirname, "index.html"),
        sources: resolve(import.meta.dirname, "sources.html"),
      },
    },
  },
});
