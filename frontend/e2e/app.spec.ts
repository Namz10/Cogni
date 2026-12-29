import { expect, test } from "@playwright/test";
import { finish, noAxo, readAndCheck, readSitting, signUp, sound, tellTembo, type, watch } from "./helpers";

const RESULT = /^You remembered|^None of these/;

test("a new reader sees what Cogni does, reads, checks their memory, and is called back by a question", async ({ page, isMobile }) => {
  test.setTimeout(120_000); // twelve screens, each checked in both themes
  const clean = watch(page);
  const me = await signUp(page);
  const story = (await page.getByRole("link", { name: /The Cabuliwallah/ }).boundingBox())!;
  expect(story.y, "a story to start with is on the first screen").toBeLessThan(isMobile ? 844 : 860);
  for (const name of ["Ask Lumen", "Tell Tembo", "Talk to Axo"]) {
    const box = (await page.getByRole("link", { name }).boundingBox())!;
    expect(box.y + box.height, `${name} is one short scroll away`).toBeLessThan(isMobile ? 2.5 * 844 : 1.25 * 860);
  }
  await sound(page, "home-new");
  await page.getByRole("link", { name: /The Cabuliwallah/ }).click();
  await expect(page.getByText("My five years' old daughter Mini")).toBeVisible();
  await sound(page, "reader");
  await readSitting(page, 1);
  await expect(page.getByRole("button", { name: "Talk to Axo" })).toBeVisible(); // two doors, side by side
  await sound(page, "after");
  await tellTembo(page);
  await noAxo(page);
  await sound(page, "say-it");
  await type(page, "Mini talks all day long and is scared of the Cabuliwallah because of his bag. Then they become friends.");
  await expect(page.getByRole("heading", { level: 1, name: RESULT })).toBeVisible();
  const quotes = page.locator(".results .pair blockquote mark"); // every idea, whatever the verdict, shows the book's own words
  expect(await quotes.count()).toBe(await page.locator(".results .pair").count());
  await noAxo(page);
  await sound(page, "results");
  await finish(page, "Why does he carry almonds in his bag?");
  await expect(page.getByRole("button", { name: "Talk to Axo" })).toBeVisible();
  await sound(page, "finished");
  await page.getByRole("button", { name: "Show the working" }).click();
  await expect(page.getByRole("heading", { name: "How each verdict was reached" })).toBeVisible();
  await expect(page.getByRole("dialog")).not.toContainText("undefined");
  await page.keyboard.press("Escape");

  await page.getByRole("link", { name: "That's enough for today" }).click();
  await expect(page.locator(".carry-on h2")).toHaveText(/\?$/); // the question waits on Home
  await expect(page.getByRole("dialog")).toHaveCount(0); // but nobody who is still here is stopped by it
  await expect(page.locator(".streak")).toHaveText(/1\s*day in a row/);
  await sound(page, "home");
  await page.getByRole("link", { name: /Read for \d minutes/ }).click();
  await expect(page.getByText("Part 2 of 6")).toBeVisible();

  await page.goto("/vault"); // its old address
  await expect(page.getByRole("heading", { level: 1, name: "Memory" })).toBeVisible();
  await expect(page.locator(".ideas > li").first()).toBeVisible();
  await sound(page, "memory");
  await page.getByLabel("Search your ideas").fill("zzzz");
  await expect(page.getByText("Nothing here has those words.")).toBeVisible();

  await page.goto("/shelf");
  await expect(page.getByText("Next: part 2 of 6")).toBeVisible();
  await sound(page, "shelf");
  await page.goto("/settings");
  await page.getByText("Dark", { exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark"); // before the app loads, so no flash
  await sound(page, "settings");

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Remember what you read. And finish the book." })).toBeVisible();
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Name").fill(me.name);
  await page.getByLabel("Password").fill("not the password");
  await page.locator("form").getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByLabel("Password").fill(me.password);
  await page.locator("form").getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".carry-on h2")).toHaveText(/\?$/);
  clean();
});

