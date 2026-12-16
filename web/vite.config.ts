import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // Relative paths, so the build works from any folder of a static host.
  base: "./",
  plugins: [react(), tailwindcss()],
  // 3Dmol is loaded on demand, after the page is already usable.
  build: { chunkSizeWarningLimit: 700 },
});
