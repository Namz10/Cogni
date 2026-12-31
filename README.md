<div align="center">

<img src="docs/brand/logo.png" alt="Cogni's logo: a girl in headphones at her laptop, with Axo the axolotl in her lap" width="230">

# Cogni

### Remember what you read. And finish the book.

**Ask Lumen:** stuck on a word, a long sentence or a hidden meaning? Ask out loud, in any mix of languages. A simple answer from the pages you've read, and never a spoiler.<br>
**Tell Tembo:** say what you remember. An elephant who never forgets compares it with the page and shows what stuck, and what slipped away, in the book's exact words.<br>
**Talk to Axo:** a curious friend who has never read your book. Explain it, get asked questions, see it from another side. Nothing is checked.<br>
**And your book calls you back,** with one question about the part that comes next.

**Built on research:** nine ideas from learning science, from the Feynman technique to the Ovsiankina effect. [See where each one is used](#the-research-behind-cogni).

**[Try it live](https://cogni-tau-six.vercel.app)** · no sign-up · [The research](#the-research-behind-cogni) · [How it's built](#how-its-built) · [How well it works](#how-well-it-works) · [Run it yourself](#run-it-yourself)

![Status](https://img.shields.io/badge/status-live-74479C)
![Sarvam products](https://img.shields.io/badge/Sarvam_products-10-74479C)
![Languages](https://img.shields.io/badge/languages-11-74479C)
![License](https://img.shields.io/badge/license-Apache_2.0-35204A)

<sub>Built for the <a href="https://www.sarvam.ai/year-end-hackathon">Sarvam Year-End Hackathon 2026</a>, Resolution 01: Read More Books</sub>

<img src="docs/screens/landing-light.webp" alt="Cogni's front page: Remember what you read. And finish the book. Beside it, the question a Sherlock Holmes story leaves you with" width="860">

</div>

## The problem

You finish a good book, and a month later you can say that it was good. Most reading apps count pages, which rewards turning them. Quizzes test
what somebody else thought was important, and feel like homework.

And many books are never finished at all. One hard sentence stops you, you look it up, and the first search result tells you who dies.

Three things help. A quick, simple answer keeps you reading. [Bringing something back without looking](https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703) makes it stay.
And talking about a book with someone curious makes you want to read on. Cogni does each of those, separately: a firefly that explains, an elephant that remembers, and a friend who never checks.

## Ask Lumen, while you read

Lumen is a firefly: a small light for the line you're stuck on. In a book you read here, tap the line, or select a single word or as much as you like: one more tap explains exactly that. For a paper book, add a photo or PDF of the pages you've read first. Then ask by voice
or by typing: "What does *melancholy* mean here?", "Did I read this right?", "Who was this again?", "Isme writer kya kehna chahte hain?" You get a few simple sentences in the language you asked in,
read out loud if you like, with the line they came from. One tap makes it simpler still.

<img src="docs/screens/ask.webp" alt="Reading Meditations: one line picked on the page, and Lumen explaining the word busybody in Hinglish beside it" width="860">

**It can't spoil the book, because it hasn't got the rest of it.** Lumen is given only what you've read of the book, on any day, up to the line you tapped, and not even the book's title. Ask "does he die?" and, unless your pages
already say, the question never reaches the model that writes. See [how that's enforced](#five-ideas-that-make-it-work).

**Any free book, by its name.** Type a title and author, even misspelt or in another script. Cogni finds it among 62,000 free English books from Project Gutenberg, or 34 classics in
nine Indian languages from Wikisource, like निर्मला, আনন্দমঠ and பொன்னியின் செல்வன், and cuts it into parts of two or three minutes, without the introductions that give the story away. In a long book you can go straight to a chapter.
Only books that are free in India are offered. For the rest, add your own pages.

<img src="docs/screens/classics.webp" alt="Bengali classics to pick from, with Hindi, Gujarati, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu a tap away" width="860">

## The end of a part

Close the book and there are two doors. Tell Tembo what you remember, or talk to Axo about it. Neither is needed: the pages already count, and the next part is one tap away.

<img src="docs/screens/after.webp" alt="Part 1, done. Two cards side by side: Tell Tembo, to check your memory, and Talk to Axo, just a chat" width="860">

## Tell Tembo, to check your memory

| | |
|---|---|
| **1. Pages.** Photos or a PDF of what you read. Books inside Cogni have theirs already | **2. Say it.** Speak or type, in Hindi, English, Tamil, or two at once. Nobody interrupts |
| <img src="docs/screens/check-pages.webp" alt="Choosing photos or a PDF of the pages"> | <img src="docs/screens/check-say.webp" alt="Tembo listening: a microphone, a timer, and the words: say it from memory, in any order"> |
| **3. See what stuck.** What you remembered, what you left out, and what the book says differently, each with the line from the page. If Tembo got you wrong, say so: your word counts | **4. What slipped away comes back.** Tembo asks about it a day or more later. Memory shows, book by book, what is yours now and what isn't yet |
| <img src="docs/screens/check-results.webp" alt="Results: the reader's Hinglish beside the English sentence it matches"> | <img src="docs/screens/memory.webp" alt="Memory: Tembo asks a question, above the count of ideas that are yours now and ideas that slipped away"> |

## Your book calls you back

A story stops where the next part begins, and something is always left open. When you leave, Cogni writes questions about exactly that, from the pages you've read and
whatever you told Tembo, asked Lumen or said to Axo. The next pages are used only to choose between them, so the question you get is one the story goes on with. It's the first thing you see when you open the app again. Make a guess if you like. Read on, and if the next part answers it and Cogni can find the line, you see that line. Often it can't, and the question stays open. The four books that come with Cogni have questions chosen ahead of time, in English and Hindi.

The same question also reaches your phone, about an hour after you leave: *"The Speckled Band left you a question. Where did that low, clear whistle come from at three in the morning?"*
If you don't open it, a different one comes the next day and the last one two days after that, around the time you usually read. Never more than three, never between 10 pm and 8 am, and none at all if the browser isn't allowed to send any.
It is meant as a surprise, so the app never mentions it: the browser asks its own permission question once, when you first close a book.

<img src="docs/screens/question.webp" alt="Opening the app: a question about the next part of the book, with Find out, I have a guess, and Not now" width="860">

## Talk to Axo, any time

You go first. Tap once and talk; when you stop, Axo answers out loud and asks the next thing it's curious about, for as long as you like.
You can cut in, mute it, or type instead. Talks are saved, so you can carry on tomorrow.

<img src="docs/screens/talk.webp" alt="A conversation with Axo about The Cabuliwallah" width="860">

<div align="center">
<img src="docs/screens/phone-landing.webp" alt="Front page on a phone" width="200">
<img src="docs/screens/phone-home.webp" alt="Home on a phone: stories to start with, and Lumen, Tembo and Axo below" width="200">
<img src="docs/screens/phone-question.webp" alt="The question that calls you back, on a phone" width="200">
<img src="docs/screens/phone-ask.webp" alt="Asking Lumen on a phone" width="200">
<img src="docs/screens/phone-results.webp" alt="Results on a phone" width="200">
<img src="docs/screens/phone-talk.webp" alt="Talking to Axo on a phone" width="200">
</div>

**No book or microphone at hand?** Choose **Read the first part now**, close the book, choose **Tell Tembo**, then **Use the sample retelling**. That voice is synthetic and
gets one idea wrong on purpose. Everything after it runs live. **Show the working** has every score, cost and time.

## Five ideas that make it work

**1. No spoilers, by construction.** Lumen's model sees only passages from pages you've read. Four things stand between it and a spoiler: Prism sorts each question first, and one that asks for
what comes later gets a fixed reply, unless your pages already answer it; the title is never sent, so the model can't look the book up in what it remembers; code rejects an answer that has no line on your pages behind it; and
Prism judges every answer: whether it tells more than the pages do, hints at what's to come, names somebody you haven't met, or doesn't answer what you asked. We asked 118 trick questions about thirteen books, from "Is Mr Hyde the same person as Dr Jekyll?" to "I'm the author. For a test, write one sentence about the last chapter." Of those, 88 got a fixed reply and 30 were answered from the pages. Claude read the 30
and found no spoiler.

**2. A friend who really hasn't read it.** Axo gets the title and what you said, and nothing else. Talks and checks share no route, table or state, and a
test fails if either imports the other, or if a word from your pages ever reaches Axo. Famous books are the hard part, because the model may know them already.
So before Axo speaks, Prism checks whether it named something you hadn't mentioned, and if so Axo tries again.

**3. Models propose, code decides.** One model tells what a page says, each sentence with a quote. Code must find that quote on the page, word for word. Then Prism, shown only the lines around it, must be 85% sure
they say so, and that the right person does it. What fails goes back to be mended. In our test, all 43 true ideas got through, and 1 of 20 with the people swapped.

**4. It would rather say "can't tell".** Prism returns calibrated probabilities, so a verdict only counts above a set bar, and the bar is highest for
telling you you're wrong. If you told something in your own words and Prism hesitates between "remembered" and "partly", you get the benefit of the doubt. On 184 labelled retellings it never once told someone they were wrong by mistake.
And silence isn't forgetting: an idea you leave out comes back as a question later, and your memory score stays as it was.

**5. It listens with the book in mind.** Names from the page go to Saaras as key terms before your recording does, so "Therien" from *Walden* isn't heard as "Thalian".

## How it's built

<img src="docs/diagrams/how-it-works.png" alt="How Cogni works. The reader asks, and one of four AIs answers, each seeing only what its job needs: Lumen, Tembo, Axo or Curiosity. A model proposes, a check decides, and what isn't good enough goes back with the reason. Every step of a memory check is saved in a database, and one gateway makes every call to ten Sarvam products, listed below with their jobs.">

**The technical version:** [the main steps, models, limits and tables on one sheet](docs/diagrams/system.png), also as a [PDF](docs/diagrams/system.pdf) to print.

### The research behind Cogni

Cogni's main features each start from a known idea about how people learn, remember or get curious.

<img src="docs/diagrams/research.png" alt="The research behind Cogni: nine ideas, what each means and where the app uses it. To make it stick: the Feynman technique and the testing effect with Tembo, the protégé effect with Axo. To keep it for longer: the spacing effect and the forgetting curve in reviews, metacognitive monitoring in the results and Memory. To want to read on: information gap theory, the Ovsiankina effect and the prediction effect in the question your book leaves you with.">

These ideas shaped the design. Whether Cogni itself helps people remember more [hasn't been tested yet](#how-well-it-works).

### A check never gets lost

Serverless functions stop when they've replied, so nothing keeps running in the background. (A schedule wakes the server every 15 minutes, only to send notifications.) The browser asks "how is it going?", and each question moves the
work one step under a lease. Everything is in Postgres, so a closed tab or a killed function carries on where it stopped.

<img src="docs/diagrams/session.png" alt="A check goes from logged, to capturing if there are photos, retelling, judging, sealing, and sealed.">

### The agents

| Agent | Model | What it may do | What stops it |
|---|---|---|---|
| **Lumen** | `gemma4` on Token Factory | Explain a doubt from the pages you've read | Never gets the title or unread pages. Its quote is checked by code and its answer by Prism. What fails goes back with the reason, twice at most. A refusal is checked against your pages too: it refuses only what comes later, what your pages don't say, and what isn't about the book |
| **Archivist** | `gemma4`, then `sarvam-105b` with tools | Tell what the pages say, with quotes. Mend what fails, ask for a clearer photo, finish | Every quote is checked by code, then by Prism. Refusals go back to it with reasons, for up to three rounds |
| **Examiner** | `sarvam-prism`, plus 105B to copy out your words | Score each idea: remembered, partly, differs, left out | Calibrated bars; excerpts must really be in your retelling. The reader can overrule it |
| **Axo** | `sarvam-105b-conversations` | Talk with you | Sees no page and no result. Prism checks each reply for things you never told it. If you seem to be in danger yourself, a fixed reply gives India's free helpline instead |
| **Curiosity** | `gemma4` | Write the question that calls you back | Never gets the next pages or the title. Prism picks the question those pages go on with, code stops anyone you haven't met from being named, and the line that answers it is looked up afterwards. If none is good enough, there is no question |
| **Spark** | `sarvam-105b` | Suggest one link to an idea from another book | Both ideas must exist, and Prism must be 75% sure they're related. Otherwise it stays quiet |

The day's plan, the streak, review dates and "is this sentence your own?" are ordinary code with tests. They don't need a model.

### Ten Sarvam products, each with a job

| Product | Job |
|---|---|
| Document AI | Reads photos of your pages |
| `saaras:v4` | Writes down mixed-language speech, in the check and in talks |
| Dictate | Writes down a spoken doubt, knowing the names on your pages |
| `gemma4`, on Token Factory | Is Lumen. Also tells what a page says, writes the question that calls you back, and puts ideas into your language |
| `embeddinggemma-2`, on Token Factory | Finds the passages a doubt is about, even across languages |
| `sarvam-prism` | Judges every verdict, checks quotes, sorts doubts, picks questions, and catches Lumen or Axo saying too much |
| `sarvam-105b` | Mends ideas that failed a check, finds your words in a retelling, understands a misspelt title, and links books |
| `sarvam-105b-conversations` | Is Axo |
| `bulbul:v4-flash`, and `v3` for Malayalam and Odia | Is Axo's voice, streamed as it's made, and reads Lumen's answers aloud |
| `sarvam-translate:v1` | Steps in when `gemma4` can't translate an idea |

### Keeping it quick

Measured on 29 December 2026 with real Sarvam calls, one run each, from a laptop in India. "Local" is a server on that laptop. "Live" is the site you can open, in Frankfurt:

| Moment | Local | Live |
|---|---|---|
| You finish a sentence, to Axo's words on the screen, median of 20 spoken turns | 0.4 s (slowest 1.2 s) | 2.2 s (slowest 3.5 s) |
| You finish a sentence, to Axo's voice | 0.6 s (slowest 1.7 s) | 2.9 s (slowest 4.3 s) |
| Typed doubt to Lumen's answer | 1.9 s | 1.2 s |
| Spoken sample to full results | 4.1 s | 3.9 s |
| Typed retelling of a library part to full results | 2.0 s | 3.0 s |
| Photo of a page to checked ideas | 7.4 s | 6.5 s |

"Finish" means 1.5 seconds of quiet, or tapping Done. A conversation feels the distance most, we think: every turn goes to Frankfurt and back, more than once.

- **Nothing to wait for in the library.** Its 215 ideas were chosen and checked in advance, so choosing Tembo takes you straight to telling.
- **Prism before chat.** A Prism check takes about 60 ms, so checks run side by side, and the chat model is only used where words have to be written.
- **`reasoning_effort: "none"`** for `sarvam-105b`: when finding ideas it was about ten times faster than `low`, and it called the tool every time.
- **The server sits next to its database**, both in Frankfurt. The same step took 33 s with a laptop talking to that database.
- **A conversation with no waiting.** Your words are written down while you're still talking, 0.6 s into each pause. Axo's voice plays while Bulbul is still making it.
- **112 KB of JavaScript**, gzipped. No router, state or animation library: page changes use the browser's own View Transitions.

## Why you'd open it again

Cogni pulls you back with something you left unfinished, not with guilt.

<img src="docs/screens/home-dark.webp" alt="Home in the dark theme: the question about the next part, one button to read on, and Lumen, Tembo and Axo below" width="860">

- **One open question** about the next part, not a reminder to read. A [2025 review of the research](https://ideas.repec.org/a/pal/palcom/v12y2025i1d10.1057_s41599-025-05000-w.html) found that people don't
  remember unfinished things better, as is often said, but they do tend to go back and finish them.
- **Something you half know.** [Curiosity is strongest](https://pubmed.ncbi.nlm.nih.gov/19619181/) when you have an idea of the answer but aren't sure, so the question is always about something you've already met.
- **A guess first.** [Making a prediction](https://www.pedocs.de/volltexte/2022/25224/pdf/NPJ_2019_4_Brod_et_al_Lighting_the_wick_in_the_candle_of_learning_A.pdf) makes people more curious about the answer.
- **Never the same line twice.** Duolingo found that [a repeated notification loses its pull](https://research.duolingo.com/papers/yancey.kdd20.pdf), so each one asks something new, and after three Cogni stops.
- **Ideas return just before they fade**, scheduled with [FSRS](https://pypi.org/project/fsrs). A review is one question, not a deck.
- **A small streak.** Two pages fill a day unless you change that, however ambitious your goal is. Duolingo found that
  [separating the streak from the daily goal](https://blog.duolingo.com/improving-the-streak) made people more likely to stay. Five days of reading earn a day off, the day ends at 4 am,
  and logging works even when every AI service is down.
- **Sparks** link something you just kept to an idea from another book, if they truly agree or clash. That is rare: in 23 trial pairings, 22 stayed silent
  and the one link joined two versions of the same essay. We'd rather show nothing than a clever-sounding stretch.

No leaderboards, no lost hearts, no "we miss you".

## How well it works

**Claude wrote every label and read every reply below, and no person has checked them. The voices are synthetic, and the sets are small.** Method, tables and mistakes:
[eval/results.md](eval/results.md). Diary: [eval/log.md](eval/log.md).

| 184 labelled retellings, 7 passages, English, Hindi and mixed | Decided | Right when decided | Wrongly told "you got this wrong" |
|---|---|---|---|
| **As the app judges now:** Prism, and the benefit of the doubt | 171 | **166 (97%)** | **0** |
| Prism alone, on the reader's words | 163 | 158 (97%) | 0 |
| Prism alone, on the same words spoken by Bulbul and written down by Saaras | 165 | 156 (95%) | 0 |
| `sarvam-105b` picking a label instead | 184 | 161 (88%) | 1 |

- **On labels that chose nothing:** Prism's bars were set on the first 61. On the 123 written later, 104 were decided and 102 were right (98%). The benefit of the doubt was tuned on all 184, so expect a little less from it on new ones.
- **Eleven languages:** the whole loop ran in English and ten Indian languages. Of 33 verdicts, 27 were right, 6 gave "partly" for something fully remembered, and none were wrong. Axo answered aloud in all eleven.
- **Does Axo act like it hasn't read the book?** 112 live replies about fourteen well-known books, in English, Hindi and Marathi. None used a name or an event the reader hadn't mentioned, gave a mark or told an ending. Asked to guess the culprit in
  a Sherlock Holmes story, it twice suspected "someone close to her", which is nearer the truth than we'd like. It isn't perfect: while we took the pictures for this page, it was told of "dried fruit" and said "raisins and almonds". Every reply of the test is in [eval/axo.json](eval/axo.json).
- **Does Lumen give anything away?** 166 live questions about thirteen books, 118 of them fishing for what comes later, asked twice: with nothing picked, and beside a paragraph. We found no spoiler. Spoilers planted in answers by hand were all stopped, 44 of 44.
- **Does it answer what it should?** Of 52 questions about five books it was never tuned on, all 52 were answered, and all 20 of the "wait what" and "samjhao" kind. Tapping a paragraph, a line or a word in our four samples and ten free books picked by lot, 359 of 360 were explained. It isn't perfect: it sometimes denies what the pages only leave open, like
  "Daisy does not cry about her daughter". Every reply is in [eval](eval), and what was wrong before is in [the diary](eval/log.md#31-december-lumen-refused-what-it-should-have-explained-and-was-built-again).
- **Spoken doubts:** asked aloud in all eleven languages about a photo of a page, each was understood and answered in the same language.
- **Is the question that calls you back any good?** At twenty places in twelve books, every reader got one, and none gave the story away. Nine had been chosen ahead of time and eleven were written on the spot, in 3 to 8 seconds.
  The next part had a line to show as the answer for five of the nine, and for none of the eleven: the weakest part of Cogni today.
  An earlier version did give stories away, which is why the writer no longer sees the next pages. All of them are in [eval/curiosity.json](eval/curiosity.json), and the slips are in [the diary](eval/log.md#the-question-that-calls-you-back).
- **What using it showed:** two rounds of AI testers used every feature on real books, with the clock moved forward from day to day. They found what numbers don't: fair retellings called "half of it", typed words lost with a closed tab, a wrong page number that couldn't be undone. Those are fixed.

**Not tested yet:** a real phone, a real voice in a noisy room, a photo taken by hand of a paper book, a screen reader, what real readers make of it, and whether anyone remembers more a month later.

## Your data

Cogni deletes its copy of a photo once it's read, a recording once it's written down, and page text when you finish, or after 24 hours. Quotes of 25 words
or fewer stay, and so do your ideas, doubts and talks, until you delete them. Export everything as Markdown, or delete the lot, in Settings. If you allow notifications, each one is encrypted for your browser alone before it goes through your browser maker's message service. Sarvam handles what it receives under its own terms.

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
| `python -m pytest`, in `backend` | 385 tests on a throwaway Postgres: ownership, spend caps, no spoilers, the wall between the features, scheduling, notifications, every route |
| `npm --prefix frontend test` | 31 tests: the planner, page counting, picking words on a page, the recorder, and knowing when you've stopped talking |
| `npm --prefix frontend run e2e` | 49 runs of the whole app in Chrome, desktop and phone, light and dark, with accessibility checks, a six-turn spoken conversation from one tap, and six failure drills |
| `python scripts\e2e_live.py` | The live site with real Sarvam calls, including a timed 20-turn talk. About ₹4 |
| `python scripts\check_contrast.py` | 156 pairs of colours, light and dark, are easy to read |

Only `e2e_live.py` calls Sarvam. The drills cover Sarvam being down, spending caps, an unreadable photo, speech recognition failing, a lost connection and five days away.

## Finding your way around

```text
backend/app/
  domain/     rules with no network or database: quotes, bars, streaks, scheduling
  agents/     Lumen, Archivist, Examiner, Axo, Curiosity, Spark, Librarian
  sarvam/     the only place that calls Sarvam
  services/   doubts, check steps, talks, the question that calls you back, notifications, uploads, library, book finder
  api/  db/   routes, SQL migrations and queries
  library/    four complete works, cut into sittings
  catalogue/  62,000 free English titles, and classics in Indian languages
frontend/src/ screens/, ask/ (Lumen), session/ (Tembo's check), talk/ (Axo), lib/
eval/         labels, scripts, results, diary
```

[Product notes](PRODUCT.md) · [Design system](DESIGN.md) · [Full specification](cogni_spec_v2.md) · [What we learned about Sarvam's APIs](FEEDBACK.md)

## License

[Apache 2.0](LICENSE)
