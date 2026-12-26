import { defineConfig } from "@playwright/test";

// Uses the Chrome already on this computer. Two servers, because the drills break Sarvam for everyone on theirs.
const server = (port: number) => ({ command: `"../.venv/Scripts/python.exe" -X utf8 ../backend/tests/e2e_server.py ${port}`, url: `http://localhost:${port}/api/v1/health`, timeout: 60_000, reuseExistingServer: false });
const chrome = { channel: "chrome", permissions: ["microphone"], launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] } };

export default defineConfig({
  testDir: "e2e",
  outputDir: "../scratch/e2e",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  workers: 6,
  reporter: "list",
  use: { ...chrome, baseURL: "http://localhost:8021", locale: "en-IN", timezoneId: "Asia/Kolkata", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", testIgnore: "drills.spec.ts", use: { viewport: { width: 1280, height: 860 } } },
    { name: "phone", testIgnore: "drills.spec.ts", use: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } },
    { name: "drills", testMatch: "drills.spec.ts", fullyParallel: false, use: { baseURL: "http://localhost:8022", viewport: { width: 390, height: 844 } } },
  ],
  webServer: [server(8021), server(8022)],
});
