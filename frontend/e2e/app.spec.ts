import { expect, test } from "@playwright/test";
import { answerAxo, keep, readSitting, signUp, sound, type, watch } from "./helpers";

test("a new reader signs up, reads, tells, explains, keeps, and has a reason to come back", async ({ page }) => {
  test.setTimeout(120_000); // twelve screens, each checked in both themes
  const clean = watch(page);
  const me = await signUp(page);
  await sound(page, "today-new");
  await page.getByRole("link", { name: /The Cabuliwallah/ }).click();
  await expect(page.getByText("My five years' old daughter Mini")).toBeVisible();
  await sound(page, "reader");
  await readSitting(page, 1);
  await sound(page, "tell");
  await type(page, "Mini talks all day long and is scared of the Cabuliwallah because of his bag. Then they become friends.");
  await expect(page.getByRole("heading", { name: "Your words beside the page" })).toBeVisible();
  await sound(page, "report");
  await answerAxo(page);
  await sound(page, "seal");
  await keep(page, "Fear of a stranger can turn into friendship over one shared joke.", "Why does he carry almonds in his bag?");
  await sound(page, "kept");
  await page.getByRole("button", { name: "Show the working" }).click();
  await expect(page.getByRole("heading", { name: "All the student was given" })).toBeVisible();
  await expect(page.getByRole("dialog")).not.toContainText("undefined");
  await page.keyboard.press("Escape");

  await page.getByRole("link", { name: "That's enough for today" }).click();
  await expect(page.getByRole("heading", { name: "Why does he carry almonds in his bag?" })).toBeVisible(); // tomorrow's cliffhanger
  await expect(page.getByText("Previously, in your words")).toBeVisible();
  await expect(page.locator(".streak")).toHaveText(/1\s*day in a row/);
  await sound(page, "today");
  await page.getByRole("link", { name: /Read for \d minutes/ }).click();
  await expect(page.getByText("Part 2 of 6")).toBeVisible();

  await page.goto("/vault");
  await expect(page.locator(".ideas > li").first()).toBeVisible();
  await sound(page, "vault");
  await page.getByLabel("Search ideas and quotes").fill("zzzz");
  await expect(page.getByText(/^0 of/)).toBeVisible();

  await page.goto("/shelf");
  await expect(page.getByText("Up to page 2 of 12")).toBeVisible();
  await sound(page, "shelf");
  await page.goto("/settings");
  await page.getByText("Dark", { exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark"); // before the app loads, so no flash
  await sound(page, "settings");

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Read it. Say it. Keep it." })).toBeVisible();
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Name").fill(me.name);
  await page.getByLabel("Password").fill("not the password");
  await page.locator("form").getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByLabel("Password").fill(me.password);
  await page.locator("form").getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Why does he carry almonds in his bag?")).toBeVisible();
  clean();
});

test("the sample opens on the book, and the recorded retelling gets a real report", async ({ page }) => {
  const clean = watch(page);
  await page.goto("/");
  await sound(page, "landing");
  await page.getByRole("button", { name: "Try it with two pages" }).first().click();
  await expect(page.getByRole("heading", { name: "Meditations, Book II" })).toBeVisible();
  await page.getByRole("button", { name: "Close the book" }).click();
  await page.getByRole("button", { name: "Use the sample retelling" }).click();
  await expect(page.getByRole("heading", { name: "Your words beside the page" })).toBeVisible();
  await page.getByRole("button", { name: "That's enough questions" }).click();
  await expect(page.getByRole("heading", { name: "One sentence to keep" })).toBeVisible();
  clean();
});

test("speaking works, and the wrong verdict can be put right", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/speckled-band/1");
  await readSitting(page, 1);
  await page.getByRole("button", { name: "Start speaking" }).click();
  await expect(page.getByRole("timer")).toHaveText("0:02");
  await page.getByRole("button", { name: "Stop, I'm done" }).click();
  await expect(page.getByRole("heading", { name: "What I heard" })).toBeVisible();
  await expect(page.getByText("फिर वो दोस्त बन गए").first()).toBeVisible();
  const first = page.locator(".pair").first();
  const before = await first.locator(".verdict").innerText();
  await first.getByText("Cogni is wrong").click();
  await first.getByRole("group").getByRole("button").first().click();
  await expect(first.locator(".verdict")).not.toHaveText(before);
  clean();
});

test("your own book: time with Axo, page numbers, a photo, and ideas proved from it", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.getByRole("link", { name: "Add my own book" }).click();
  await page.getByLabel("Title").fill("Letters from a Stoic");
  await sound(page, "add-book");
  await page.getByRole("button", { name: "Add this book" }).click();
  await page.getByRole("button", { name: "5 min" }).click();
  await expect(page.getByRole("timer")).toHaveText("0:01");
  await page.reload();
  await expect(page.getByRole("timer")).toBeVisible(); // a refresh doesn't lose the time
  await sound(page, "companion");
  await page.getByRole("button", { name: "I've stopped reading" }).click();
  await page.getByLabel("To page").fill("3");
  await page.getByRole("button", { name: "Tell Axo what stayed" }).click();
  const photo = await page.screenshot({ type: "jpeg" });
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "page.jpg", mimeType: "image/jpeg", buffer: photo });
  await page.getByRole("button", { name: "Check these pages" }).click();
  await expect(page.getByText(/Found 1 idea/)).toBeVisible();
  await sound(page, "tell-own");
  await type(page, "We are here to help one another, like hands and feet do.");
  await answerAxo(page); // the only idea may be held back until Axo has asked about it
  await expect(page.getByRole("heading", { name: "Your words beside the page" })).toBeVisible();
  clean();
});

