# Cogni

**Read it. Say it. Keep it.**

Close the book, say what stayed with you in any mix of languages, and see what you kept, with quotes from the page as proof.
Built for the Sarvam Year-End Hackathon 2026, Resolution 01: Read More Books.

> **Status, 25 Dec 2026:** Day 1. The API can create accounts (including a one-tap demo), log pages, and work out streaks, rest days and the review queue. Every Sarvam call goes through a spending cap. Reading page photos comes next. The web app is still an empty shell, and there is no public link yet.

## Sarvam products

| Product | Planned job | Status |
|---|---|---|
| Document AI (`sarvam-vision-v1`) | Turn page photos into text | Tested live |
| `saaras:v4` | Transcribe code-mixed retellings | Tested live |
| `sarvam-prism` | Judge recall and check quotes | Tested live |
| `sarvam-105b`, `sarvam-105b-conversations` | Extract ideas; play the student | Tested live |
| `bulbul:v4-flash` | Speak the student's questions | Tested live |

Measurements are in [eval/log.md](eval/log.md). Problems we hit are in [FEEDBACK.md](FEEDBACK.md).

## Stack

React and Vite, FastAPI on Python 3.12, Neon Postgres, deployed as two [Vercel Services](https://vercel.com/docs/services).

## How the backend is arranged

- `backend/app/domain/`: streaks, page counting, quote checking and scheduling, with no database or network code.
- `backend/app/sarvam/`: the only place that calls Sarvam. Limits: ₹10 a day per demo, ₹15 per reader, ₹100 overall.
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

Create the tables, using a Neon database's direct URL in `DATABASE_URL_DIRECT`. It is safe to run again:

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

The tests need `DATABASE_URL_DIRECT`. They run in temporary schemas that they create and drop, and never call Sarvam.

The live Sarvam experiments spend a few rupees. Run `scripts\spike_tts.py` before `scripts\spike_stt.py`, which uses its audio.
