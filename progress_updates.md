# Cogni — Leaderboard Progress Updates & X Posts

**Sarvam Year-End Hackathon (25–30 December 2026) · Resolution 01: Read More Books**

> **How this file works:** After the final phase of each day passes (`P1.3`, `P2.3`, `P3.3`, `Day 4`, `Day 5`), the builder/coding agent updates that day's block below with **real, verified facts only** (zero invented claims, zero staged numbers). Copy and paste directly into the **"Send an update"** form on [sarvam.ai/year-end-hackathon](https://www.sarvam.ai/year-end-hackathon) using your **registered Luma email**.
>
> **Important:** The "Send an update" form tracks **leaderboard points only (10% of score)**. Final project submission is a separate form announced on Discord before **30 Dec**.

---

## 100 / 100 Leaderboard Scorecard

| Points | Category | Rule | Target Date | Status |
|---|---|---|---|---|
| 5 / 5 | Progress: **Started** | Public repo + ≥1 Sarvam API call in committed code | 25 Dec (after P1.3) | [ ] |
| 15 / 15 | Progress: **Building** | Core feature works (live Vercel link or demo clip) | 26 Dec (after P2.3) | [ ] |
| 25 / 25 | Progress: **Shipped** | README with setup steps + working link or demo video | 28–29 Dec (Day 4–5) | [ ] |
| 30 / 30 | **Build with Sarvam** (max 3 × 10) | Verified from public repo (`sarvam-vision`, `saaras:v4`, `sarvam-prism` + `105b`, `bulbul`) | 25–26 Dec | [ ] |
| 3 / 3 | Commit Day 1 | Meaningful commit on public repo | 25 Dec | [ ] |
| 3 / 3 | Commit Day 2 | Meaningful commit on public repo | 26 Dec | [ ] |
| 3 / 3 | Commit Day 3 | Meaningful commit on public repo | 27 Dec | [ ] |
| 3 / 3 | Commit Day 4 | Meaningful commit on public repo | 28 Dec | [ ] |
| 3 / 3 | Commit Day 5 | Meaningful commit on public repo | 29 Dec | [ ] |
| 10 / 10 | **X Post #1** | Tag `@SarvamAI` + `@SarvamForDevs`, submit link in update form | **29 Dec** | [ ] |
| 10 / 10 | **X Post #2** | Tag `@SarvamAI` + `@SarvamForDevs`, submit link in update form | **30 Dec** | [ ] |
| 10 / 10 | **Product Feedback Form** | Official form once, registered Luma email (from honest `FEEDBACK.md`) | **29 Dec** | [ ] |

**Total tracked:** `0 / 100` *(update manually after each submission)*

---

## Daily "Send an update" Blocks (All 5 Days + Final Check)

### Day 1 — Fri 25 Dec (after Phase 1.3 passes)
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Started`
- **Public Repo URL:** https://github.com/Namz10/Cogni
- **Live Link / Clip:** none yet (the Preview is behind Vercel's login)
- **Copy-paste update:**

```text
Day 1 building Cogni (Resolution 01 — Read More Books).

Working today:
- Send an image of an English or Hindi page, and Cogni finds the ideas worth keeping, each with an exact quote from the page. (Tested on typeset pages so far; real phone photos are next.)
- Our code checks every quote against the page, then Prism checks that the quote alone supports the idea. In a small live test on 4 pages, it saved 12 of 30 proposed ideas and refused 12 for weak or wrong quotes.
- Reading streaks with a 4 am cutoff and earned rest days, plus a review scheduler. Logging pages keeps working if AI is down.
- Running on a private Vercel Preview with Neon Postgres and spending caps on every Sarvam call.

Sarvam products in the code so far:
- Document AI (reads the page photo)
- sarvam-105b (Archivist agent, finds ideas)
- sarvam-prism (checks that a quote supports its idea)

Next: say what you remember in any mix of languages, see what you kept, and a student who asks questions without having seen the book.
```

---

### Day 2 — Sat 26 Dec (after Phase 2.3 passes)
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Building`
- **Public Repo URL:** `<https://github.com/you/cogni>`
- **Live Link / Clip:** `<vercel-prod-url>`
- **Copy-paste update:**

```text
Day 2 building Cogni (Resolution 01 — Read More Books) — core loop is LIVE!

Try the 90-second sandbox (no signup, no book needed): <vercel-prod-url>

Shipped today:
- <fill from Phase 2.1–2.3 report: deferred parallel saaras:v4 codemix STT with book keyterms, quote-context sarvam-prism verdicts, Source-Blind Student (information firewall shown live in "Show the working"), Bulbul TTS, Seal + "Previously, in your words" cliffhanger, full desktop + mobile PWA>

Sarvam products wired:
- sarvam-vision, saaras:v4, sarvam-prism, sarvam-105b, sarvam-105b-conversations, bulbul:v4-flash (+ bulbul:v3 for ml-IN/od-IN)

Next (Day 3): leave-one-passage-out CV eval (oracle vs end-to-end), real-phone QA, Playwright E2E, and code freeze.
```

---

### Day 3 — Sun 27 Dec (after Phase 3.3 passes)
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Building` *(flip to `Shipped` once README GIF & final demo link are live on Day 4–5)*
- **Public Repo URL:** `<https://github.com/you/cogni>`
- **Live Link / Clip:** `<vercel-prod-url>`
- **Copy-paste update:**

