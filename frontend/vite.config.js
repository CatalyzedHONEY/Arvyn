import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.VITE_API_PROXY_TARGET || "https://arvyn-gflo.onrender.com";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/requirements": { target: apiTarget, changeOrigin: true },
      "/compliance-checks": { target: apiTarget, changeOrigin: true },
      "/health": { target: apiTarget, changeOrigin: true },
    },
  },
});
