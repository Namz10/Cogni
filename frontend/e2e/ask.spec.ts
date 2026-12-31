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
  await page.getByRole("link", { name: "Ask Lumen" }).click();
  await sound(page, "ask-which");
  await page.getByLabel("The name of the book you have with you").fill("Meditations");
  await page.getByLabel("The book is printed in").selectOption("en-IN");
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByRole("heading", { name: "First, show Lumen your pages" })).toBeVisible();
  await expect(page.getByLabel("What are you stuck on?")).toHaveCount(0); // pages first
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "p.jpg", mimeType: "image/jpeg", buffer: Buffer.from(await photo(page), "base64") });
  await page.getByLabel("Printed page").fill("41");
  await sound(page, "ask-pages");
  await page.getByRole("button", { name: "Use these pages" }).click();
  await expect(page.getByText("Lumen can see page 41, and nothing after.")).toBeVisible();
  await sound(page, "ask");

  await page.getByRole("button", { name: "What does it mean?" }).click();
  await expect(page.getByLabel("What are you stuck on?")).toBeFocused();
  await page.keyboard.type("like feet, like hands");
  await page.getByRole("button", { name: "Ask Lumen" }).click();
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

const painted = (page: import("@playwright/test").Page) => page.evaluate(() => [...(CSS.highlights.get("picked") ?? [])].map((r) => r.toString()).join(""));
type Sent = { question: string; sitting: number; spot: [number, number]; words?: string };
const nextQuestion = async (page: import("@playwright/test").Page) => (await page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/doubts"))).postDataJSON() as Sent;

test("while reading: tap a line, one more tap explains it, and carry on from the same place", async ({ page }) => {
  test.setTimeout(90_000);
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/speckled-band/1");
  const line = page.locator("[data-at]").nth(2), whole = (await line.innerText()).trim();
  await line.click();
  const bar = page.getByRole("toolbar", { name: "Ask Lumen about what you picked" }), sheet = page.getByRole("dialog", { name: "Ask Lumen" });
  await expect(bar.getByRole("button", { name: "Line", exact: true })).toHaveAttribute("aria-pressed", "true");
  const sentence = await painted(page);
  expect(whole).toContain(sentence);
  await sound(page, "reader-line");
  await bar.getByRole("button", { name: "Word", exact: true }).click();
  await expect.poll(() => painted(page)).toMatch(/^[\w’'-]+$/);
  expect(sentence).toContain(await painted(page));
  await bar.getByRole("button", { name: "Paragraph", exact: true }).click();
  await expect.poll(() => painted(page)).toBe(whole);
  let sent = nextQuestion(page);
  await bar.getByRole("button", { name: "What does this mean?" }).click(); // asked at once, with nothing to type
  const all = await sent;
  expect([all.question, all.words, all.sitting, all.spot.join(",")]).toEqual(["What does this mean?", undefined, 1, await line.getAttribute("data-at")]);
  await expect(sheet.locator(".told")).toBeVisible();
  await sheet.getByRole("button", { name: "Ask something else" }).click();
  sent = nextQuestion(page);
  await sheet.getByRole("button", { name: "Say it simply" }).click();
  expect((await sent).question).toBe("Say this simply.");
  await expect(sheet.locator(".told")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);
  await expect(line).toBeInViewport();
  expect(await painted(page)).toBe("");

  // Their own question, about just the line.
  await line.click();
  const now = await painted(page);
  await bar.getByRole("button", { name: "Ask my own question" }).click();
  await expect(sheet.getByLabel("What are you stuck on?")).toBeFocused();
  await expect(sheet.locator(".about")).toHaveText(now);
  await sound(page, "reader-ask");
  await sheet.getByLabel("What are you stuck on?").fill("यह लाइन समझ नहीं आई");
  sent = nextQuestion(page);
  await sheet.getByRole("button", { name: "Ask Lumen" }).click();
  const own = await sent;
  expect(now === whole ? undefined : now).toBe(own.words);
  await expect(sheet.locator(".told")).toBeVisible();
  await sound(page, "reader-answer");
  await noAxo(page);
  clean();
});

test("while reading: exactly the words they select, with half a word made whole", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/meditations-2/1");
  await page.locator("[data-at]").first().waitFor();
  const choose = (from: [number, string, number], to: [number, string, number]) => page.evaluate(([[a, x, i], [b, y, j]]) => {
    const all = document.querySelectorAll("[data-at]"), first = all[a]!.firstChild!, last = all[b]!.firstChild!, r = document.createRange();
    r.setStart(first, first.textContent!.indexOf(x) + i);
    r.setEnd(last, last.textContent!.indexOf(y) + j);
    getSelection()!.removeAllRanges();
    getSelection()!.addRange(r);
    all[a]!.scrollIntoView({ block: "center" });
  }, [from, to] as const);
  await choose([0, "ungrateful", 2], [0, "deceitful", 4]);
  await expect.poll(() => painted(page)).toBe("ungrateful, arrogant, deceitful");
  const bar = page.getByRole("toolbar", { name: "Ask Lumen about what you picked" }), sheet = page.getByRole("dialog", { name: "Ask Lumen" });
  let sent = nextQuestion(page);
  await bar.getByRole("button", { name: "What does this mean?" }).click();
  expect((await sent).words).toBe("ungrateful, arrogant, deceitful");
  await expect(sheet.locator(".told")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);

  await choose([0, "turn away", 0], [1, "Whatever this is", 13]); // over the end of a paragraph, and of a page
  await expect.poll(() => painted(page)).toContain("turn away.");
  sent = nextQuestion(page);
  await bar.getByRole("button", { name: "Say it simply" }).click();
  const over = await sent;
  expect(over.words).toBe("turn away. 2. Whatever this");
  await expect(sheet.locator(".told")).toBeVisible(); // the server found the words on pages that were read
  await page.keyboard.press("Escape");
  await noAxo(page);
  clean();
});

test("while reading: all of it from the keyboard, and from the bar with nothing picked", async ({ page }) => {
  await signUp(page);
  await page.goto("/read/meditations-2/1");
  const text = page.getByRole("group", { name: /^The page\./ }), sheet = page.getByRole("dialog", { name: "Ask Lumen" });
  await text.focus();
  await page.keyboard.press("ArrowDown");
  const paragraph = await painted(page);
  await page.keyboard.press("ArrowRight");
  const first = await painted(page);
  await page.keyboard.press("ArrowRight");
  const second = await painted(page);
  expect(first && second && first !== second && paragraph.includes(first) && paragraph.includes(second)).toBeTruthy();
  await page.keyboard.press("Enter");
  await expect(sheet.getByLabel("What are you stuck on?")).toBeFocused();
  await expect(sheet.locator(".about")).toHaveText(second);
  await page.keyboard.press("Escape");
  await expect(sheet).toHaveCount(0);
  await page.getByRole("button", { name: "Ask Lumen about this page" }).click();
  await expect(sheet.getByRole("button", { name: "What does this mean?" })).toBeVisible();
  await expect(sheet.getByRole("button", { name: "Ask Lumen" })).toBeDisabled();
  await sheet.getByRole("button", { name: "Did I get it right?" }).click();
  await expect(sheet.getByRole("button", { name: "Ask Lumen" })).toBeDisabled(); // only the beginning of a question
  await page.keyboard.type("he is angry");
  await expect(sheet.getByRole("button", { name: "Ask Lumen" })).toBeEnabled();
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
  await expect(page.getByRole("heading", { name: "Part 1, done" })).toBeVisible();
  await page.goto(`/ask/${id}`);
  await page.getByRole("button", { name: "Speak" }).click();
  await page.waitForTimeout(1500);
  await page.getByRole("button", { name: /^Stop/ }).click();
  await expect(page.getByLabel("What are you stuck on?")).toHaveValue(/Mini/);
});
