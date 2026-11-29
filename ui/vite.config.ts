// bist-ui ön yüzü: statik build `src/bist/ui/static/` altına (Git'te; demo günü node gerekmez).
import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "/",
  resolve: {
    // Beautiful UI dosyaları kendi repo yollarıyla import eder (@/components/…, @/lib/…).
    alias: { "@": fileURLToPath(new URL("./src/vendor/beautiful-ui", import.meta.url)) },
  },
  build: {
    outDir: "../src/bist/ui/static",
    emptyOutDir: true,
    assetsDir: "assets",
    sourcemap: false,
  },
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
});
