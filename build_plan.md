# Build plan: six fixes, then an end-to-end review

Temporary file, 28 December 2026. Delete it once the work is merged.

## What the scan found

| # | You reported | What is actually there |
|---|---|---|
| 1 | README pictures predate Jugnu | Partly true. Six pictures on `main` already show Jugnu. Six others are from 27 December, and the big picture at the top has only the girl and Axo. All of them get retaken, because this round changes every screen. |
| 2 | Reading only leads to the memory check | True. `Reader.tsx` closes a part straight into `/session/:id`. Axo is never offered. |
| 3 | "Kept" has no logic | True. It lists every idea, including the ones you did not remember, under a name that says you kept them. It also overlaps with "Review". |
| 4 | The check has no character | True. It has a microphone badge while the other two have faces. |
| 5 | "Previously, in your words" | It is wired through the recap agent, its audio, a required sentence at the end, a database rule, Home, Landing and the README. All of it goes. |
| 6 | The landing page is pale | True. The first screen is one lavender tint. The colour starts two scrolls down. |

## 1. The end of a reading: two doors

- "Close the book" counts the pages at once and opens `/after/:session`.
- That page shows two equal cards: **Tell Gaju** (check my memory) and **Talk to Axo** (just talk about the book). Under them, quietly: read the next part, or stop for today.
- Paper books and the timer reach the same page after the page numbers.
- Working out the ideas starts only when the reader picks the check, so choosing Axo costs nothing and waits for nothing.
- A new `checking` flag on the session stops Home from nagging about a check nobody chose.
- After a finished check, the reader can go on to Axo or to the next part.
- **Kept:** Axo never appears beside a verdict, and never sees the results. The two features meet at a door, not on a page.

## 2. A character for the check: Gaju

A baby elephant, because elephants never forget (*gaja* is Sanskrit for elephant). Same thick plum line and flat fills as Axo and Jugnu, with moods: idle, listening, thinking, proud.

| Feature | Character | Colour world |
|---|---|---|
| Ask Jugnu: clear a doubt | firefly | indigo and yellow |
| Tell Gaju: check my memory | elephant | coral and marigold |
| Talk to Axo: just talk | axolotl | teal and pink |

## 3. "Review" and "Kept" become one tab: Memory

The useful idea under "Kept" is *what do I actually remember from this book?* So:

- **Questions for today** on top, asked by Gaju.
- Then, for each book: **Yours now** (ideas you said, with the book's line) and **Slipped away** (ideas you left out, shown only as the question and the day it returns, never the answer).
- Answering a question moves its idea from the second list to the first. That movement is the point of the page.
- Search, export, reword and delete stay.

## 4. The curiosity question, replacing "Previously"

**Not a new agent.** One service, `services/hooks.py`: one model call, then checks in code.

- *Reads:* the end of the last part, the text of the next part, and whatever the reader did afterwards (check results and retelling, doubts to Jugnu, talk with Axo).
- *Writes:* up to three candidates, each with the exact line in the next part that answers it.
- *Code checks:* the line really is in the next part; the question is short; it names nobody the reader has not met; and a second model scores it for giving the answer away. The best survivor is saved.
- *Fallback:* the part's own opening question, which already passes a leak check.
- *Paper books:* we do not have the next pages, so it asks something the read pages leave open. It never invents what comes next.
- *Cost:* saved per book and place, with a fingerprint of the context. The pop-up and the notification reuse the same one.
- **Shown** as a pop-up when the app opens or comes back after a break, once, then it stays on the Home card. When the reader finishes that part, the answer is shown with the book's own line.

**Changed while building (28 December).** The plan let the model read the next part, and trusted checks to catch what slipped out. On real books they didn't: some questions told the story ahead, and so did the fallback.
Now the model that writes gets neither the next part nor the title. The next part only decides which of its questions is asked, and a separate call finds the line that answers it. There is no fallback question from the book: if none is good enough, none is asked. Details in `eval/log.md`.

**The psychology, and where each piece is used**

| Finding | Used for |
|---|---|
| Curiosity rises when you know enough to see the gap (Loewenstein's information gap; Kang 2009) | The question starts from what the reader already said or asked |
| Making a guess raises curiosity (Brod & Breitwieser 2019) | "Take a guess" is offered in the pop-up |
| People tend to resume unfinished things (Ovsiankina; 2025 meta-analysis) | The question is left open and answered only by reading |
| Repeated reminders lose effect (Duolingo, KDD 2020) | A different question each time, then silence |

Not used, on purpose: guilt, fake urgency, lost streaks, invented facts.

## 5. Notifications on the phone

- Standard Web Push: works in the browser on Android and desktop. On an iPhone the app must first be added to the Home Screen.
- The app tells the server when it is closed after a reading. One hour later the question is sent. If the reader is still away: a different question the next day at their usual time, one last one two days after that, then nothing.
- Opening the app cancels whatever is waiting. Nothing is sent from 22:00 to 08:00 in the reader's own time zone.
- The call is a surprise, so nothing in the app mentions it (changed 28 December; there was a card and a switch in Settings). The browser asks its own permission question once, when a book is closed. To stop, a reader uses the browser's site settings or signs out.
- *Timer:* a Vercel Schedule every 15 minutes calls one protected address. This works on the free plan. So "an hour" means 60 to 90 minutes.
- *Security:* only known push services are contacted, messages are encrypted to the device, and the schedule address needs a secret.

## 6. Colour

- The first screen becomes a saturated scene with all three characters and real book covers, and a high-contrast button.
- One colour world per character, carried through every screen, so colour tells you where you are.
- Contrast stays at WCAG AA in light and dark, checked by script.

## 7. Review, tests and README

Backend tests, unit tests, build, browser tests with accessibility checks in both themes, contrast script, then a walk through every screen on phone and desktop widths. Bugs found are fixed. README, `PRODUCT.md`, `DESIGN.md`, diagrams and every picture are updated last, from the finished app.

## Order

Database and backend (1, 3, 4, 5) → screens (1, 2, 3, 4, 5) → colour (6) → review → pictures and README.

## What only you can do afterwards

1. Merge and deploy. Nothing is live before that.
2. Add a `CRON_SECRET` variable in Vercel (any long random string). Without it, the pop-up works but no notification is sent.
3. Try a notification on your own phone.
