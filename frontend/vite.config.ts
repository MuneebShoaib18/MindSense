import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, calls to /api are forwarded to FastAPI: localhost:8000 by default, or API_URL (set in docker-compose).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": process.env.API_URL ?? "http://localhost:8000" } },
});
