import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev mode (npm run dev, port 5173), send /api calls to the FastAPI server.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