```text
Day 3 building Cogni (Resolution 01 — Read More Books) — engineering frozen & prod-verified!

Live app: <vercel-prod-url>

Shipped today:
- <fill from Phase 3.1–3.3 report: final LOPO-CV eval on N labelled ideas across 6 passages (EN + Indic + unseen self-note), STT keyterm recall delta, extraction precision, Impeccable audit/polish, real Android QA, Playwright E2E, failure-mode drills>

Honest numbers (oracle vs end-to-end):
- <paste exact headline numbers from eval/results.md — never round up!>

Next (Days 4–5): README polish + GIF, ~2:30 demo video, official Sarvam product feedback form, and final submission.
```

---

### Day 4 — Mon 28 Dec (Documentation & Polish Day 1)
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Building` *(or `Shipped` if README setup steps + live link are finalized today)*
- **Public Repo URL:** `<https://github.com/you/cogni>`
- **Live Link / Clip:** `<vercel-prod-url>`
- **Copy-paste update:**

```text
Day 4 on Cogni (Resolution 01 — Read More Books) — documentation & demo prep!

Updated today:
- <fill: polished README with live GIF, architecture diagram, LOPO-CV eval tables, Windows + Vercel setup steps, and honest limits; rehearsed demo video flow>

Try the 90-second sandbox: <vercel-prod-url>
Repo: <https://github.com/you/cogni>

Tomorrow (Day 5): shooting & uploading the demo video, submitting honest Sarvam product feedback from FEEDBACK.md, and sharing our first build post on X!
```

---

### Day 5 — Tue 29 Dec (Demo Video, Feedback Form & X Post #1)
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Shipped`
- **Public Repo URL:** `<https://github.com/you/cogni>`
- **Live Link / Clip:** `<demo-video-url>` (and `<vercel-prod-url>`)
- **X Post #1 URL:** `<paste-published-x-post-1-url>`
- **Copy-paste update:**

```text
Day 5 on Cogni (Resolution 01 — Read More Books) — SHIPPED!

What's live:
- Live app (+ 90-second zero-signup sandbox): <vercel-prod-url>
- Demo video: <demo-video-url>
- Public repo + full README + LOPO-CV eval results: <https://github.com/you/cogni>
- Honest Sarvam product feedback submitted via the official form (full log in FEEDBACK.md)
- X Post #1 live: <paste-published-x-post-1-url>

Tomorrow (30 Dec): final incognito check, launch post #2 on X, and final submission.
```

---

### Optional Final Confirmation — Wed 30 Dec
- **Registered Luma Email:** `<your-luma-email>`
- **Stage:** `Shipped`
- **X Post #2 URL:** `<paste-published-x-post-2-url>`
- **Notes:** Submit X Post #2 link in the update form so both social posts count (**20/20 pts**). Complete the **separate Discord final submission form** early!

---

## X Posts (Scheduled: 29 Dec & 30 Dec)

> **Rules to earn 20/20 social pts:** Tag **both `@SarvamAI` and `@SarvamForDevs`** on every post, include `#SarvamYearEndHackathon`, publish on **X**, and paste each post's URL into the **"Send an update"** form!

### X Post #1 — Tue 29 Dec (The Engineering Hook + Visual Proof)
**Attach:** Screen recording GIF or crisp screenshot of the **"Show the working"** drawer showing the rejected invented quote + live `StudentContext` JSON firewall payload (zero page text, zero quotes!).

```text
Most "AI reading apps" summarize the book for you or grade you from memory.

For @SarvamAI's Year-End Hackathon (Resolution 01: Read More Books), I built Cogni — and one rule drove every line of code:

Models propose. Code decides.

Three things under the hood:
1. Every extracted idea must quote the page — verified deterministically + a quote-only sarvam-prism check (rejects invented or flipped quotes)
2. A Source-Blind Student agent (sarvam-105b-conversations) that structurally CANNOT read the book — proven live in the trace drawer
3. Read in English or Hindi, retell in code-mixed speech (saaras:v4 + keyterms), graded with calibrated probabilities instead of harsh red marks

Measured on <N> labelled ideas via leave-one-passage-out CV — not vibes.

Full demo drops tomorrow. Built with @SarvamForDevs #SarvamYearEndHackathon
```

---

### X Post #2 — Wed 30 Dec (Ship / Launch Post + Try-It Link)
**Attach:** The **~2:30 demo video** (uploaded directly to X or clipped to the best 60–90 s highlight with link to full video).

```text
"I read this book. Ask me what it said."

I shipped Cogni for Resolution 01 (Read More Books) in the @SarvamAI Year-End Hackathon.

Close the book, explain it in your own mix of languages (English, Hindi, Hinglish), get quoted proof of what stuck vs what you mixed up, teach a Student who has never seen the book, and come back tomorrow to an open question that pulls you to the next page.

Powered end-to-end by @SarvamForDevs:
• sarvam-vision (EN + Indic page parse)
• saaras:v4 (code-mix STT + keyterms)
• sarvam-prism (calibrated verdicts, quote & leak checks)
• sarvam-105b & 105b-conversations (Archivist + Student)
• bulbul TTS

Try the 90-second sandbox (no signup, no book needed): <vercel-prod-url>
Repo + eval numbers: <https://github.com/you/cogni>

#SarvamYearEndHackathon
```
