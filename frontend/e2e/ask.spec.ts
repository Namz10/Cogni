import { expect, test } from "@playwright/test";
import { noAxo, signUp, sound, watch } from "./helpers";

// Any small real picture will do: only Sarvam's reading of it is scripted.
const photo = (page: import("@playwright/test").Page) => page.evaluate(() => {
  const c = Object.assign(document.createElement("canvas"), { width: 300, height: 400 });
  c.getContext("2d")!.fillStyle = `rgb(${Math.floor(Math.random() * 255)} 200 180)`;
  c.getContext("2d")!.fillRect(0, 0, 300, 400);
  return c.toDataURL("image/jpeg").split(",")[1]!;
});

test("your own book: show the page, ask, hear it, ask for simpler words, and find it again", async ({ page }) => {
  test.setTimeout(90_000); // eight screens, each checked in both themes
  const clean = watch(page);
  await signUp(page);
  await sound(page, "home");
  await page.getByRole("link", { name: "Ask Jugnu" }).click();
  await sound(page, "ask-which");
  await page.getByLabel("The name of the book you have with you").fill("Meditations");
  await page.getByLabel("The book is printed in").selectOption("en-IN");
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByRole("heading", { name: "First, show Jugnu your pages" })).toBeVisible();
  await expect(page.getByLabel("What are you stuck on?")).toHaveCount(0); // pages first
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "p.jpg", mimeType: "image/jpeg", buffer: Buffer.from(await photo(page), "base64") });
  await page.getByLabel("Printed page").fill("41");
  await sound(page, "ask-pages");
  await page.getByRole("button", { name: "Use these pages" }).click();
  await expect(page.getByText("Jugnu can see page 41, and nothing after.")).toBeVisible();
  await sound(page, "ask");

  await page.getByRole("button", { name: "What does it mean?" }).click();
  await expect(page.getByLabel("What are you stuck on?")).toBeFocused();
  await page.keyboard.type("like feet, like hands");
  await page.getByRole("button", { name: "Ask Jugnu" }).click();
  await expect(page.locator("[role=status] .told")).toContainText("Like a small lamp");
  await expect(page.locator("[role=status] mark")).toContainText("We are made for co-operation");
  await expect(page.locator("[role=status] cite")).toHaveText("p. 41");
  await sound(page, "ask-answer");
  const voice = page.waitForResponse((r) => r.url().endsWith("/audio"));
  await page.getByRole("button", { name: "Hear it" }).first().click();
  expect((await voice).status()).toBe(200);
  await page.getByRole("button", { name: "Even simpler" }).click();
  await expect(page.getByRole("button", { name: "Even simpler" })).toBeEnabled();
  await noAxo(page);

  await page.getByRole("button", { name: "Ask something else" }).click();
  await expect(page.locator(".asked li")).toHaveCount(2);
  await page.getByLabel("What are you stuck on?").fill("What happens in the end?");
  await page.keyboard.press("Enter");
  await expect(page.locator("[role=status] .told")).toContainText("can't say what comes later");
  await expect(page.locator("[role=status] mark")).toHaveCount(0);
  await page.reload();
  await expect(page.locator(".asked li")).toHaveCount(2); // a refusal isn't worth keeping
  await page.locator(".asked summary").first().click();
  await sound(page, "ask-before");
  await page.getByRole("button", { name: "Remove" }).first().click();
  await expect(page.locator(".asked li")).toHaveCount(1);
  await page.goto("/");
  await expect(page.locator(".streak")).toHaveCount(0); // asking counts towards nothing
  clean();
});

test("while reading: tap the line, ask beside it, and carry on from the same place", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/speckled-band/1");
  const line = page.locator("[data-at]").nth(2);
  await line.click();
  await sound(page, "reader-line");
  await page.getByRole("button", { name: "Ask Jugnu about this", exact: true }).click();
  const sheet = page.getByRole("dialog", { name: "Ask Jugnu" });
  await expect(sheet.getByLabel("What are you stuck on?")).toBeFocused();
  await sound(page, "reader-ask");
  const asked = page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/doubts"));
  await sheet.getByLabel("What are you stuck on?").fill("यह लाइन समझ नहीं आई");
  await sheet.getByRole("button", { name: "Ask Jugnu" }).click();
  const sent = (await asked).postDataJSON() as { sitting: number; spot: [number, number] };
  expect(sent.sitting).toBe(1);
  expect(await line.getAttribute("data-at")).toBe(sent.spot.join(","));
  await expect(sheet.locator(".told")).toBeVisible();
  await expect(line).toContainText((await sheet.locator("mark").innerText()).slice(0, 30));
  await sound(page, "reader-answer");
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);
  await expect(line).toBeInViewport();

  // The same from the bar, for a keyboard or a screen reader; and a selected word starts the question.
  await page.evaluate(() => { const p = document.querySelectorAll("[data-at]")[4]!; const r = document.createRange(); r.setStart(p.firstChild!, 0); r.setEnd(p.firstChild!, 6); getSelection()!.removeAllRanges(); getSelection()!.addRange(r); p.scrollIntoView({ block: "center" }); });
  await page.getByRole("button", { name: "Ask Jugnu about this page" }).dispatchEvent("pointerdown");
  await page.getByRole("button", { name: "Ask Jugnu about this page" }).dispatchEvent("click");
  await expect(sheet.getByLabel("What are you stuck on?")).toHaveValue(/^What does “.+” mean here\?$/);
  await noAxo(page);
  clean();
});

test("a spoken doubt lands in the box, and a book not started yet opens instead", async ({ page }) => {
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await expect(page.getByText("Part 1 of")).toBeVisible();
  const id = await page.evaluate(async () => ((await (await fetch("/api/v1/library/open", { method: "POST", headers: { "Content-Type": "application/json", "X-Cogni-Request": "1" }, body: JSON.stringify({ ref: "kabuliwala" }) })).json()) as { id: string }).id);
  await page.goto(`/ask/${id}`);
  await expect(page.getByRole("heading", { name: "Read a little first" })).toBeVisible();
  await page.getByRole("link", { name: "Open the book" }).click();
  await page.getByRole("button", { name: "Close the book" }).click();
  await expect(page.getByRole("heading", { name: "Part 1, done!" })).toBeVisible();
  await page.goto(`/ask/${id}`);
  await page.getByRole("button", { name: "Speak" }).click();
  await page.waitForTimeout(1500);
  await page.getByRole("button", { name: /^Stop/ }).click();
  await expect(page.getByLabel("What are you stuck on?")).toHaveValue(/Mini/);
});
