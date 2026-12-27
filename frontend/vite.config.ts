import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  build: {
    // The built files ship with the Python package, so running the app needs no Node.
    outDir: "../src/mockingbull/web/static",
    emptyOutDir: true,
    chunkSizeWarningLimit: 1200,
  },
  // For `npm run dev`, with `uv run mockingbull ui --no-open` running alongside.
  server: { proxy: { "/api": "http://127.0.0.1:8321" } },
});