test("the sample opens on the pages, gets a real report, and becomes an account", async ({ page }) => {
  const clean = watch(page);
  await page.goto("/");
  await sound(page, "landing");
  await page.getByRole("button", { name: "Read the first part now" }).click();
  await expect(page.getByRole("heading", { name: "The Speckled Band" })).toBeVisible();
  await page.getByRole("button", { name: "Close the book" }).click();
  await expect(page.getByRole("button", { name: "Talk to Axo" })).toBeVisible();
  await tellTembo(page);
  await page.getByRole("button", { name: "Use the sample retelling" }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULT })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Before you go" })).toBeVisible(); // nothing stands between the results and the end
  await noAxo(page);
  await page.goto("/settings#keep");
  const keep = page.locator("form", { has: page.getByLabel("Password") });
  await keep.getByLabel("Name").fill(`मीना ${Date.now().toString(36)}`);
  await keep.getByLabel("Password").fill("a long enough one");
  await page.getByRole("button", { name: "Keep it" }).click();
  await expect(page.getByRole("heading", { name: /^Signed in as मीना/ })).toBeVisible();
  await page.goto("/shelf");
  await expect(page.locator(".plank")).toContainText("The Speckled Band"); // what was read came along
  clean();
});

test("speaking works, and the wrong verdict can be put right", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/speckled-band/1");
  await readAndCheck(page, 1);
  await page.getByRole("button", { name: "Start speaking" }).click();
  await expect(page.getByRole("timer")).toHaveText(/0:(0[2-9]|[1-5]\d)/);
  await page.getByRole("button", { name: "Stop, I'm done" }).click();
  await expect(page.getByRole("heading", { name: "What Cogni heard" })).toBeVisible();
  await expect(page.getByText("फिर वो दोस्त बन गए").first()).toBeVisible();
  const left = page.locator(".results", { has: page.getByRole("heading", { name: /You left out/ }) }).locator(".pair");
  const before = await left.count();
  const kept = page.locator(".results", { has: page.getByRole("heading", { name: /You remembered/ }) }).locator(".pair").first();
  await kept.getByText("Cogni is wrong").click();
  await kept.getByRole("button", { name: "I left it out" }).click();
  await expect(left).toHaveCount(before + 1); // the idea moves to where it belongs
  clean();
});

test("your own book: pages first, then your words, then what you left out", async ({ page }) => {
  test.setTimeout(90_000);
  const clean = watch(page);
  await signUp(page);
  await page.getByRole("link", { name: "Tell Tembo" }).click();
  await page.getByLabel("Title").fill("Letters from a Stoic");
  await sound(page, "add-book");
  await page.getByRole("button", { name: "Add this book" }).click();
  await page.getByRole("link", { name: "Not read them yet? Set a timer" }).click();
  await page.getByRole("button", { name: "5 min" }).click();
  await expect(page.getByRole("timer")).toHaveText(/0:(0[1-9]|[1-5]\d)/);
  await page.reload();
  await expect(page.getByRole("timer")).toBeVisible(); // a refresh doesn't lose the time
  await sound(page, "timer");
  await page.getByRole("button", { name: "I've stopped reading" }).click();
  await page.getByLabel("To page").fill("3");
  await sound(page, "page-numbers");
  await page.getByRole("button", { name: "Next" }).click();
  await sound(page, "after-own");
  await page.getByRole("button", { name: "Tell Tembo" }).click();
  await expect(page.getByRole("heading", { name: "Show Cogni the pages" })).toBeVisible();
  await noAxo(page);
  await sound(page, "add-pages");
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "page.jpg", mimeType: "image/jpeg", buffer: await page.screenshot({ type: "jpeg" }) });
  await page.getByRole("button", { name: "Use these pages" }).click();
  await expect(page.getByRole("button", { name: "Start speaking" })).toBeVisible(); // no waiting: the pages are read meanwhile
  await expect(page.getByText(/Found 1 idea/)).toBeVisible();
  await type(page, "We are here to help one another, like hands and feet do.");
  await expect(page.getByText("To act against one another, then, is contrary to nature").first()).toBeVisible();
  clean();
});

