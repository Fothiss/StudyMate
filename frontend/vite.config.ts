import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const hmrClientPort = process.env.HMR_CLIENT_PORT;

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    port: 3000,
    watch: {
      usePolling: process.env.CHOKIDAR_USEPOLLING === "true",
    },
    hmr: hmrClientPort ? { clientPort: Number(hmrClientPort) } : undefined,
  },
  preview: {
    port: 4173,
  },
});
