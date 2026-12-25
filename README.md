# Cogni

**Read it. Say it. Keep it.**

Close the book, say what stayed with you in any mix of languages, and see what you kept, with quotes from the page as proof.
Built for the Sarvam Year-End Hackathon 2026, Resolution 01: Read More Books.

> **Status, 25 Dec 2026:** Day 1. The API can create accounts, log pages, keep streaks, and turn a photo of an English or Hindi page into ideas backed by checked quotes. Speaking, grading and the web app come next: the site is still an empty shell, and there is no public link yet.

## Sarvam products

| Product | Planned job | Status |
|---|---|---|
| Document AI (`sarvam-vision-v1`) | Turn page photos into text | In the app |
| `saaras:v4` | Transcribe code-mixed retellings | Tested live |
| `sarvam-prism` | Check quotes; judge recall | Quote checks in the app; judging tested live |
| `sarvam-105b` | Find ideas on a page | In the app |
| `sarvam-105b-conversations` | Play the student | Tested live |
| `bulbul:v4-flash` | Speak the student's questions | Tested live |

Measurements are in [eval/log.md](eval/log.md). Problems we hit are in [FEEDBACK.md](FEEDBACK.md).

## How a page becomes ideas

1. Document AI reads the photo.
2. `sarvam-105b` proposes ideas, each with an exact quote and page number.
3. Our code looks for the quote on the page. Invented quotes, changed numbers and a dropped "not" are refused.
4. Prism sees only the quote, never the page, and must be at least 85% sure that it supports the idea.
5. What passes is saved. The photo is deleted once read, and the page text after 24 hours. Only quotes of 25 words or fewer stay.

In our small live test on 4 typeset pages, 12 of 30 proposed ideas were saved. Real phone photos are not tested yet. Details and limits are in [eval/log.md](eval/log.md).

## Stack

React and Vite, FastAPI on Python 3.12, Neon Postgres, deployed as two [Vercel Services](https://vercel.com/docs/services).

## How the backend is arranged

- `backend/app/domain/`: streaks, page counting, quote checking and scheduling, with no database or network code.
- `backend/app/sarvam/`: the only place that calls Sarvam. Limits: ₹10 a day per demo, ₹15 per reader, ₹100 overall.
- `backend/app/agents/`: a small tool-calling loop and the Archivist, which finds ideas.
- `backend/app/db/`: SQL migrations and queries. Queries on a reader's data are limited to that reader.
- `backend/app/api/` and `services/`: routes, sign-in and uploads.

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
Set-Location backend; ..\.venv\Scripts\python -m pytest
```

The tests start their own local Postgres and never call Sarvam. To run them on Neon instead, which is slower, set
`$env:COGNI_TEST_DB = "neon"`; they use temporary schemas that they drop afterwards.

These spend a few rupees on live calls: `eval\extraction.py`, `scripts\e2e_capture.py` and the `scripts\spike_*.py` experiments. Run `scripts\spike_tts.py` before `scripts\spike_stt.py`, which uses its audio.
