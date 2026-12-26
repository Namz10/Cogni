// Draws the README's two diagrams as pictures: node docs/diagrams/render.mjs
import { chromium } from "../../frontend/node_modules/@playwright/test/index.mjs";
const here = new URL(".", import.meta.url);
const browser = await chromium.launch({ channel: "chrome" });
const page = await (await browser.newContext({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1.5 })).newPage();
for (const name of ["architecture", "session"]) {
  await page.goto(new URL(`${name}.html`, here).href);
  await page.evaluate(() => document.fonts.ready);
  await page.locator("#shot").screenshot({ path: decodeURIComponent(new URL(`${name}.png`, here).pathname).replace(/^\/([A-Z]:)/i, "$1") });
}
await browser.close();