test("nobody signed out can open a private page, and an unknown address says so", async ({ page, request }) => {
  for (const path of ["/me", "/today", "/books", "/library", "/library/kabuliwala/1", "/vault", "/reviews/due", "/export.md"]) expect((await request.get(`/api/v1${path}`)).status(), path).toBe(401);
  await page.goto("/vault");
  await expect(page.getByRole("heading", { name: "Read it. Say it. Keep it." })).toBeVisible();
  await signUp(page);
  await page.goto("/nowhere");
  await expect(page.getByRole("heading", { name: "No such page" })).toBeVisible();
});

test("the keyboard alone is enough", async ({ page, isMobile }) => {
  test.skip(isMobile, "phones have no Tab key");
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  const close = page.getByRole("button", { name: "Close the book" });
  await expect(close).toBeVisible();
  for (let i = 0; i < 8 && !(await close.evaluate((b) => b === document.activeElement)); i++) await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "What stayed with you?" })).toBeFocused();
});

test("a full shelf never freezes a screen that shows covers", async ({ page }) => {
  await signUp(page);
  const made = await page.evaluate(async () => {
    const headers = { "Content-Type": "application/json", "X-Cogni-Request": "1" };
    const read = await fetch("/api/v1/library/kabuliwala/1/finish", { method: "POST", headers: { ...headers, "Idempotency-Key": crypto.randomUUID() } });
    const books = await Promise.all([1, 2, 3, 4, 5].map((n) => fetch("/api/v1/books", { method: "POST", headers, body: JSON.stringify({ title: `A long enough title, number ${n}`, author: "Someone", book_lang: "en-IN", lens: "absorb", hunt_question: null }) })));
    return [read, ...books].every((r) => r.ok);
  });
  expect(made).toBe(true);
  for (const [path, shown] of [["/shelf", ".plank li:nth-child(6)"], ["/", ".cover"]] as const) {
    await page.goto(path);
    await page.locator(shown).first().waitFor({ state: "attached" });
    const usable = await page.evaluate(() => new Promise<number>((done) => requestAnimationFrame(() => setTimeout(() => done(performance.now()), 0)))); // since this page began to load
    expect(usable, `${path} took ${Math.round(usable)} ms to be usable`).toBeLessThan(2000);
  }
});
