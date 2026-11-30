import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development every backend path is proxied, so the browser talks to a
// single origin (no CORS, and PDFs load straight into pdf.js).
const backend = process.env.VITE_BACKEND_URL || "http://localhost:8000";
const proxied = ["/api", "/media", "/django-admin", "/static"];

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: Object.fromEntries(proxied.map((p) => [p, { target: backend, changeOrigin: false }])),
  },
});
