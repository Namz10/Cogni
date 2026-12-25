# Cogni

**Read it. Say it. Keep it.**

Close the book, say what stayed with you in any mix of languages, and see what you kept, with quotes from the page as proof.
Built for the Sarvam Year-End Hackathon 2026, Resolution 01: Read More Books.

> **Status, 25 Dec 2026:** Day 1. The API shell, web shell and live Sarvam experiments work. They run on a private Vercel Preview backed by Neon Postgres. The reading features are not built yet, and there is no public link yet.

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

## Run it locally (Windows)

You need Python 3.12, Node 22 or later, and [uv](https://docs.astral.sh/uv/).

```powershell
uv venv --python 3.12 .venv
uv pip install -r backend\requirements-dev.txt
Copy-Item .env.example .env    # then fill it in
npm --prefix frontend install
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

The live Sarvam experiments spend a few rupees. Run `scripts\spike_tts.py` before `scripts\spike_stt.py`, which uses its audio.
