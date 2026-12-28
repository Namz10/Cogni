import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "@playwright/test";

/** A made-up voice that talks for 1.5 seconds and is quiet for 2.5, over and over. Chrome uses it as the microphone. */
function voice(): string {
  const rate = 48_000, sound = Buffer.alloc(44 + rate * 4 * 2);
  sound.write("RIFF"); sound.writeUInt32LE(sound.length - 8, 4); sound.write("WAVEfmt ", 8);
  sound.writeUInt32LE(16, 16); sound.writeUInt16LE(1, 20); sound.writeUInt16LE(1, 22); sound.writeUInt32LE(rate, 24); sound.writeUInt32LE(rate * 2, 28);
  sound.writeUInt16LE(2, 32); sound.writeUInt16LE(16, 34); sound.write("data", 36); sound.writeUInt32LE(sound.length - 44, 40);
  for (let i = 0; i < rate * 1.5; i++) {
    const t = i / rate, pitch = 2 * Math.PI * (140 * t + 6 * Math.sin(5 * t)); // syllables, and a tune
    const throat = [1, 2, 3, 4, 5, 8, 12].reduce((sum, h) => sum + Math.sin(h * pitch) / h, 0);
    sound.writeInt16LE(Math.round(9000 * throat * (0.55 + 0.45 * Math.sin(2 * Math.PI * 4 * t))), 44 + 2 * i);
  }
  const file = resolve("../scratch/e2e-voice.wav");
  mkdirSync("../scratch", { recursive: true });
  writeFileSync(file, sound);
  return file;
}

// Uses the Chrome already on this computer. Two servers, because the drills break Sarvam for everyone on theirs.
const server = (port: number) => ({ command: `"../.venv/Scripts/python.exe" -X utf8 ../backend/tests/e2e_server.py ${port}`, url: `http://localhost:${port}/api/v1/health`, timeout: 60_000, reuseExistingServer: false });
const fake = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"];
const chrome = { channel: "chrome", permissions: ["microphone"], launchOptions: { args: fake } };
const talking = { launchOptions: { args: [...fake, `--use-file-for-fake-audio-capture=${voice()}`] } };

export default defineConfig({
  testDir: "e2e",
  outputDir: "../scratch/e2e",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  workers: 4, // with six, the slowest journeys ran out of time on a laptop
  reporter: "list",
  use: { ...chrome, baseURL: "http://localhost:8021", locale: "en-IN", timezoneId: "Asia/Kolkata", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", testMatch: "app.spec.ts", use: { viewport: { width: 1280, height: 860 } } },
    { name: "ask", testMatch: "ask.spec.ts", use: { ...talking, viewport: { width: 1280, height: 860 } } },
    { name: "ask-phone", testMatch: "ask.spec.ts", use: { ...talking, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } },
    { name: "phone", testMatch: "app.spec.ts", use: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } },
    { name: "talk", testMatch: "talk.spec.ts", use: { ...talking, viewport: { width: 1280, height: 860 } } },
    { name: "talk-phone", testMatch: "talk.spec.ts", use: { ...talking, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } },
    { name: "drills", testMatch: "drills.spec.ts", fullyParallel: false, use: { baseURL: "http://localhost:8022", viewport: { width: 390, height: 844 } } },
  ],
  webServer: [server(8021), server(8022)],
});
