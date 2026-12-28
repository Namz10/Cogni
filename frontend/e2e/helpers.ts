import AxeBuilder from "@axe-core/playwright";
import { type Page, expect } from "@playwright/test";

const WRONG = /Failed to load resource|net::ERR/; // the browser's own note about a refused request; each test checks what the reader sees

/** Fails the test on any script error or anything the security policy blocks. */
export function watch(page: Page) {
  const problems: string[] = [];
  page.on("pageerror", (e) => problems.push(e.message));
  page.on("console", (m) => { if (m.type() === "error" && !WRONG.test(m.text())) problems.push(m.text()); });
  return () => expect(problems).toEqual([]);
}

let made = 0;
/** A new reader, through the real sign-up form. The password exists only in this local, throwaway database. */
export async function signUp(page: Page) {
  const name = `reader${Date.now().toString(36)}${process.pid}${made++}`.slice(0, 30), password = crypto.randomUUID();
  await page.route("**/api/v1/auth/*", (r) => r.continue({ headers: { ...r.request().headers(), "x-real-ip": name } })); // sign-ups are limited per address
  await page.goto("/");
  await page.getByRole("button", { name: "Make a free account" }).first().click();
  await page.getByLabel("Name").fill(name);
  await page.getByLabel("Password").fill(password);
  await page.getByLabel("Your language").selectOption("en-IN");
  await page.getByRole("button", { name: "Make my account" }).click();
  await expect(page.getByRole("heading", { name: "What do you want to do?" })).toBeVisible();
  return { name, password };
}

export async function readSitting(page: Page, n: number) {
  await expect(page.getByText(`Part ${n} of`)).toBeVisible();
  await page.getByRole("button", { name: "Close the book" }).click();
  await expect(page.getByRole("heading", { name: `Part ${n}, done` })).toBeVisible();
}

/** Reads a part, and chooses the check at the end of it. */
export async function readAndCheck(page: Page, n: number) {
  await readSitting(page, n);
  await tellTembo(page);
}

export async function tellTembo(page: Page) {
  await page.getByRole("button", { name: "Tell Tembo" }).click();
  await expect(page.getByRole("button", { name: "Start speaking" })).toBeVisible();
}

export async function type(page: Page, text: string) {
  await page.getByRole("button", { name: "Type instead" }).click();
  await page.getByLabel("What do you remember from these pages?").fill(text);
  await page.getByRole("button", { name: "Check it" }).click();
}

/** Nothing has to be written to be done. */
export async function finish(page: Page, question?: string) {
  if (question) await page.getByLabel("What are you still wondering? (optional)").fill(question);
  await page.getByRole("button", { name: "Done", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Tembo will remember" })).toBeVisible();
}

/** Nothing sticks out sideways, and axe finds no accessibility problem, in light and in dark. */
export async function sound(page: Page, name: string) {
  for (const theme of ["light", "dark"] as const) {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
    await page.waitForTimeout(700); // let the entrance finish: half-faded text has no contrast to measure
    const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(over, `${name} is wider than the screen`).toBeLessThanOrEqual(0);
    const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(violations.map((v) => `${name} ${theme}: ${v.id} ${v.nodes.map((n) => n.target).join(" | ")}`)).toEqual([]);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${name}-${page.viewportSize()!.width < 700 ? "phone" : "desktop"}-${theme}.png`, fullPage: true });
  }
  await page.evaluate(() => { delete document.documentElement.dataset.theme; });
}

export const later = (page: Page, days: number) => page.request.post("/__test/later", { data: { days }, headers: { "X-Cogni-Request": "1" } });

/** Axo never sits beside a verdict or a page. It is offered where a reading or a check has ended, and nowhere inside one. */
export async function noAxo(page: Page) {
  await expect(page.locator("main")).not.toContainText("Axo");
  await expect(page.locator(".axo")).toHaveCount(0);
}