test("without pages, Cogni says it can't check, and checks once they are added", async ({ page }) => {
  await signUp(page);
  await page.goto("/check");
  await page.getByLabel("Title").fill("Letters from a Stoic");
  await page.getByRole("button", { name: "Add this book" }).click();
  await page.getByLabel("To page").fill("3");
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "I'll add them later" }).click();
  await type(page, "We are here to help one another, like hands and feet do.");
  await expect(page.getByRole("heading", { name: "Nothing to check this against yet" })).toBeVisible();
  await expect(page.locator(".results")).toHaveCount(0);
  await sound(page, "no-pages");
  await page.getByLabel("Choose page photos or a PDF").setInputFiles({ name: "page.jpg", mimeType: "image/jpeg", buffer: await page.screenshot({ type: "jpeg" }) });
  await page.getByRole("button", { name: "Use these pages" }).click();
  await expect(page.locator(".results .pair")).toHaveCount(1, { timeout: 20_000 });
});

test("nobody signed out can open a private page, and an unknown address says so", async ({ page, request }) => {
  for (const path of ["/me", "/today", "/books", "/library", "/library/kabuliwala/1", "/vault", "/reviews/due", "/export.md"]) expect((await request.get(`/api/v1${path}`)).status(), path).toBe(401);
  await page.goto("/vault");
  await expect(page.getByRole("heading", { level: 1, name: "Remember what you read. And finish the book." })).toBeVisible();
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
  await expect(page.getByRole("heading", { level: 1, name: "Part 1, done" })).toBeFocused();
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

test("any free book by its name opens here, and one that isn't free asks for your pages", async ({ page }) => {
  test.setTimeout(90_000);
  const clean = watch(page);
  await signUp(page);
  await page.getByRole("link", { name: "Find any other book" }).click();
  await page.getByLabel("Title").fill("The Mysterious Affair at Styles");
  await page.getByLabel("Author").fill("Agatha Christie");
  await page.getByRole("button", { name: "Find it" }).click();
  await expect(page.getByRole("heading", { name: "We couldn't find a free copy of The Mysterious Affair at Styles." })).toBeVisible();
  await sound(page, "not-free");
  await page.getByRole("button", { name: "Add my pages" }).click();
  await expect(page.getByLabel("Title")).toHaveValue("The Mysterious Affair at Styles"); // nothing is typed twice
  await expect(page.getByLabel("Author (optional)")).toHaveValue("Agatha Christie");
  await page.getByRole("button", { name: "Cancel" }).click();

  await page.getByLabel("Title").fill("pride and prejudce");
  await page.getByLabel("Author").fill("jane austin");
  await page.getByRole("button", { name: "Find it" }).click();
  const match = page.getByRole("button", { name: /Pride and Prejudice/ });
  await expect(match).toBeVisible();
  await sound(page, "found-book");
  await match.click();
  await expect(page.getByRole("heading", { level: 1, name: "Pride and Prejudice" })).toBeVisible();
  await expect(page.getByText("Chapter I, part 1 of 2")).toBeVisible();
  await noAxo(page);
  await sound(page, "reader-found");
  await page.getByRole("button", { name: "Close the book" }).click();
  await tellTembo(page);
  await type(page, "The old captain counted every lamp on the harbour wall and noted the ships that were lost.");
  await expect(page.getByRole("heading", { level: 1, name: RESULT })).toBeVisible();
  await expect(page.getByText("Pride and Prejudice, Chapter I, part 1 of 2")).toBeVisible();
  await finish(page);

  await page.goto("/");
  await expect(page.getByText("Pride and Prejudice, Chapter I, part 2 of 2")).toBeVisible();
  await page.goto("/shelf");
  await expect(page.getByText("Next: Chapter I, part 2 of 2")).toBeVisible();
  await sound(page, "shelf-found");
  clean();
});

test("a classic in the reader's own language is picked from the list, or found in English letters", async ({ page }) => {
  test.setTimeout(60_000);
  const clean = watch(page);
  await signUp(page);
  await page.goto("/shelf?add");
  await page.locator(".classics label", { hasText: "தமிழ்" }).click();
  await expect(page.locator(".classics").getByRole("button", { name: /பொன்னியின் செல்வன்/ })).toBeVisible();
  await sound(page, "classics");
  await page.getByLabel("Title").fill("Nirmala");
  await page.getByLabel("Author").fill("Munshi Premchand");
  await page.getByRole("button", { name: "Find it" }).click();
  await page.getByRole("button", { name: /निर्मला/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "निर्मला" })).toBeVisible();
  await expect(page.getByText(/बाबू उदयभानुलाल के परिवार में/)).toBeVisible();
  await expect(page.getByText("Chapter १, part 1 of 3")).toBeVisible();
  await sound(page, "reader-nirmala");
  clean();
});

test("the app opens on a question about the next part, takes a guess, and shows the book's answer", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readSitting(page, 1);
  await page.goto("/"); // opened again: a new visit
  const box = page.getByRole("dialog");
  const question = await box.getByRole("heading").innerText();
  expect(question).toMatch(/\?$/);
  await sound(page, "question");
  await box.getByRole("button", { name: "I have a guess" }).click();
  await box.getByLabel("Your guess").fill("Something to do with a coin");
  await box.getByRole("button", { name: "Read on and see" }).click();
  await readSitting(page, 2);
  await expect(page.getByRole("heading", { name: question })).toBeVisible();
  await expect(page.getByText("Something to do with a coin")).toBeVisible();
  await expect(page.getByText("Not answered yet.")).toBeVisible(); // Cogni knows that its answer comes in part 6, and says so
  await page.goto("/");
  await box.getByRole("button", { name: "Find out" }).click();
  await readSitting(page, 3);
  await expect(page.locator("main blockquote mark")).toBeVisible(); // this one is answered at once, in the book's own words
  await sound(page, "answered");
  await page.goto("/");
  await box.getByRole("button", { name: "Not now" }).click();
  await expect(box).toHaveCount(0);
  await page.reload();
  await expect(page.locator(".carry-on h2")).toHaveText(/\?$/); // it waits here, and doesn't jump out twice
  await expect(box).toHaveCount(0);
  clean();
});

