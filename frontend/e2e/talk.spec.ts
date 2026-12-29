import { expect, test } from "@playwright/test";
import { signUp, sound, watch } from "./helpers";

// Chrome's microphone plays a made-up voice that talks, goes quiet, and talks again. See playwright.config.ts.

test("one tap, then six turns out loud with nothing else to press", async ({ page }) => {
  test.setTimeout(90_000);
  const clean = watch(page);
  await signUp(page);
  await page.getByRole("link", { name: "Talk to Axo" }).click();
  await sound(page, "talk-choose");
  await page.getByLabel("The name of the book or story").fill("The Cabuliwallah");
  await page.getByRole("button", { name: "Talk about it" }).click();
  await expect(page.getByRole("heading", { name: "Tell Axo what you've been reading" })).toBeVisible();
  await expect(page.locator(".axos")).toHaveCount(0); // the reader goes first
  await sound(page, "talk-start");

  const voices: number[] = [];
  page.on("response", (r) => { if (r.url().endsWith("/audio")) voices.push(r.status()); });
  await page.getByRole("button", { name: "Start talking" }).click();
  const earlier = page.locator(".earlier .mine");
  await expect(page.locator(".stage .axos")).toBeVisible({ timeout: 15_000 });
  await expect(earlier).toHaveCount(5, { timeout: 60_000 }); // and the sixth is on the stage
  await expect(page.locator(".stage .axos")).toBeVisible();
  expect(voices.length).toBeGreaterThanOrEqual(5);
  expect(voices.every((s) => s === 200)).toBe(true);

  await page.getByRole("button", { name: "Take a break" }).click();
  await expect(page.getByRole("button", { name: "Carry on talking" })).toBeVisible();
  await sound(page, "talk");
  const said = await page.locator(".stage .axos").innerText();
  await page.reload();
  await expect(page.locator(".stage .axos")).toHaveText(said); // the talk is still there tomorrow
  await page.goto("/talk");
  await expect(page.getByRole("link", { name: "The Cabuliwallah" })).toBeVisible();
  clean();
});

test("typing works at any time, and if Axo fails nothing said is lost", async ({ page }) => {
  await signUp(page);
  await page.goto("/talk");
  await page.getByLabel("The name of the book or story").fill("Life of Pi");
  await page.getByRole("button", { name: "Talk about it" }).click();
  await page.getByRole("button", { name: "Type instead" }).click();
  let down = true;
  await page.route("**/turns", (r) => (down ? r.fulfill({ status: 503, json: { error: { code: "ai_unreachable", message: "The AI service didn't answer. Try again.", retryable: true } } }) : r.continue()));
  await page.getByLabel("Say something to Axo").fill("There is a tiger on the boat with him!");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert")).toContainText("didn't answer");
  await expect(page.locator(".stage .mine")).toContainText("tiger on the boat");
  down = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator(".stage .axos")).toBeVisible();
  await page.getByLabel("Say something to Axo").fill("He trains it with a whistle.");
  await page.getByRole("button", { name: "Say it" }).click();
  await expect(page.locator(".earlier .mine")).toHaveCount(1);
  await expect(page.locator(".stage .mine")).toContainText("whistle");
});

test("no microphone: the page says so, and typing still works", async ({ page }) => {
  await page.addInitScript(() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException("no", "NotAllowedError")); });
  await signUp(page);
  await page.goto("/talk");
  await page.getByLabel("The name of the book or story").fill("Life of Pi");
  await page.getByRole("button", { name: "Talk about it" }).click();
  await page.getByRole("button", { name: "Start talking" }).click();
  await expect(page.getByRole("alert")).toContainText("microphone is blocked");
  await page.getByRole("button", { name: "Type instead" }).click();
  await page.getByLabel("Say something to Axo").fill("There is a tiger on the boat with him!");
  await page.keyboard.press("Enter");
  await expect(page.locator(".stage .axos")).toBeVisible();
});

test("leaving while the browser still asks for the microphone turns it off again", async ({ page }) => {
  await page.addInitScript(() => {
    const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (c) => {
      const stream = await real(c);
      await new Promise((r) => setTimeout(r, 1500)); // the reader hasn't answered the browser yet
      (window as unknown as { mic: MediaStream }).mic = stream;
      return stream;
    };
  });
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await page.getByRole("button", { name: "Close the book" }).click();
  await page.getByRole("button", { name: "Tell Tembo" }).click();
  await page.getByRole("button", { name: "Start speaking" }).click();
  await page.getByRole("link", { name: "Leave. Your place is saved." }).click();
  await expect(page.getByRole("heading", { name: "Tembo is waiting to hear it" })).toBeVisible();
  await expect.poll(() => page.evaluate(() => (window as unknown as { mic?: MediaStream }).mic?.getTracks().map((t) => t.readyState)), { timeout: 8000 }).toEqual(["ended"]);
});
