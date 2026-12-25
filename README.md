# Cogni

**Read it. Say it. Keep it.**

Close the book, say what stayed with you in any mix of languages, and see what you kept, with quotes from the page as proof.
Built for the Sarvam Year-End Hackathon 2026, Resolution 01: Read More Books.

> **Status, 25 Dec 2026:** **[try Cogni live](https://cogni-tau-six.vercel.app)**, no sign-up needed. The full loop works on the web, in desktop and phone sizes. Real phones, human voices and phone photos are not tested yet.

## What it does

1. **Read**, then log your pages. That alone keeps your streak.
2. **Close the book and say what stayed**, in English, any of ten Indian languages, or a mix. Typing works too.
3. **See your words beside the page.** Each idea is kept, partly kept, different from the page, or simply didn't come up, with the sentence that proves it.
4. **Explain it to a student who hasn't read the book.** It gets your words, the title and one cue. Never the page.
5. **Keep one sentence of your own.** It is read back to you next time, and the ideas return later as questions.

To try it without a book or a microphone, choose **Try a 90-second sample**, close the book, then **Use the sample retelling**. That voice is synthetic and gets one idea wrong on purpose. Everything after it runs live. **Show the working** has every score, threshold, cost, and the exact JSON the student was sent.

## Sarvam products

| Product | Job in Cogni |
|---|---|
| Document AI | Reads page photos |
| `saaras:v4` | Writes down mixed-language speech, helped by names from the page |
| `sarvam-prism` | Judges every verdict, checks quotes, and stops questions that give the answer away |
| `sarvam-105b` | Finds ideas and their quotes |
| `sarvam-105b-conversations` | Plays the student |
| `bulbul:v4-flash`, and `v3` for Malayalam and Odia | Reads questions and your recap aloud |
| `sarvam-translate:v1` | Shows ideas in your language |

## Models propose, code decides

- A quote must be on the page, word for word or nearly. Invented quotes, changed numbers and a dropped "not" are refused.
- Prism then sees only the quote and must be at least 85% sure that it supports the idea.
- A verdict counts only above a set score. Otherwise Cogni says it can't tell.
- Not mentioning an idea is never treated as forgetting it.

On our small, self-labelled test sets, Prism's top choice was right for 58 of 61 ideas, and 12 of 13 decided verdicts on answers to the student were right. Every number, and what we haven't tested, is in [eval/log.md](eval/log.md). Problems we hit are in [FEEDBACK.md](FEEDBACK.md).

**Your data:** Cogni deletes its copy of a photo once it is read, recordings once they are written down, and page text when you finish the session, or after 24 hours. Quotes of 25 words or fewer stay. Sarvam handles what it receives under its own terms.

## Stack

React and Vite, FastAPI on Python 3.12, Neon Postgres, deployed as two [Vercel Services](https://vercel.com/docs/services).

## How the backend is arranged

- `backend/app/domain/`: streaks, page counting, quote checking and scheduling, with no database or network code.
- `backend/app/sarvam/`: the only place that calls Sarvam. Limits: ₹10 a day per demo, ₹15 per reader, ₹100 overall.
- `backend/app/agents/`: the Archivist (finds ideas), the Examiner (compares), the Student (asks) and the recap.
- `backend/app/db/`: SQL migrations and queries. Queries on a reader's data are limited to that reader.
- `backend/app/api/` and `services/`: routes, sign-in and uploads.

- `frontend/src/`: `lib/` has the API client, recorder and uploads; `session/` and `screens/` have the interface.

Logging pages never depends on Sarvam, so a streak survives an AI outage.

## Run it locally (Windows)

You need Python 3.12, Node 22 or later, and [uv](https://docs.astral.sh/uv/).

```powershell
uv venv --python 3.12 .venv
uv pip install -r backend\requirements-dev.txt
Copy-Item .env.example .env    # then fill it in
npm --prefix frontend install
```

Create the tables, using a Neon database's direct URL in `DATABASE_URL_DIRECT`. It is safe to run again. Vercel does this itself on each deploy, for its own database:

```powershell
Set-Location backend; ..\.venv\Scripts\python -m app.db.migrate; Set-Location ..
```

Start the API and the web app in two terminals, then open http://localhost:5173:

```powershell
.\.venv\Scripts\python backend\dev.py
npm --prefix frontend run dev
```

`vercel dev` needs Windows Developer Mode, because it creates symbolic links. The commands above don't.

## Tests

```powershell
Set-Location backend; ..\.venv\Scripts\python -m pytest; Set-Location ..
npm --prefix frontend test
```

The tests start their own local Postgres and never call Sarvam. To run them on Neon instead, which is slower, set
`$env:COGNI_TEST_DB = "neon"`; they use temporary schemas that they drop afterwards.

These spend a few rupees on live calls: the scripts in `eval\`, `scripts\make_demo.py`, `scripts\e2e_capture.py` and the `scripts\spike_*.py` experiments. Run `scripts\spike_tts.py` before `scripts\spike_stt.py`, which uses its audio.
