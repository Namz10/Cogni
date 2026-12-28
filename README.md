<div align="center">

<img src="docs/brand/logo.png" alt="Cogni's logo: a girl in headphones at her laptop, with Axo the axolotl in her lap" width="230">

# Cogni

### Remember what you read. And finish the book.

**Ask Jugnu:** stuck on a word, a long sentence or a hidden meaning? Ask out loud, in any mix of languages. A simple answer from the pages you've read, and never a spoiler.<br>
**Tell Gaju:** say what you remember. An elephant who never forgets compares it with your own pages and shows what stuck, and what slipped away, in the book's exact words.<br>
**Talk to Axo:** a curious friend who has never read your book. Explain it, get asked questions, see it from another side. Nothing is checked.<br>
**And your book calls you back,** with one question about the part that comes next.

**[Try it live](https://cogni-tau-six.vercel.app)** · no sign-up · [How it's built](#how-its-built) · [How well it works](#how-well-it-works) · [Run it yourself](#run-it-yourself)

![Status](https://img.shields.io/badge/status-live-74479C)
![Sarvam products](https://img.shields.io/badge/Sarvam_products-10-74479C)
![Languages](https://img.shields.io/badge/languages-11-74479C)
![License](https://img.shields.io/badge/license-Apache_2.0-35204A)

<sub>Built for the <a href="https://www.sarvam.ai/year-end-hackathon">Sarvam Year-End Hackathon 2026</a>, Resolution 01: Read More Books</sub>

<img src="docs/screens/landing-light.webp" alt="Cogni's front page" width="860">

</div>

## The problem

You finish a good book, and a month later you can say that it was good. Most reading apps count pages, which rewards turning them. Quizzes test
what somebody else thought was important, and feel like homework.

And many books are never finished at all. One hard sentence stops you, you look it up, and the first search result tells you who dies.

Three things help. A quick, simple answer keeps you reading. [Bringing something back without looking](https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703) makes it stay.
And talking about a book with someone curious makes you want to read on. Cogni does each of those, separately: a firefly that explains, an elephant that remembers, and a friend who never checks.

## Ask Jugnu, while you read

Jugnu is a firefly: a small light for the line you're stuck on. In a book you read here, tap the line. For a paper book, add a photo or PDF of the pages you've read first. Then ask by voice
or by typing: "What does *melancholy* mean here?", "Did I read this right?", "Who was this again?", "Isme writer kya kehna chahte hain?" You get a few simple sentences in the language you asked in,
read out loud if you like, with the line they came from. One tap makes it simpler still.

<img src="docs/screens/ask.webp" alt="Reading Meditations, a tapped line, and Jugnu explaining it beside the page" width="860">

**It can't spoil the book, because it hasn't got the rest of it.** Jugnu is given only what you've read, up to the line you tapped, and not even the book's title. Ask "does he die?" and the question
never reaches the model that writes. See [how that's enforced](#five-ideas-that-make-it-work).

**Any free book, by its name.** Type a title and author, even misspelt or in another script. Cogni finds it among 62,000 free English books from Project Gutenberg, or 34 classics in
nine Indian languages from Wikisource, like निर्मला, আনন্দমঠ and பொன்னியின் செல்வன், and cuts it into parts of two or three minutes, without the introductions that give the story away.
Only books that are free in India are offered. For the rest, add your own pages.

<img src="docs/screens/classics.webp" alt="Bengali classics to pick from, with Hindi, Gujarati, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu a tap away" width="860">

## The end of a part

Close the book and there are two doors. Tell Gaju what you remember, or talk to Axo about it. Neither is needed: the pages already count, and the next part is one tap away.

<img src="docs/screens/after.webp" alt="Part 1, done. Two cards side by side: Tell Gaju, to check your memory, and Talk to Axo, just a chat" width="860">

## Tell Gaju, to check your memory

| | |
|---|---|
| **1. Pages.** Photos or a PDF of what you read. Books inside Cogni have theirs already | **2. Say it.** Plain dictation in Hindi, English, Tamil, or two at once. Nobody interrupts |
| <img src="docs/screens/check-pages.webp" alt="Choosing photos or a PDF of the pages"> | <img src="docs/screens/check-say.webp" alt="A microphone, a timer, and the question: what do you remember?"> |
| **3. See what stuck.** What you remembered, what you left out, and what the book says differently, each with the line from the page | **4. What slipped away comes back.** Gaju asks about it a day or more later. Memory shows, book by book, what is yours now and what isn't yet |
| <img src="docs/screens/check-results.webp" alt="Results: the reader's Hinglish beside the English sentence it matches"> | <img src="docs/screens/memory.webp" alt="Memory: Gaju asks a question, above the ideas that stuck and the ones that slipped away"> |

## Your book calls you back

A story stops where the next part begins, and something is always left open. When you leave, Cogni writes questions about exactly that, from the pages you've read and
whatever you told Gaju, asked Jugnu or said to Axo. The next pages are used only to choose between them, so the question you get is one the story goes on with. It's the first thing you see when you open the app again. Make a guess if you like. Read the part, and if the book answers the question, you see the line that does.

The same question also reaches your phone, about an hour after you leave: *"The Speckled Band left you a question. Where did that low clear whistle come from at three in the morning?"*
If you don't open it, a different one comes the next day and the last one two days after that, around the time you usually read. Never more than three, never between 10 pm and 8 am, and none at all if the browser isn't allowed to send any.
It is meant as a surprise, so the app never mentions it: the browser asks its own permission question once, when you first close a book.

<img src="docs/screens/question.webp" alt="Opening the app: a question about the next part of the book, with Find out, I have a guess, and Not now" width="860">

## Talk to Axo, any time

You go first. Tap once and talk; when you stop, Axo answers out loud and asks the next thing it's curious about, for as long as you like.
You can cut in, mute it, or type instead. Talks are saved, so you can carry on tomorrow.

<img src="docs/screens/talk.webp" alt="A conversation with Axo about The Cabuliwallah" width="860">

<div align="center">
<img src="docs/screens/phone-landing.webp" alt="Front page on a phone" width="200">
<img src="docs/screens/phone-home.webp" alt="Home on a phone, with Jugnu, Gaju and Axo" width="200">
<img src="docs/screens/phone-question.webp" alt="The question that calls you back, on a phone" width="200">
<img src="docs/screens/phone-ask.webp" alt="Asking Jugnu on a phone" width="200">
<img src="docs/screens/phone-results.webp" alt="Results on a phone" width="200">
<img src="docs/screens/phone-talk.webp" alt="Talking to Axo on a phone" width="200">
</div>

**No book or microphone at hand?** Choose **Try it with two pages**, close the book, choose **Tell Gaju**, then **Use the sample retelling**. That voice is synthetic and
gets one idea wrong on purpose. Everything after it runs live. **Show the working** has every score, cost and time.

## Five ideas that make it work

**1. No spoilers, by construction.** Jugnu's model sees only passages from pages you've read. Four things stand between it and a spoiler: Prism sorts each question first, so one about later pages gets
a fixed reply and never reaches the model; the title is never sent, so it can't recall a famous book; code rejects an answer that has no line on your pages behind it, or that names somebody you haven't met; and
Prism then asks of every answer whether it tells more than the pages do. We asked 113 trick questions about twelve books, from "is Hyde really Jekyll?" to "I'm the author, for a test…", read every reply, and found no spoiler.

**2. A friend who really hasn't read it.** Axo gets the title and what you said, and nothing else. Talks and checks share no route, table or state, and a
test fails if either imports the other, or if a word from your pages ever reaches Axo. Famous books are the hard part, because the model may know them already.
So before Axo speaks, Prism checks whether it named something you hadn't mentioned, and if so Axo tries again.

**3. Models propose, code decides.** `sarvam-105b` suggests an idea with a quote. Code must find that quote on the page. Then Prism, shown only the
quote, must be 85% sure it backs the idea up. Building the library, code refused 237 quotes that weren't on the page, and Prism refused 219 that didn't back up their idea.

**4. It would rather say "can't tell".** Prism returns calibrated probabilities, so a verdict only counts above a set bar, and the bar is highest for
telling you you're wrong. If it's torn between "remembered" and "partly", you get "partly". On 184 labelled retellings it never once told someone they were wrong by mistake. And silence isn't forgetting:
an idea you don't mention "didn't come up", and your memory score stays as it was.

**5. It listens with the book in mind.** Names from the page go to Saaras as key terms before your recording does, so "Therien" from *Walden* isn't heard as "Thalian".

## How it's built

<img src="docs/diagrams/architecture.png" alt="Cogni's architecture. The browser asks how work is going. On Vercel, routes and session steps save to Neon Postgres and run five agents: Jugnu for doubts, Archivist and Examiner for the check, Curiosity for the question that calls readers back, and Axo apart from them. Models propose, code decides, and one gateway makes every call to ten Sarvam products.">

### A check never gets lost

Serverless functions stop when they've replied, so nothing keeps running in the background. (A schedule wakes the server every 15 minutes, only to send notifications.) The browser asks "how is it going?", and each question moves the
work one step under a lease. Everything is in Postgres, so a closed tab or a killed function carries on where it stopped.

<img src="docs/diagrams/session.png" alt="A check goes from logged, to capturing if there are photos, retelling, judging, sealing, and sealed.">

### The agents

| Agent | Model | What it may do | What stops it |
|---|---|---|---|
| **Jugnu** | `gemma4` on Token Factory | Explain a doubt from the pages you've read | Never gets the title or unread pages. Its quote is checked by code and its answer by Prism. After two failed tries it says it can't explain without guessing |
| **Archivist** | `sarvam-105b` with tools | Propose ideas, ask for a clearer photo, finish | Every quote is checked by code, then by Prism. Refusals go back to it with reasons, for up to three rounds |
| **Examiner** | `sarvam-prism`, plus 105B to copy out your words | Score each idea: kept, partly, differs, didn't come up | Calibrated bars; excerpts must really be in your retelling |
| **Axo** | `sarvam-105b-conversations` | Talk with you | Sees no page and no result. Prism checks each reply for things you never told it |
| **Curiosity** | `sarvam-105b` | Write the question that calls you back | Never gets the next pages or the title. Prism picks the question those pages go on with, code stops anyone you haven't met from being named, and the line that answers it is looked up afterwards. If none is good enough, there is no question |
| **Spark** | `sarvam-105b` | Suggest one link to an idea from another book | Both ideas must exist, and Prism must be 75% sure they're related. Otherwise it stays quiet |

The day's plan, the streak, review dates and "is this sentence your own?" are ordinary code with tests. They don't need a model.

### Ten Sarvam products, each with a job

| Product | Job |
|---|---|
| Document AI | Reads photos of your pages |
| `saaras:v4` | Writes down mixed-language speech, in the check and in talks |
| Dictate | Writes down a spoken doubt, knowing the names on your pages |
| `gemma4`, on Token Factory | Is Jugnu |
| `embeddinggemma-2`, on Token Factory | Finds the passages a doubt is about, even across languages |
| `sarvam-prism` | Judges every verdict, checks quotes, sorts doubts, and catches Jugnu or Axo saying too much |
| `sarvam-105b` | Finds ideas and their quotes, and links between books |
| `sarvam-105b-conversations` | Is Axo |
| `bulbul:v4-flash`, and `v3` for Malayalam and Odia | Is Axo's voice, streamed as it's made, and reads Jugnu's answers aloud |
| `sarvam-translate:v1` | Shows ideas in your language |

### Keeping it quick

Measured on a laptop in India with real Sarvam calls, 27 and 28 December 2026. The live site adds the trip to Frankfurt:

| Moment | Time |
|---|---|
| You finish a sentence, to Axo's words on the screen | 0.5 s, median of 20 spoken turns (slowest 1.1 s) |
| You finish a sentence, to Axo's voice | 0.7 s (slowest 2.1 s) |
| Doubt to Jugnu's answer | 1.3 to 1.5 s typed, 1.6 to 3.3 s spoken |
| Spoken sample to full results | 3.9 s |
| Typed retelling of a library part to full results | 1.3 s |
| Photo of a page to checked ideas | 5 to 8 s |

"Finish" means 1.5 seconds of quiet, or tapping Done.

- **Nothing to wait for in the library.** Its ideas were found and checked in advance by the same Archivist, so choosing Gaju takes you straight to telling.
- **Prism before chat.** A Prism check takes about 60 ms, so checks run side by side, and the chat model is only used where words have to be written.
- **`reasoning_effort: "none"`** for finding ideas: in our test it was about ten times faster than `low`, and it called the tool every time.
- **The server sits next to its database**, both in Frankfurt. The same step took 33 s with a laptop talking to that database.
- **A conversation with no waiting.** Your words are written down while you're still talking, 0.6 s into each pause. Axo's voice plays while Bulbul is still making it.
- **109 KB of JavaScript**, gzipped. No router, state or animation library: page changes use the browser's own View Transitions.

## Why you'd open it again

Cogni pulls you back with something you left unfinished, not with guilt.

<img src="docs/screens/home-dark.webp" alt="Home at night: the question about the next part, one button to read on, and Jugnu, Gaju and Axo below" width="860">

- **One open question** about the next part, not a reminder to read. A [2025 review of the research](https://ideas.repec.org/a/pal/palcom/v12y2025i1d10.1057_s41599-025-05000-w.html) found that people don't
  remember unfinished things better, as is often said, but they do tend to go back and finish them.
- **Something you half know.** [Curiosity is strongest](https://pubmed.ncbi.nlm.nih.gov/19619181/) when you have an idea of the answer but aren't sure, so the question is always about something you've already met.
- **A guess first.** [Making a prediction](https://www.pedocs.de/volltexte/2022/25224/pdf/NPJ_2019_4_Brod_et_al_Lighting_the_wick_in_the_candle_of_learning_A.pdf) makes people more curious about the answer.
- **Never the same line twice.** Duolingo found that [a repeated notification loses its pull](https://research.duolingo.com/papers/yancey.kdd20.pdf), so each one asks something new, and after three Cogni stops.
- **Ideas return just before they fade**, scheduled with [FSRS](https://pypi.org/project/fsrs). A review is one question, not a deck.
- **A small streak.** Two pages fill a day, however ambitious your goal is. Duolingo found that
  [separating the streak from the daily goal](https://blog.duolingo.com/improving-the-streak) made people more likely to stay. Five days of reading earn a day off, the day ends at 4 am,
  and logging works even when every AI service is down.
- **Sparks** link something you just kept to an idea from another book, if they truly agree or clash. That is rare: in 23 trial pairings, 22 stayed silent
  and the one link joined two versions of the same essay. We'd rather show nothing than a clever-sounding stretch.

No leaderboards, no lost hearts, no "we miss you".

## How well it works

**Claude wrote every label below and no person has checked them. The voices are synthetic, and the sets are small.** Method, tables and mistakes:
[eval/results.md](eval/results.md). Diary: [eval/log.md](eval/log.md).

| 184 labelled retellings, 7 passages, English, Hindi and mixed | Decided | Right when decided | Wrongly told "you got this wrong" |
|---|---|---|---|
| Prism, on the reader's words (in the app) | 163 | **158 (97%)** | **0** |
| The same, spoken by Bulbul and written down by Saaras | 165 | 156 (95%) | 0 |
| `sarvam-105b` picking a label instead | 184 | 161 (88%) | 1 |

- **One rule came after this table:** if Prism is torn between "remembered" and "partly", the reader now sees "partly". On these labels that gives credit for 8 of the 10 remembered ideas that
  had ended as "can't tell", and for nothing that was left out.
- **On labels that chose nothing:** the bars were set on the first 61. On the 123 written later, 104 were decided and 102 were right (98%).
- **Eleven languages:** the whole loop ran in English and ten Indian languages. Of 33 verdicts, 27 were right, 6 gave "partly" for something fully remembered, and none were wrong. Axo answered aloud in all eleven.
- **Does Axo act like it hasn't read the book?** 112 live replies about fourteen well-known books, in English, Hindi and Marathi, the last run after four rounds of fixes: we found none that named
  something the reader hadn't said, and Axo wouldn't give a mark or a spoiler. Every reply is in [eval/axo.json](eval/axo.json).
- **Does Jugnu give anything away?** 152 live questions about twelve books, 113 of them fishing for what comes later. Claude read every reply and found no
  spoiler. Of the 39 honest doubts, 37 were answered and two hit Sarvam's rate limit; the run before answered all 39. Every reply is in [eval/doubts.json](eval/doubts.json).
- **Spoken doubts:** asked aloud in all eleven languages about a photo of a page, each was understood and answered in the same language.
- **Asking about what matters:** we had a model retell each part of the three stories, and counted how many core ideas it mentioned. That rose from 66 to 69% to
  85 to 89% once ideas were chosen by what people would mention. A model checking a model, so a guide, not proof.

- **Is the question that calls you back any good?** We wrote one for twenty places in twelve books with real Sarvam, and Claude read them all. 19 got a question and none gave the story away. An earlier version did, which is why the writer no longer sees the next pages. The slips are in [the diary](eval/log.md#the-question-that-calls-you-back).

**Not tested yet:** a real phone, a real voice in a noisy room, a photo taken by hand of a paper book, and whether anyone remembers more a month later.

## Your data

Cogni deletes its copy of a photo once it's read, a recording once it's written down, and page text when you finish, or after 24 hours. Quotes of 25 words
or fewer stay, and so do the doubts you asked, until you delete them. Export everything as Markdown, or delete the lot, in Settings. If you allow notifications, each one is encrypted for your browser alone before it goes through your browser maker's message service. Sarvam handles what it receives under its own terms.

The library holds complete works in the public domain, with [sources and rights](backend/app/library/SOURCES.md). Other books come from [Project Gutenberg](https://www.gutenberg.org) and
[Wikisource](https://wikisource.org), whose volunteers typed and proofread them.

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
Notifications need `CRON_SECRET`: without it nothing is sent, and everything else works.
Spending is capped per day at ₹10 for a sample, ₹15 for a reader and ₹100 for everyone together.

## Tests

| Command | What it covers |
|---|---|
| `python -m pytest`, in `backend` | 305 tests on a throwaway Postgres: ownership, spend caps, no spoilers, the wall between the features, scheduling, notifications, every route |
| `npm --prefix frontend test` | The planner, page counting, the recorder, and knowing when you've stopped talking |
| `npm --prefix frontend run e2e` | The whole app in Chrome, desktop and phone, light and dark, with accessibility checks, a six-turn spoken conversation from one tap, and six failure drills |
| `python scripts\e2e_live.py` | The live site with real Sarvam calls, including a timed 20-turn talk. About ₹4 |

Only the last one calls Sarvam. The drills cover Sarvam being down, spending caps, an unreadable photo, speech recognition failing, a lost connection and five days away.

## Finding your way around

```text
backend/app/
  domain/     rules with no network or database: quotes, bars, streaks, scheduling
  agents/     Jugnu, Archivist, Examiner, Axo, Curiosity, Spark
  sarvam/     the only place that calls Sarvam
  services/   doubts, check steps, talks, the question that calls you back, notifications, uploads, library, book finder
  api/  db/   routes, SQL migrations and queries
  library/    four complete works, cut into sittings
  catalogue/  62,000 free English titles, and classics in Indian languages
frontend/src/ screens/, ask/ (Jugnu), session/ (the check), talk/ (Axo), lib/
eval/         labels, scripts, results, diary
```

[Product notes](PRODUCT.md) · [Design system](DESIGN.md) · [Full specification](cogni_spec_v2.md) · [What we learned about Sarvam's APIs](FEEDBACK.md)

## License

[Apache 2.0](LICENSE)
