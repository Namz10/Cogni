import { readFileSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// `npm run preview` serves the build with the production headers, so a policy that breaks the app shows up here first.
const production = () => {
  const { headers } = JSON.parse(readFileSync(new URL("../vercel.json", import.meta.url), "utf8"));
  return Object.fromEntries(headers[0].headers.map((h: { key: string; value: string }) => [h.key, h.value]));
};

export default defineConfig(({ isPreview }) => ({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  preview: isPreview ? { headers: production() } : {},
}));