test("results left on the screen never hide the book's question, and a book added to ask about stays aside", async ({ page }) => {
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readAndCheck(page, 1);
  await type(page, "Mini talks all day long.");
  await expect(page.locator(".results").first()).toBeVisible();
  await page.goto("/"); // closed without pressing Done
  await expect(page.locator("dialog.question")).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: "Not now" }).click();
  await expect(page.getByRole("heading", { name: "Your results are here" })).toBeVisible();
  await page.goto("/ask");
  await page.getByLabel("Or another book you have with you").fill("A Textbook");
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page).toHaveURL(/\/ask\/.+/);
  await page.goto("/");
  await expect(page.locator(".carry-on")).toContainText("The Cabuliwallah");
});

test("the end of a reading leads to Axo, who knows which book it is, and a check can be skipped", async ({ page }) => {
  const clean = watch(page);
  await signUp(page);
  await page.goto("/read/kabuliwala/1");
  await readAndCheck(page, 1);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Tembo is waiting to hear it" })).toBeVisible();
  await page.getByRole("button", { name: "Skip this check" }).click();
  await expect(page.getByRole("heading", { name: "Tembo is waiting to hear it" })).toHaveCount(0);
  await page.goto("/read/kabuliwala/2");
  await readSitting(page, 2);
  await page.getByRole("button", { name: "Talk to Axo" }).click();
  await expect(page.getByRole("heading", { name: "Tell Axo what you've been reading" })).toBeVisible();
  await expect(page.locator(".talk-top cite")).toHaveText("The Cabuliwallah");
  clean();
});
