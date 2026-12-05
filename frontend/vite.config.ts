import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, calls to /api are forwarded to the FastAPI container.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": process.env.API_URL ?? "http://api:8000" } },
});
