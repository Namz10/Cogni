<div align="center">

<img src="docs/brand/logo.png" alt="Cogni's logo: a girl in headphones at her laptop, with Axo the axolotl in her lap" width="230">

# Cogni

### Read it. Say it. Keep it.

Read for two minutes. Close the book. Tell a small axolotl who has never read it what stayed with you, in any mix of languages.<br>
Cogni puts your words beside the page and shows what you kept.

**[Try it live](https://cogni-tau-six.vercel.app)** · no sign-up · [How it's built](#how-its-built) · [How well it works](#how-well-it-works) · [Run it yourself](#run-it-yourself)

![Status](https://img.shields.io/badge/status-live-74479C)
![Sarvam products](https://img.shields.io/badge/Sarvam_products-7-74479C)
![Languages](https://img.shields.io/badge/languages-11-74479C)
![License](https://img.shields.io/badge/license-Apache_2.0-35204A)

<sub>Built for the <a href="https://www.sarvam.ai/year-end-hackathon">Sarvam Year-End Hackathon 2026</a>, Resolution 01: Read More Books</sub>

<img src="docs/screens/landing-light.webp" alt="Cogni's front page" width="860">

</div>

## The problem

You finish a good book, and a month later you can say that it was good. Most reading apps count pages, which rewards turning them. Quizzes test
what somebody else thought was important, and feel like homework.

Remembering comes from [bringing something back without looking](https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703). People already do that, for fun,
whenever they tell a friend about a story. Cogni is that friend, right after you close the book.

## What two minutes look like

| | |
|---|---|
| **1. Read** a short part of a story that's already here, or your own paper book | **2. Say** what stayed. Hindi, English, Tamil, or two at once. Typing works too |
| <img src="docs/screens/reader-dark.webp" alt="The reader, in the dark theme"> | <img src="docs/screens/tell-dark.webp" alt="Axo waits to hear what stayed with you"> |
| **3. Explain** it to Axo, who asks about the part you skipped or mixed up | **See** your words beside the exact sentence on the page |
| <img src="docs/screens/report-light.webp" alt="Axo asks a question about the retelling"> | <img src="docs/screens/pairs-light.webp" alt="The reader's Hinglish beside the English sentence it matches"> |
| **4. Keep** one sentence of your own | **Come back** to your own words and the question you left open |
| <img src="docs/screens/kept-light.webp" alt="The sealed sentence"> | <img src="docs/screens/today-light.webp" alt="Today, with the open question and the week"> |

<div align="center">
<img src="docs/screens/phone-landing.webp" alt="Front page on a phone" width="200">
<img src="docs/screens/phone-books.webp" alt="Books on a phone" width="200">
<img src="docs/screens/phone-reader.webp" alt="Reading on a phone" width="200">
<img src="docs/screens/phone-tell.webp" alt="Telling Axo on a phone" width="200">
</div>

**No book or microphone at hand?** Choose **Try it with two pages**, close the book, then **Use the sample retelling**. That voice is synthetic and
gets one idea wrong on purpose. Everything after it runs live. **Show the working** has every score, cost and time, and the exact JSON Axo was sent.

## Five ideas that make it work

**1. A student that can't cheat.** Axo's questions are real because it doesn't have the answers. The code that builds Axo's prompt accepts three
things: the title, what you said, and one cue that has passed a leak check. It can't reach the database, and a test fails if page text ever gets into it.

**2. Models propose, code decides.** `sarvam-105b` suggests an idea with a quote. Code must find that quote on the page. Then Prism, shown only the
quote, must be 85% sure it backs the idea up. Building the library, code refused 237 quotes that weren't on the page, and Prism refused 219 that didn't back up their idea.

**3. It would rather say "can't tell".** Prism returns calibrated probabilities, so a verdict only counts above a set bar, and the bar is highest for
telling you you're wrong. On 184 labelled retellings it never once did that by mistake.

**4. Silence isn't forgetting.** If you don't mention an idea, Cogni says "Didn't come up" and leaves your memory score alone. Only an answer to a
direct question changes it.

**5. It listens with the book in mind.** Names from the page go to Saaras as key terms before your recording does, so "Therien" from *Walden* isn't heard as "Thalian".

## How it's built

```mermaid
flowchart LR
  subgraph phone["Browser: React, installable, saved ideas work offline"]
    UI["Reader, recorder,<br/>report, review"]
  end
  subgraph vercel["Vercel, Frankfurt: FastAPI"]
    API["Routes<br/>sign-in, limits, ownership"]
    SM["Session steps<br/>one lease, one version"]
    subgraph agents["Agents"]
      ARC["Archivist<br/>finds ideas + quotes"]
      EXA["Examiner<br/>compares"]
      STU["Axo, the student<br/>never sees the page"]
      SPK["Spark<br/>links two books"]
    end
    DOM["Rules in plain code<br/>quotes, leaks, bars,<br/>streaks, scheduling"]
    GW["Gateway<br/>spend caps, retries,<br/>8 calls at once"]
  end
  DB[("Neon Postgres<br/>Frankfurt")]
  SAR["Sarvam<br/>7 products"]

  UI -- "polls while work is running" --> API --> SM --> agents
  agents -- "every proposal" --> DOM
  SM <--> DB
  agents --> GW --> SAR

  classDef brand fill:#74479C,stroke:#35204A,color:#ffffff
  classDef soft fill:#E0CEF2,stroke:#74479C,color:#35204A
  classDef gold fill:#FBD75B,stroke:#35204A,color:#35204A
  class ARC,EXA,STU,SPK brand
  class UI,API,SM,GW,DB soft
  class DOM,SAR gold
```

### A session never gets lost

Serverless functions stop when they've replied, so there is no background worker. The browser asks "how is it going?", and each question moves the
work one step under a lease. Everything is in Postgres, so a closed tab or a killed function carries on where it stopped.

```mermaid
stateDiagram-v2
  direction LR
  [*] --> logged: pages saved, the day counts
  logged --> capturing: page photos
  logged --> retelling: close the book
  capturing --> retelling
  retelling --> judging: speech or text
  judging --> probing: Axo has a question
  judging --> sealing
  probing --> sealing: answered, or enough
  sealing --> sealed: your own sentence
  sealed --> [*]
```

### The agents

| Agent | Model | What it may do | What stops it |
|---|---|---|---|
| **Archivist** | `sarvam-105b` with tools | Propose ideas, ask for a clearer photo, finish | Every quote is checked by code, then by Prism. Refusals go back to it with reasons, for up to three rounds |
| **Examiner** | `sarvam-prism`, plus 105B to copy out your words | Score each idea: kept, partly, differs, didn't come up | Calibrated bars; excerpts must really be in your retelling |
| **Axo** | `sarvam-105b-conversations` | Ask up to three questions | Sees no page. A question that gives the answer away is thrown out |
| **Spark** | `sarvam-105b` | Suggest one link to an idea from another book | Both ideas must exist, and Prism must be 75% sure they're related. Otherwise it stays quiet |

The day's plan, the streak, review dates and "is this sentence your own?" are ordinary code with tests. They don't need a model.

### Seven Sarvam products, each with a job

| Product | Job |
|---|---|
| Document AI | Reads photos of your pages |
| `saaras:v4` | Writes down mixed-language speech |
| `sarvam-prism` | Judges every verdict, checks quotes, catches leaking questions |
| `sarvam-105b` | Finds ideas and their quotes, and links between books |
| `sarvam-105b-conversations` | Is Axo |
| `bulbul:v4-flash`, and `v3` for Malayalam and Odia | Reads Axo's questions and your recap aloud |
| `sarvam-translate:v1` | Shows ideas in your language |

### Keeping it quick

One run on the live site from India, 26 December 2026, with three sessions running at once:

| Moment | Time |
|---|---|
| Tap "Try it" to the first page of the book | 1.4 s |
| Spoken sample to Axo's question: speech, checks, highlights, question | 6.2 s |
| Typed retelling of a library part to Axo's question | 4.2 s |
| Photo of a page to checked ideas | 16 s, and 8.5 s an hour earlier |

- **Nothing to wait for in the library.** Its ideas were found and checked in advance by the same Archivist, so closing the book takes you straight to telling.
- **Prism before chat.** A Prism check takes about 60 ms, so checks run side by side, and the chat model is only used where words have to be written.
- **`reasoning_effort: "none"`** for finding ideas: in our test it was about ten times faster than `low`, and it called the tool every time.
- **The server sits next to its database**, both in Frankfurt. The same step took 33 s with a laptop talking to that database.
- **Text first, voice second.** You can read Axo's question while Bulbul is still speaking it into a file.
- **96 KB of JavaScript**, gzipped. No router, state or animation library: page changes use the browser's own View Transitions.

## Why you'd open it again

Cogni pulls you back with something you left unfinished, not with guilt.

- **Today asks your open question**, the one Axo asked and you didn't answer. A story stops where the next part begins.
- **"Previously, in your words"** reads your own last sentence back to you, like the recap before an episode.
- **Ideas return just before they fade**, scheduled with [FSRS](https://pypi.org/project/fsrs). A review is one question, not a deck.
- **A small streak.** Two pages fill a day, however ambitious your goal is. Duolingo found that
  [separating the streak from the daily goal](https://blog.duolingo.com/improving-the-streak) made people more likely to stay. Five days of reading earn a day off, the day ends at 4 am,
  and logging works even when every AI service is down.
- **Sparks** link something you just kept to an idea from another book, if they truly agree or clash. That is rare: in 23 trial pairings, 22 stayed silent
  and the one link joined two versions of the same essay. We'd rather show nothing than a clever-sounding stretch.

No leaderboards, no lost hearts, no notifications.

## How well it works

**Claude wrote every label below and no person has checked them. The voices are synthetic, and the sets are small.** Method, tables and mistakes:
[eval/results.md](eval/results.md). Diary: [eval/log.md](eval/log.md).

| 184 labelled retellings, 7 passages, English, Hindi and mixed | Decided | Right when decided | Wrongly told "you got this wrong" |
|---|---|---|---|
| Prism, on the reader's words (in the app) | 163 | **158 (97%)** | **0** |
| The same, spoken by Bulbul and written down by Saaras | 165 | 156 (95%) | 0 |
| `sarvam-105b` picking a label instead | 184 | 161 (88%) | 1 |

- **On labels that chose nothing:** the bars were set on the first 61. On the 123 written later, 104 were decided and 102 were right (98%).
- **Eleven languages:** the whole loop ran in English and ten Indian languages. Of 33 verdicts, 28 were right, 5 were "can't tell" and none were wrong.
- **Asking about what matters:** we had a model retell each part of the three stories, and counted how many core ideas it mentioned. That rose from 66 to 69% to
  85 to 89% once ideas were chosen by what people would mention. A model checking a model, so a guide, not proof.

**Not tested yet:** a real phone, a real voice in a noisy room, a photo of a real page, and whether anyone remembers more a month later.

## Your data

Cogni deletes its copy of a photo once it's read, a recording once it's written down, and page text when you finish, or after 24 hours. Quotes of 25 words
or fewer stay. Export everything as Markdown, or delete the lot, in Settings. Sarvam handles what it receives under its own terms.

The library holds complete works in the public domain, with [sources and rights](backend/app/library/SOURCES.md).

## Run it yourself

You need Python 3.12, Node 22 or later, [uv](https://docs.astral.sh/uv/), a Postgres database ([Neon](https://neon.tech) is what we use) and a
[Sarvam API key](https://dashboard.sarvam.ai). In PowerShell:

```powershell
uv venv --python 3.12 .venv
uv pip install -r backend\requirements-dev.txt
Copy-Item .env.example .env    # then fill it in
npm --prefix frontend install
```

Create the tables. This uses `DATABASE_URL_DIRECT` and is safe to run again; Vercel does it on every deploy:

```powershell
Set-Location backend; ..\.venv\Scripts\python -m app.db.migrate; Set-Location ..
```

Start the API and the web app in two terminals, then open http://localhost:5173:

```powershell
.\.venv\Scripts\python backend\dev.py
```

```powershell
npm --prefix frontend run dev
```

To deploy, import the repository in Vercel, add Neon, and set the variables named in [.env.example](.env.example). [vercel.json](vercel.json) does the rest.
Spending is capped per day at ₹10 for a sample, ₹15 for a reader and ₹100 for everyone together.

## Tests

| Command | What it covers |
|---|---|
| `python -m pytest`, in `backend` | 198 tests on a throwaway Postgres: ownership, spend caps, the student's firewall, scheduling, every route |
| `npm --prefix frontend test` | The planner, page counting and recorder |
| `npm --prefix frontend run e2e` | The whole app in Chrome, desktop and phone, light and dark, with accessibility checks, and six failure drills |
| `python scripts\e2e_live.py` | The live site with real Sarvam calls. About ₹2.80 |

Only the last one calls Sarvam. The drills cover Sarvam being down, spending caps, an unreadable photo, speech recognition failing, a lost connection and five days away.

## Finding your way around

```text
backend/app/
  domain/     rules with no network or database: quotes, leaks, bars, streaks, scheduling
  agents/     Archivist, Examiner, Axo, Spark, recap
  sarvam/     the only place that calls Sarvam
  services/   session steps, uploads, library
  api/  db/   routes, SQL migrations and queries
  library/    four complete works, cut into sittings
frontend/src/ screens/, session/, lib/
eval/         labels, scripts, results, diary
```

[Product notes](PRODUCT.md) · [Design system](DESIGN.md) · [Full specification](cogni_spec_v2.md) · [What we learned about Sarvam's APIs](FEEDBACK.md)

## License

[Apache 2.0](LICENSE)
