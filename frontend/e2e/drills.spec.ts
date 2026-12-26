import { type APIRequestContext, expect, test } from "@playwright/test";
import { answerAxo, keep, later, readSitting, signUp, sound, type, watch } from "./helpers";

// Things that go wrong, and what the reader sees. One at a time: they share a server whose Sarvam we break.
test.describe.configure({ mode: "serial" });
const set = (request: APIRequestContext, what: string, data = {}) => request.post(`/__test/${what}`, { data, headers: { "X-Cogni-Request": "1" } });
test.beforeEach(({ request }) => set(request, "reset"));

const TOLD = "Mini talks all day long and is scared of the Cabuliwallah because of his bag.";

test("Sarvam is down: the pages still count, the words are safe, and it recovers", async ({ page, request }) => {
  await signUp(page);
  await set(request, "sarvam", { chat_status: 503 });
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1); // needs no AI
  await type(page, TOLD);
  await expect(page.getByText(/can't be checked|couldn't|isn't answering|busy|Nothing is lost|saved/i).first()).toBeVisible({ timeout: 30_000 });
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/drill-down.png`, fullPage: true });
  await page.goto("/");
  await expect(page.locator(".streak")).toHaveText(/1\s*day in a row/);
});

test("the daily allowance is spent: reading goes on and nothing is lost", async ({ page, request }) => {
  await signUp(page);
  await set(request, "cap", { inr: 0.0001 });
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1);
  await type(page, TOLD);
  await expect(page.locator("main")).toContainText("checks are paused", { timeout: 30_000 });
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/drill-cap.png`, fullPage: true });
});

test("speech recognition fails: the recording is kept and typing still works", async ({ page, request }) => {
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1);
  await set(request, "sarvam", { speech_status: 500 });
  await page.getByRole("button", { name: "Start speaking" }).click();
  await expect(page.getByRole("timer")).toHaveText("0:02");
  await page.getByRole("button", { name: "Stop, I'm done" }).click();
  await expect(page.getByRole("alert")).toBeVisible({ timeout: 30_000 });
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/drill-speech.png`, fullPage: true });
  await type(page, TOLD);
  await expect(page.getByRole("heading", { name: "Your words beside the page" })).toBeVisible();
});

test("a photo with no readable page is asked for again", async ({ page, request }) => {
  await signUp(page);
  await set(request, "sarvam", { pages: { 1: "" } });
  await page.goto("/shelf?add");
  await page.getByLabel("Title").fill("Letters from a Stoic");
  await page.getByRole("button", { name: "Add this book" }).click();
  await page.getByRole("button", { name: "I already read" }).click();
  await page.getByLabel("To page").fill("2");
  await page.getByRole("button", { name: "Tell Axo what stayed" }).click();
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "p.jpg", mimeType: "image/jpeg", buffer: await page.screenshot({ type: "jpeg" }) });
  await page.getByRole("button", { name: "Check these pages" }).click();
  await expect(page.locator("main")).toContainText(/Take it again|again|couldn't read|didn't find/i, { timeout: 20_000 });
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/drill-photo.png`, fullPage: true });
});

test("the connection drops: the reader is told, and what they kept still opens", async ({ page, context }) => {
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1);
  await context.setOffline(true);
  await type(page, TOLD);
  await expect(page.getByRole("alert")).toContainText("offline");
  await context.setOffline(false);
  await page.getByRole("button", { name: "That's what stayed" }).click(); // the words are still in the box
  await answerAxo(page);
  await keep(page, "Fear of a stranger can turn into friendship over one shared joke.");
  await page.goto("/vault");
  await expect(page.locator(".ideas > li").first()).toBeVisible();
  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload();
  await expect(page.locator(".ideas > li").first()).toBeVisible();
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator(".ideas > li").first()).toBeVisible();
});

test("five days later: ideas come back as questions, and missed days are not a scolding", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1);
  await type(page, TOLD);
  await answerAxo(page);
  await keep(page, "Fear of a stranger can turn into friendship over one shared joke.");
  await later(page, 5);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /ideas? to wake up/ })).toBeVisible();
  await sound(page, "today-due");
  await page.getByRole("link", { name: "Answer from memory" }).click();
  await expect(page.getByLabel("What do you remember?")).toBeVisible();
  await sound(page, "review");
  await page.getByLabel("What do you remember?").fill("They became friends because of a joke they shared.");
  await page.getByRole("button", { name: "Check it" }).click();
  await expect(page.locator(".reveal blockquote")).toBeVisible();
  await sound(page, "review-answer");
  for (let i = 0; i < 12 && !(await page.getByRole("heading", { name: /still with you/ }).isVisible()); i++) {
    const step = page.getByRole("button", { name: /^(Finish|Next one|Show me instead|I had it)$/ }).first();
    await step.click();
    await page.waitForTimeout(500);
  }
  await expect(page.getByRole("heading", { name: /still with you/ })).toBeVisible();
  await sound(page, "review-done");
  clean();
});
