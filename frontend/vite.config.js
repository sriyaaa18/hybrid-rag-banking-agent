import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dev server forwards /api and /health to FastAPI on port 8000.
// Because the browser only ever talks to localhost:5173, there is no CORS setup needed.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
