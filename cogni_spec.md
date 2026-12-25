# Cogni

**Read it. Say it. Keep it.**

| | |
|---|---|
| Document | `spec.md`, the single source of truth for Cogni |
| Version | 1.0, 23 December 2026 |
| Owner | Namita (solo) |
| Event | Sarvam Year-End Hackathon, 25–30 December 2026 |
| Track | Resolution 01, Read More Books: "Build something that helps people read more and remember it." |
| Stack | Python 3.12, FastAPI, SQLite; React, TypeScript, Vite |
| Status | Design. No code written yet |

**How to read this file.** MUST means the build is wrong without it. SHOULD means drop it only with a reason written in the decision log (§24). **[VERIFY]** marks anything that has to be tested against the live API before code depends on it.

**Contents:** 1 Hackathon facts · 2 Problem · 3 Solution · 4 What is new, and what is not · 5 Your notes and diagram, mapped · 6 User journeys · 7 Features · 8 Architecture · 9 Agents · 10 Sarvam usage · 11 Algorithms · 12 Database · 13 API · 14 Frontend · 15 Security and privacy · 16 Reliability · 17 Evaluation and tests · 18 Cost · 19 Setup on Windows · 20 Repository · 21 Build plan · 22 Demo · 23 Risks · 24 Decision log · 25 Rules for coding agents · 26 Sources

---

## 1. Hackathon facts

Checked on 23 December 2026 against the official page. Re-check on 25 December and in Discord.

| Item | What the page says | What Cogni does about it |
|---|---|---|
| Dates | Kickoff 25 Dec, submissions close 30 Dec | Build plan in §21 |
| Team | Solo or up to 4 | Solo |
| Sarvam products | At least one; mixing more earns more leaderboard points | Five product families, each load-bearing (§10) |
| Winners | One winner per track, no 2nd or 3rd | Optimise for Resolution 01 only |
| Scoring | Leaderboard 10%, judges' full review 90% | Product quality first, points by habit |
| Repo | Public; scanned for Sarvam products used and number of commit days | Commit every day, call Sarvam from committed code |
| Social | Post on X, LinkedIn or Instagram, tag @SarvamAI and @SarvamForDevs, submit each link through the form | One post a day |
| Progress | Leaderboard update form, using the registered email | After each day's push |
| Extra | +5 points for detailed product feedback | Keep `FEEDBACK.md` while building |
| Submission format | To be shared on Discord before 30 Dec | **Unknown. Watch Discord** |
| Judging criteria | Not published on the page | **Unknown.** §22 assumes: does it work, is it useful, is Sarvam used well |

**Actions before 25 Dec (no product code):** register, join Discord, create the API key, note your dashboard rate limits, and ask in Discord whether code written before kickoff is allowed. Until answered, keep the public repo empty.

---

## 2. Problem

### 2.1 Problem statement

> Students and working readers finish pages and lose them. Days later they cannot say what the chapter argued. Highlighting feels like progress but asks nothing of memory. Flashcard tools work, but the reader has to make the cards and grade themselves. And many Indian readers read in English while they think and explain in Hindi, Marathi or a mix, so "explain it back" in polished English is a second task on top of remembering.
>
> **Cogni closes the gap between turning a page and being able to tell someone what was on it.**

The last sentence of the problem (language) is a hypothesis. Test it in §17.4 with five real people before saying it in the demo.

### 2.2 Who it is for

| Persona | Situation | What they need |
|---|---|---|
| **Primary: the student reader** (you) | Reads non-fiction in English, explains in a code-mix, has 15–30 minutes a day | Low effort to log, honest feedback, a reason to return |
| Secondary: the purpose reader | Skims for a talk, a report, an exam | Keep only what serves the question |
| Secondary: the friend or parent | Hears what the reader learned | No signup, their own language, 1 minute |

Not for: replacing books with summaries. **Cogni never summarises a book you have not read.**

### 2.3 Why the obvious designs fail

| Obvious design | Why it fails |
|---|---|
| Page tracker with streaks | Rewards turning pages; says nothing about memory |
| "Chat with your book" | The AI does the thinking; the reader watches |
| Auto-generated quiz | Recognition is easier than recall |
| Self-rated flashcards | Easy to be generous to yourself |
| AI grades you from its own knowledge of the book | It can be confidently wrong about your edition or your page |

### 2.4 Research basis

- **Retrieval practice** (recalling instead of re-reading) has a medium-sized benefit in meta-analyses (Rowland 2014, g ≈ 0.50).
- **Spaced retrieval** beats massed retrieval (Latimier et al. 2021, g ≈ 0.74). The same analysis found no significant difference between expanding and uniform spacing, so Cogni does **not** claim that 1→5→14→30 is a magic sequence.
- **Feedback** after retrieval usually improves on retrieval without it.
- **Explaining to others** is the premise of your note 4 and of the teach-back design. Treat it as a well-motivated design choice. Do not quote a percentage for it anywhere in the product.

---

## 3. Solution

### 3.1 One paragraph

You read a paper book or your own PDF. You tap **Done reading**, enter the page range, and photograph the pages you most want to keep. Then you close the book and **say** what you got from it, in any mix of languages. Cogni compares what you said with what is on those pages, idea by idea. A student who has **never seen the book** asks you about the parts your explanation left thin. Every idea then gets its own memory schedule, updated from what you actually demonstrated. When you come back, Cogni opens with a short "previously" built from your own words.

### 3.2 The core loop

```mermaid
flowchart LR
  A[Read] --> B[Snap 1 to 6 pages]
  B --> C[Close book, say it]
  C --> D[See what you kept, missed, mixed up]
  D --> E[Teach the student who never read it]
  E --> F[One-line takeaway and action]
  F --> G[Ideas scheduled]
  G --> H[Short spoken reviews]
  H --> I["Previously, in your words"]
  I --> A
```

### 3.3 Inputs and outputs

| Input (from the reader) | Output (to the reader) |
|---|---|
| Book title, page range, purpose | Daily plan and streak |
| Page photos or PDF pages (optional) | Ideas, each linked to a short source quote |
| Spoken or typed retelling | Kept / shaky / missed / mixed-up report |
| Answers to the student | A better explanation, saved |
| One-sentence takeaway and action | Knowledge Vault, Markdown export |
| Review answers | Next review date per idea, memory map |
| A friend's question | A real conversation about the book |

### 3.4 Product principles

1. **The reader does the thinking.** Cogni never writes the takeaway, the explanation or the answer for you.
2. **No source, no verdict.** Without page text, nothing is marked right or wrong.
3. **Every correction shows its evidence.** "You mixed this up" always comes with the quote.
4. **Unsure means ask.** A low-confidence judgement becomes a question, never a red mark.
5. **Never lock reading.** Rewards unlock; books do not.
6. **No guilt.** No shaming copy, no countdown threats, no fake urgency.

---

## 4. What is new, and what is not

Be exact about this in the demo. A judge who knows the space will respect it.

### 4.1 Already exists

| Product | What it already does |
|---|---|
| Recall (Bumpkin Labs) | Explain in your own words, AI says what you missed, SM-2 scheduling, from imported highlights |
| Chapterly | Turns highlights into spaced-repetition cards, adds an AI tutor |
| Recora | Answer aloud, AI says what you missed (aimed at medics) |
| Anki, Readwise | Scheduling and highlight review |

**So "talk about the book and be told what you missed" is not new, and Cogni MUST NOT claim it is.** This was a short search, not a market survey.

### 4.2 Cogni's five engineering bets

I did not see these in the products above. Do not say "first ever".

| # | Name | What it is | Why it is hard |
|---|---|---|---|
| **N1** | **The Source-Blind Student** | The teach-back agent is built so it cannot read the book. It sees only your words and at most one leak-checked cue | Enforced by code and a test, not by a prompt |
| **N2** | **Doubt becomes a question** | Grading uses calibrated probabilities. Below threshold, Cogni asks you instead of judging | Needs thresholds measured on your own labelled data |
| **N3** | **Evidence-weighted memory** | Each idea has its own FSRS state, updated by how you recalled it (unprompted, cued, wrong), never by a self-rating button. Silence about a detail is not treated as forgetting | Mapping speech to memory evidence without punishing omissions |
| **N4** | **Proof-carrying ideas** | Every extracted idea must quote the page, and code checks the quote exists before the idea is stored | Rejects invented ideas deterministically, despite OCR noise |
| **N5** | **Read in English, keep it in your mix** | The page is English; you retell in code-mixed speech; names from the page bias speech recognition | Cross-lingual judging plus keyterm biasing |

Supporting idea: **The Relay**, where the listener is a real person (§7.7).

---

## 5. Your notes and your diagram, mapped

### 5.1 Scribble-01

| Your note | In Cogni |
|---|---|
| Low-friction daily page goals | §7.1: one tap, floor goal of 2 pages, adaptive suggestion |
| Visual streak counter | §7.1: streak with earned rest days |
| "Quit List" permission slip | §7.6: quit ritual that keeps what you learned |
| Forced 1-sentence takeaway before logging | §7.3: the **Seal**. A session is not sealed without it |
| Spaced repetition at 1, 5, 14 days | §11.4: ladder kept as a selectable mode (with your 30); FSRS is the default |
| Purpose determines how you read | §7.2: three reading lenses that change extraction and grading |
| Skimming for a sermon or talk | §7.2: **Hunt** lens |
| Tell someone what you learn | §7.4 (student) and §7.7 (real person) |
| Stretch thinking and apply it | §7.3: action line, followed up in a later review |
| Gamified session unlocking | §7.8 |
| Agent writes what you said and tells what you missed | §7.3 and Examiner agent (§9) |

### 5.2 Architecture diagram: keep, change, why

| Diagram component | Verdict | In Cogni |
|---|---|---|
| Session Logger & Feynman Form | Keep, make voice-first | Session screen; typing always available |
| Jim Kwik action prompt | Keep | "What will you do with this?" (optional), resurfaced after 5 days |
| Active Recall Reviewer (blur + pass/fail) | Change | A blur reveals text you then judge yourself. Cogni asks, you answer, then the quote appears |
| Knowledge Vault & Exporter | Keep | Vault with source quotes; `.md` export |
| Habit Tracker (20-page target) | Keep, personalise | Your goal, not a hard-coded 20 |
| Header stats (streak, ideas saved) | Keep, add one | Add "ideas likely remembered today" |
| State & DOM controller, `render()` | Replace | React state + server as truth |
| Ladder 1→5→14→30, reset to 1 on failure | Keep as option | Default FSRS; define behaviour after day 30 (stay at 30) |
| Habit & rollover engine | Keep, fix | See bug risk below |
| `localStorage` | Replace | SQLite on the server; IndexedDB only as an offline outbox |
| Markdown Blob download | Keep | Server-generated export |

**Two faults to avoid from the diagram**

1. **Day boundary.** If "YYYY-MM-DD" comes from `toISOString()`, it is the UTC date, so in India the day rolls over at 05:30. Cogni stores the user's IANA time zone and computes the local day on the server.
2. **Data loss.** `localStorage` lives on one device and can be cleared by the browser or the user. A memory product cannot forget its own memory.

| Design decision in diagram | Cogni's position |
|---|---|
| 1 Zero backend | Dropped: API keys cannot live in a browser, and agents need durable state |
| 2 Single state store | Spirit kept: one source of truth, now the database |
| 3 SuperMemo-lite ladder | Optional mode |
| 4 Recall mask | Replaced by answer-first reveal |
| 5 Data sovereignty | Kept and extended: export everything, delete everything |

---

## 6. User journeys

### 6.1 First run (under 2 minutes)

1. Name, password, time zone (auto-filled), explanation language.
2. Add one book: title, author, total pages (optional), why you are reading it.
3. Pick a daily goal: 2, 5, 10, 20 or custom.
4. Land on **Today**, with one button: **Start reading**.

No tour, no empty dashboard full of zeros.

### 6.2 The daily session (target: 3–5 minutes after reading)

| Step | Screen | Reader does | System does |
|---|---|---|---|
| 1 | Done reading | Enters from/to page | Saves pages at once. The habit counts even if everything else fails |
| 2 | Keep these | Snaps 1–6 pages (skippable) | Uploads, starts parsing in the background |
| 3 | Close the book | Holds the mic, retells for 30–120 s | Records in 25 s chunks |
| 4 | What stuck | Reads the report | Transcribes with page names as keyterms, judges each idea |
| 5 | The student | Answers 1–3 questions | Probes thin or uncertain spots |
| 6 | Seal it | Writes one sentence, optional action | Schedules ideas, updates streak |

Parsing and extraction run **while the reader is talking**, so waiting time is hidden behind useful work.

### 6.3 Review (2–4 minutes)

Cogni shows at most 8 due ideas. Each is a question. You answer by voice or text. Then you see the verdict, the quote and the next date. Stop any time; unanswered ideas stay due with no penalty.

### 6.4 Coming back after a gap

No broken-streak screen. Show: "Previously, in your words" (20 s audio), one question the student still has, and a 2-page goal.

---

## 7. Features

Priority: **P0** must ship, **P1** should ship, **P2** only if ahead of plan.

### 7.1 Habit engine (P0)

- **Daily page goal**, user chosen. A **floor** of 2 pages keeps the streak on bad days.
- **Streak** counts local days where pages ≥ floor. The full goal is shown separately as a filled ring.
- **Rest days:** every 5 reading days earns 1 rest day, maximum 2 banked, spent automatically.
- **Goal suggestion** (P1): weekly, median pages over the last 14 reading days, limited to ±20% of the current goal. Always asks; never changes it silently.
- **Calendar heat strip** of the last 12 weeks.

### 7.2 Reading lenses (P0)

Chosen per book, changeable per session.

| Lens | For | Extraction | Grading |
|---|---|---|---|
| **Absorb** | Non-fiction you want to know | Claims, reasons, examples | Core claims matter most |
| **Hunt** | A talk, sermon, report, exam | Only ideas that answer your stated question | Did you capture what serves the question? |
| **Story** | Fiction, biography | Events, motives, changes | Order and causes; never spoils later pages |

In Hunt, pages with nothing relevant are reported as such ("nothing here for your question"), which is permission to skim.

### 7.3 Retell, report and Seal (P0)

- Voice or text. A visible live timer, no score while speaking.
- Report has four groups: **Kept**, **Shaky**, **Not mentioned**, **Mixed up**. "Not mentioned" is neutral grey, not red.
- Every item expands to the page quote and "where you said it".
- **"That's not what I said / Cogni is wrong"** button on every verdict. It overrides the verdict, is logged, and feeds the evaluation set.
- **Seal:** one sentence in your own words. Checks: at least 6 words, not a copy of a page sentence (§11.7). Optional **action** line.
- **No-source mode:** no photos means no grading. Your retelling and takeaway become ideas labelled **your words, unchecked**, and are reviewed against what you said before.

### 7.4 The Source-Blind Student (P0)

A character who has not read the book and wants to understand it.

- Asks one short question at a time, at most 3 per session, and can be ended any time.
- Asks what a curious newcomer would ask: "why did that happen?", "what does that word mean?", "can you give an example?"
- Says back its current understanding, so you can hear where your explanation misled it.
- Speaks with Bulbul (mute toggle, text always shown).
- **Never** supplies facts about the book.

### 7.5 Spoken review and Vault (P0)

- Question forms rotate: *what*, *why*, *give an example*, *how would you use this*.
- **Vault:** search, filter by book and state, quote per idea, edit or delete any idea.
- **Export:** Markdown with front matter, readable in Obsidian and Notion (P0, it is cheap).
- **Memory map** (P1): one dot per idea; brightness = predicted recall probability today, from the scheduler. A list view gives the same data accessibly. No decoration that does not mean something.

### 7.6 Quit List (P1)

- Cogni may ask "Still want this one?" when a book has had no session for 10 days **and** you have read other books since. At most once per book per month.
- Quit ritual: say in one sentence what you got and why you are stopping. Then choose **keep its ideas** or **release them**.
- The Quit List is shown as a shelf of choices, never as failures.

### 7.7 The Relay: tell a real person (P1)

1. After a session, tap **Tell someone**.
2. Record up to 30 s about one idea.
3. Choose the listener's language. Cogni creates a link that expires in 7 days.
4. The listener, with no account, plays your real voice and reads the translation (or hears it through Bulbul), then records one question back.
5. You answer. That answer counts as a retrieval event for the idea.

### 7.8 Unlocks (P2)

Earned by demonstrated recall, never by buying or by time spent in the app.

| Unlock | Condition |
|---|---|
| Student's harder questions ("but what about…") | 5 sealed sessions |
| Connect mode: relate ideas from two books | 2 books with 10 ideas each |
| Chapter Teach-Out: 3-minute talk with full coverage report | All photographed pages of a chapter sealed |

### 7.9 "Previously, in your words" (P1)

Before the next session: 2–3 sentences stitched from your own earlier sentences, read by Bulbul, ending with one open question the student still has. It uses only pages you have logged, so it cannot spoil.

### 7.10 Not in v1

Social feed, leaderboards, friend comparisons, book store, AI book summaries, voice cloning, native mobile apps, EPUB or Kindle import.

---

## 8. Architecture

### 8.1 System

```mermaid
flowchart TB
  subgraph Client["React PWA (phone and desktop)"]
    UI[Screens] --- REC[Recorder: 16 kHz WAV] --- OUT[IndexedDB outbox]
  end
  subgraph Server["FastAPI process"]
    API[HTTP API + SSE]
    ORC[Session state machine]
    Q[(Durable job queue)]
    subgraph Agents
      AR[Archivist]
      EX[Examiner]
      ST[Student]
      CO[Coach]
    end
    CORE[Deterministic core: verifier, scheduler, streaks, budgets]
    GW[Sarvam gateway: retry, rate limit, cost ledger, cache]
  end
  DB[(SQLite WAL)]
  SV[Sarvam APIs]
  Client <--> API
  API --> ORC --> Q --> Agents
  Agents --> CORE --> DB
  Agents --> GW --> SV
  Q --- DB
```

### 8.2 The rule that keeps this from being a wrapper

**Models propose; code decides.**

| Decided by models | Decided by code only |
|---|---|
| Which ideas a page contains | Whether an idea's quote exists on the page |
| Probability that an idea was recalled | Thresholds, ratings, review dates |
| What to ask next | Turn limits, what each agent can read |
| Wording of a recap | Streaks, budgets, ownership, deletion |

No agent can write a review date, a streak or a user record directly.

### 8.3 Session state machine

```mermaid
stateDiagram-v2
  [*] --> LOGGED: pages saved
  LOGGED --> CAPTURING: photos added
  LOGGED --> RETELLING: skip photos
  CAPTURING --> RETELLING: upload accepted
  RETELLING --> JUDGING: audio or text complete
  JUDGING --> PROBING: thin or uncertain ideas
  JUDGING --> SEALING: nothing to probe
  PROBING --> SEALING: done or ended by reader
  SEALING --> SEALED: takeaway accepted
  SEALED --> [*]
```

`CAPTURING` work (parse, extract) continues in the background while the session is in `RETELLING`; `JUDGING` waits for both. Every state is persisted, so a closed tab resumes where it stopped. Invalid transitions return `409`.

### 8.4 Stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.12, TypeScript | Your stack; typed both ends |
| API | FastAPI, Pydantic v2, Uvicorn (1 worker) | Async, typed contracts, little code |
| Database | SQLite, WAL mode, `STRICT` tables | ACID, zero setup on Windows, fast for this load |
| Data access | Plain SQL in a repository layer, numbered `.sql` migrations | Visible queries, no ORM surprises |
| Jobs | A `jobs` table and an asyncio worker | Durable, no Redis |
| Scheduling | `fsrs` 6.3.x (py-fsrs) | Published algorithm, maintained library |
| Text matching | `rapidfuzz` | Span verification |
| Images | `Pillow`, `img2pdf`, `pypdf` | Re-encode, strip metadata, page ranges |
| Auth | `argon2-cffi`, server sessions | Simple and safe |
| Sarvam | `sarvamai` ≥ 0.1.50 plus `httpx` | Official SDK; raw HTTP where the SDK lags |
| Frontend | React, Vite, TanStack Query, React Router, CSS Modules | Small, fast, no component-kit look |
| Tests | pytest, Vitest, Playwright | |
| Deploy | One Docker image with a persistent disk, HTTPS | One moving part |

**No LangChain or agent framework.** The agent loop is about 150 lines you can explain to a judge.

**About ACID:** your message said "asset-property aligned"; this spec reads that as **ACID**.

---

## 9. Agents

Four agents. Each has its own context, tools, budget and failure behaviour.

### 9.1 Shared agent runtime

```python
async def run_agent(spec: AgentSpec, ctx: AgentContext) -> AgentResult:
    messages = spec.build_messages(ctx)          # only what this agent may see
    for step in range(spec.max_steps):
        reply = await gateway.chat(spec.model, messages, tools=spec.tool_schemas)
        trace.record(spec.name, step, reply)
        if not reply.tool_calls:
            return spec.finish(reply, ctx)
        messages.append(reply.as_message())
        for call in reply.tool_calls:            # may be several; handle all
            args = spec.validate(call)           # Pydantic; errors go back to the model
            result = await spec.tools[call.name](ctx, args)
            messages.append(tool_message(call.id, result))
    return spec.fallback(ctx)                    # never loop for ever
```

Rules: tools are bound to the signed-in user inside `ctx`, so a model can never pass a `user_id`. Sarvam documents that `sarvam-105b` accepts but does not enforce `parallel_tool_calls=false`, so the loop handles several calls. Always set `reasoning_effort` explicitly; the docs disagree on the default.

### 9.2 Agent 1: the Archivist

*Turns pages into proof-carrying ideas.*

| | |
|---|---|
| Model | `sarvam-105b`, `reasoning_effort="low"`, temperature 0.2 |
| Sees | Page text of this session, lens, Hunt question |
| Max steps | 6 |

| Tool | Does |
|---|---|
| `parse_pages()` | Runs Document AI Parse, returns text per page and a quality flag |
| `request_retake(page, reason)` | Asks the reader for a clearer photo (at most once) |
| `propose_ideas(ideas[])` | Submits ideas; code verifies each and returns rejects with reasons |
| `get_book_terms()` | Names and terms already known for this book |
| `commit_ideas()` | Stores verified ideas in one transaction |

Idea schema:

```json
{
  "text": "Plain-language statement of one idea",
  "quote": "Exact words from the page, 5 to 25 words",
  "page": 42,
  "kind": "claim | reason | example | event | definition",
  "importance": 3,
  "cue": "A question that does not give away the answer",
  "answer_terms": ["words that would give it away"],
  "keyterms": ["names", "special terms"]
}
```

Its judgement: what counts as one idea, what is core, whether a page is too blurred, what matters for this lens. Cap: 12 ideas per session, at most 5 marked core.

**Fallback:** if extraction fails twice, continue in no-source mode and keep the job for retry.

### 9.3 Agent 2: the Examiner

*Finds what the reader actually demonstrated.*

| | |
|---|---|
| Model | `sarvam-105b` for planning, `sarvam-prism` for judgements |
| Sees | Ideas and quotes, the reader's transcript |
| Max steps | 5 |

| Tool | Does |
|---|---|
| `judge_ideas(idea_ids)` | One Prism request, one `choice` question per idea |
| `locate_in_transcript(idea_id)` | Returns the closest sentence the reader said |
| `queue_probe(idea_id, reason)` | Marks a thin or uncertain idea for the Student |
| `finalise_report()` | Writes verdicts; code derives evidence events |

Its judgement: which 1–3 gaps are worth a question. Priority: possible contradiction on a core idea, then uncertain core, then missing core, then thin supporting idea. It never changes a probability.

### 9.4 Agent 3: the Student

*Has not read the book.*

| | |
|---|---|
| Model | `sarvam-105b-conversations` (built for real-time dialogue, no reasoning); tool calling on this variant **[VERIFY]** |
| Sees | The reader's own words, book **title**, at most one cue per turn |
| Never sees | Page text, quotes, idea text, verdicts |
| Max turns | 3 |

| Tool | Does |
|---|---|
| `get_reader_words()` | Retelling and answers so far |
| `get_next_cue()` | The next leak-checked cue, or nothing |
| `ask(question)` | Sends text and speech to the reader |
| `end_conversation(my_understanding)` | Says back what it understood |

**The information firewall (N1)**

- `StudentContext` is a separate class holding only `reader_utterances`, `title`, `cues`. It has no database handle and no repository.
- `cues` pass `leak_check(cue, answer_terms)` before entering the context.
- A test plants a unique nonsense word in every page, quote and idea, runs the Student with a recording fake model, and fails if that word appears in any request.

Honest limit: the underlying model may know a famous book from training. The prompt forbids using outside knowledge, and an output check drops any question containing that idea's `answer_terms`. The firewall guarantees what **Cogni sends**, not what a model has memorised. Say it that way.

### 9.5 Agent 4: the Coach

*Decides what today should look like.*

| | |
|---|---|
| Model | `sarvam-105b`, low reasoning |
| Sees | Counts, dates, book states, due ideas, the reader's own takeaways |
| Runs | On first open of the local day, and after a session |
| Max steps | 5 |

| Tool | Does |
|---|---|
| `get_reading_stats()` | Pages, gaps, streak, rest days |
| `get_due_ideas(limit)` | Ranked by §11.5 |
| `set_today_plan(book_id, pages, review_count)` | Validated against bounds in code |
| `propose_quit_check(book_id)` | Only if the rule in §7.6 is met |
| `compose_previously(sentence_ids)` | Selects the reader's sentences and adds joining words |

**Fallback:** a deterministic plan (last book, floor goal, top due ideas). The Today screen never waits for a model: it renders the last plan and updates over SSE.

### 9.6 Who may touch what

| Data | Archivist | Examiner | Student | Coach |
|---|---|---|---|---|
| Page text | read | no | no | no |
| Ideas and quotes | write | read | **no** | read own-word fields |
| Transcript | no | read | read | no |
| Verdicts | no | write | no | counts only |
| Schedule | no | no (code derives) | no | read |
| Plan | no | no | no | write |

---

## 10. Sarvam usage

| Product | Model / endpoint | Job in Cogni | Why it matters |
|---|---|---|---|
| Document AI Parse | `sarvam-vision-v1` | Page photo or PDF to text | Source of truth for grading |
| Speech to text | `saaras:v4`, `mode="codemix"`, `keyterms` | Retelling, answers, listener questions | Code-mix and book names |
| Sarvam 105B | `sarvam-105b`, `sarvam-105b-conversations` | Agent reasoning, tools, the Student | Agentic core |
| **Sarvam Prism** | `POST /v2/systemone` | Calibrated recall judgements | The heart of N2 |
| Text to speech | `bulbul:v4-flash` | Student voice, "previously" | Makes it a conversation |
| Translation | Mayura / Sarvam-Translate | Relay listener's language | Real family and friends |

Core three, if anything is cut: **Saaras, Prism, Document AI**, on top of 105B.

### 10.1 Speech to text

- REST accepts at most **30 s** per request, so the client cuts at the quietest point between 20 and 28 s.
- Chunks upload as you speak. Transcription waits up to 8 s for page keyterms, then runs either way.
- `keyterms`: at most 50, each at most 64 characters. They bias recognition and do not guarantee a term.
- `language_code`: the reader's choice, or auto-detect **[VERIFY]**.
- Always show the transcript and let the reader fix it before judging matters.

### 10.2 Prism judgement

One request per batch of up to 12 ideas. The retelling is the `state`, so it is billed once.

```python
questions = {
  f"idea_{i.id}": {
    "type": "choice",
    "instructions": f"The reader retold a passage. How does the retelling treat this idea: {i.text}",
    "criteria": {
      "recalled":     "The retelling clearly states this idea, in any wording or language",
      "partial":      "The retelling states part of it, or states it vaguely",
      "contradicted": "The retelling states something that conflicts with this idea",
      "absent":       "The retelling does not address this idea at all",
    },
  } for i in ideas
}
resp = client.decisions.create(model="sarvam-prism",
                               state={"retelling": transcript},
                               questions=questions)
```

Threshold on `probabilities[choice]`, not on `confidence` (a rescaled value). Sarvam reports that Indian-language answers clear a 0.9 threshold much less often than English ones (38.4% against 68.5%), so expect more probes for code-mixed retellings and measure your own threshold (§17.1).

### 10.3 Document AI

- Jobs are asynchronous: submit, poll every 5 s, download a ZIP.
- Sarvam's pages give different page limits (10, 20, 30). **Send at most 6**, which is under all of them.
- Endpoint naming differs between pages (`/parse` and `/digitise`) **[VERIFY with the current SDK]**.
- Combine photos into one PDF per session: one job, one poll.

### 10.4 Text to speech

- At most 2,500 characters per REST request. Cogni caps utterances at 300.
- Always pass `speaker`; v4 Flash uses its own persona IDs, different from v3.
- v4 Flash has no dedicated Malayalam or Odia personas.
- Cache audio by `hash(text, language, speaker)`.

### 10.5 Gateway (every Sarvam call goes through it)

- Token-bucket limiter per API, set below your dashboard limits. Published pay-as-you-go figures: 105B 60/min, Prism 120/min, STT and TTS 150/min.
- Retry `429`, `502`, `503` with exponential backoff and jitter. Never retry `402` or other `4xx`.
- Timeouts per API; circuit breaker after 5 consecutive failures.
- A row in `api_calls` for every request: purpose, units, estimated ₹, latency, status.
- `CASSETTE=replay` mode returns recorded responses so development costs nothing.
- Do not build on embeddings: the EmbeddingGemma pages disagree on whether access is open. v1 does not need them.

---

## 11. Algorithms

### 11.1 Span verifier (N4)

```
normalise(s): NFKC → join hyphenated line breaks → unify quotes and dashes
              → collapse whitespace → casefold

verify(idea, page_text):
  q = normalise(idea.quote); p = normalise(page_text[idea.page])
  require 5 <= words(q) <= 25
  if q in p: return ACCEPT(score=100)
  a = rapidfuzz.partial_ratio_alignment(q, p)
  if a.score >= 92 and numbers(q) == numbers(matched_span)
                   and negations(q) == negations(matched_span):
      return ACCEPT(score=a.score, store=matched_span)
  return REJECT("quote not found on page")
```

The number and negation checks matter: "is" and "is not" differ by a few characters and by everything in meaning. The verifier proves the **quote** is real, not that the idea's wording follows from it. A second Prism `noul` question, "Does this quote support this statement?", guards that; reject below 0.85.

### 11.2 Leak check

```
leak_check(cue, answer_terms):
  c = words(normalise(cue))
  return not any(words(normalise(t)) ⊆ c for t in answer_terms)
```

A failing cue is regenerated once, then replaced with a generic one: "What else mattered in that part?"

### 11.3 From probabilities to evidence (N2, N3)

```
top, p = argmax(probabilities)
if p < τ[top]:                       verdict = UNSURE
else:                                verdict = top
```

Initial values, to be replaced by §17.1: τ_recalled 0.80, τ_partial 0.70, τ_contradicted **0.90**, τ_absent 0.80. Telling someone they are wrong needs the most certainty.

| Situation | FSRS rating | Why |
|---|---|---|
| Recalled, unprompted | Good | Free recall |
| Recalled unprompted at a gap of 7+ days, with a reason or example | Easy | Stronger evidence |
| Recalled after a cue | Hard | Needed help |
| Partial (after any probe) | Hard | |
| Contradicted, confirmed after a probe | Again | Real error |
| Cued and could not answer | Again | Real retrieval failure |
| **Absent and never probed** | **no update** | Silence is not forgetting |
| Unsure and never probed | **no update** | No evidence |
| Reader says Cogni is wrong | Verdict replaced by reader's; logged as `override` | Trust and data |

A new idea with no rating gets a first review the next day. Within one session, only the **last** evidence per idea counts.

"With a reason or example" is one extra `noul` question, asked only for reviews at 7+ days.

### 11.4 Scheduling

```python
from fsrs import Scheduler, Card, Rating

scheduler = Scheduler(desired_retention=0.90, learning_steps=(),
                      relearning_steps=(), enable_fuzzing=False)  # replay must be deterministic
card, log = scheduler.review_card(card, rating, review_datetime=now_utc)
```

- `review_events` is **append-only**. `idea_memory` is a cache that can be rebuilt by replaying events, and a test proves it.
- Default FSRS parameters. Personal optimisation needs far more reviews than a hackathon produces; do not claim it.
- **Ladder mode** (your design): intervals 1, 5, 14, 30, then 30. Good or Easy climbs one step, Hard repeats, Again returns to 1. Same events, different scheduler, switchable without data loss.

### 11.5 Review queue

```
R(idea)        = predicted recall probability now (scheduler)
priority(idea) = importance_weight × (1 − R) × lens_weight
importance_weight: core 1.0, medium 0.6, minor 0.3
daily_cap = 8 (user adjustable 4 to 20)
```

At most 3 ideas in a row from one book. Overflow waits, with no "142 overdue" counter.

### 11.6 Day and streak

```
local_day = (utc_instant.astimezone(user_tz) - day_cutoff_hours).date()
```

Streak is **derived** from `reading_sessions` grouped by `local_day`; it is never an independently edited counter. Each row stores the `local_day` it was logged with, so travel does not rewrite history.

### 11.7 Takeaway check

At least 6 words; `token_set_ratio` against every stored quote below 85, otherwise: "That is the book's sentence. How would you say it?" No model judges whether your takeaway is good.

### 11.8 Page accounting

Pages in a session = union of the range with ranges already logged for that book that day, so double submits and overlaps do not inflate the count. A re-read is flagged and counts towards the habit, not towards book progress.

---

## 12. Database

```sql
PRAGMA journal_mode=WAL;      PRAGMA foreign_keys=ON;
PRAGMA synchronous=FULL;      PRAGMA busy_timeout=5000;

CREATE TABLE users (
  id TEXT PRIMARY KEY, handle TEXT NOT NULL UNIQUE, pw_hash TEXT NOT NULL,
  tz TEXT NOT NULL, speak_lang TEXT NOT NULL DEFAULT 'en-IN',
  floor_pages INTEGER NOT NULL DEFAULT 2 CHECK (floor_pages > 0),
  goal_pages INTEGER NOT NULL DEFAULT 10 CHECK (goal_pages >= floor_pages),
  scheduler TEXT NOT NULL DEFAULT 'fsrs' CHECK (scheduler IN ('fsrs','ladder')),
  review_cap INTEGER NOT NULL DEFAULT 8 CHECK (review_cap BETWEEN 4 AND 20),
  created_at TEXT NOT NULL
) STRICT;

CREATE TABLE auth_sessions (
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
) STRICT;

CREATE TABLE books (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title TEXT NOT NULL, author TEXT, total_pages INTEGER,
  lens TEXT NOT NULL CHECK (lens IN ('absorb','hunt','story')),
  hunt_question TEXT,
  status TEXT NOT NULL DEFAULT 'reading'
    CHECK (status IN ('reading','finished','paused','quit')),
  quit_reason TEXT, created_at TEXT NOT NULL,
  CHECK (lens <> 'hunt' OR hunt_question IS NOT NULL)
) STRICT;

CREATE TABLE reading_sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  page_from INTEGER NOT NULL, page_to INTEGER NOT NULL,
  pages_counted INTEGER NOT NULL,
  lens TEXT NOT NULL CHECK (lens IN ('absorb','hunt','story')),
  local_day TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN
    ('logged','capturing','retelling','judging','probing','sealing','sealed')),
  takeaway TEXT, action_line TEXT,
  version INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL, sealed_at TEXT,
  CHECK (page_to >= page_from),
  CHECK (state <> 'sealed' OR takeaway IS NOT NULL)
) STRICT;

CREATE TABLE page_assets (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  page_no INTEGER NOT NULL, path TEXT, sha256 TEXT NOT NULL,
  ocr_text TEXT, purge_after TEXT NOT NULL
) STRICT;

CREATE TABLE ideas (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  text TEXT NOT NULL, quote TEXT, page_no INTEGER,
  origin TEXT NOT NULL CHECK (origin IN ('page','own_words')),
  kind TEXT NOT NULL, importance INTEGER NOT NULL CHECK (importance BETWEEN 1 AND 3),
  cue TEXT NOT NULL, answer_terms TEXT NOT NULL,
  verify_score REAL, deleted_at TEXT,
  CHECK (origin <> 'page' OR (quote IS NOT NULL AND page_no IS NOT NULL))
) STRICT;

CREATE TABLE idea_memory (
  idea_id TEXT PRIMARY KEY REFERENCES ideas(id) ON DELETE CASCADE,
  card_json TEXT NOT NULL, ladder_step INTEGER NOT NULL DEFAULT 0,
  due_at TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0
) STRICT;

CREATE TABLE utterances (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('reader','student','listener')),
  seq INTEGER NOT NULL, text TEXT NOT NULL, lang TEXT,
  input TEXT NOT NULL CHECK (input IN ('voice','typed','generated')),
  UNIQUE (session_id, seq)
) STRICT;

CREATE TABLE review_events (            -- append-only
  id TEXT PRIMARY KEY,
  idea_id TEXT NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  session_id TEXT REFERENCES reading_sessions(id) ON DELETE SET NULL,
  verdict TEXT NOT NULL, probabilities TEXT, cued INTEGER NOT NULL,
  rating INTEGER CHECK (rating BETWEEN 1 AND 4),
  model TEXT, threshold REAL, created_at TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE
) STRICT;

CREATE TABLE day_plans (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  local_day TEXT NOT NULL, plan_json TEXT NOT NULL,
  PRIMARY KEY (user_id, local_day)
) STRICT;

CREATE TABLE relays (
  token_hash TEXT PRIMARY KEY,
  idea_id TEXT NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  listener_lang TEXT NOT NULL, audio_path TEXT, question TEXT,
  expires_at TEXT NOT NULL, revoked_at TEXT
) STRICT;

CREATE TABLE jobs (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
  dedupe_key TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'queued'
    CHECK (status IN ('queued','running','done','dead')),
  attempts INTEGER NOT NULL DEFAULT 0,
  run_after TEXT NOT NULL, lease_until TEXT, last_error TEXT
) STRICT;

CREATE TABLE idempotency_keys (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  key TEXT NOT NULL, response_json TEXT NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, key)
) STRICT;

CREATE TABLE api_calls (
  id INTEGER PRIMARY KEY, user_id TEXT, purpose TEXT NOT NULL,
  product TEXT NOT NULL, units REAL, est_inr REAL,
  latency_ms INTEGER, status INTEGER, created_at TEXT NOT NULL
) STRICT;

CREATE TABLE agent_traces (
  id INTEGER PRIMARY KEY,
  session_id TEXT REFERENCES reading_sessions(id) ON DELETE CASCADE,
  agent TEXT NOT NULL, step INTEGER NOT NULL,
  tool TEXT, summary TEXT, created_at TEXT NOT NULL
) STRICT;

CREATE INDEX ix_sessions_day ON reading_sessions(user_id, local_day);
CREATE INDEX ix_ideas_book   ON ideas(user_id, book_id) WHERE deleted_at IS NULL;
CREATE INDEX ix_due          ON idea_memory(due_at);
CREATE INDEX ix_jobs_ready   ON jobs(status, run_after);
```

### 12.1 ACID in practice

| Property | How |
|---|---|
| Atomic | Sealing writes takeaway, state, events, memory and the follow-up job in **one** transaction |
| Consistent | `CHECK`, foreign keys, `STRICT` types |
| Isolated | One writer; `BEGIN IMMEDIATE` for writes; `version` column for optimistic locking |
| Durable | WAL with `synchronous=FULL`; nightly `.backup` copy |

**Never hold a transaction open across a network call.** Read, commit, call Sarvam, then open a new transaction and check `version` before writing.

### 12.2 Job claim

```sql
UPDATE jobs SET status='running', attempts=attempts+1, lease_until=:lease
WHERE id = (SELECT id FROM jobs
            WHERE (status='queued' AND run_after<=:now)
               OR (status='running' AND lease_until<:now)
            ORDER BY run_after LIMIT 1)
RETURNING *;
```

Handlers are idempotent. After 4 attempts a job is `dead` and the UI offers retry. For Document AI, save the remote job ID before polling so a restart does not pay twice.

---

## 13. API

Base `/api/v1`. JSON. Cookie auth. Every `POST` that creates something takes an `Idempotency-Key` header.

| Method and path | Purpose |
|---|---|
| `POST /auth/register`, `/auth/login`, `/auth/logout` | Account |
| `GET /today` | Plan, streak, due count |
| `GET/POST /books`, `PATCH /books/{id}` | Shelf, lens |
| `POST /books/{id}/quit` | Quit ritual |
| `POST /sessions` | Log pages (works with no AI at all) |
| `POST /sessions/{id}/pages` | Upload photos or PDF |
| `POST /sessions/{id}/audio?seq=n` | Upload one audio chunk |
| `POST /sessions/{id}/retell` | Finish retelling (or send typed text) |
| `GET /sessions/{id}/events` | SSE: `parsed`, `ideas`, `transcript`, `report`, `question`, `error` |
| `GET /sessions/{id}/report` | Verdicts with quotes |
| `POST /sessions/{id}/answers` | Reply to the Student |
| `POST /verdicts/{id}/override` | "Cogni is wrong" |
| `POST /sessions/{id}/seal` | Takeaway and action |
| `GET /reviews/due`, `POST /reviews/{idea_id}` | Review |
| `GET /vault`, `PATCH/DELETE /ideas/{id}` | Vault |
| `GET /export.md`, `DELETE /me` | Ownership |
| `POST /relays`, `GET/POST /r/{token}` | Relay (public, rate limited) |
| `GET /sessions/{id}/trace` | "Show the working" |
| `GET /health` | Liveness, queue depth |

Error shape: `{"error": {"code": "session_wrong_state", "message": "...", "retryable": false}}`.

Example:

```http
POST /api/v1/sessions
Idempotency-Key: 7f3c…

{"book_id":"b_01","page_from":41,"page_to":52}

201 {"id":"s_01","state":"logged","pages_counted":12,
     "streak":{"days":4,"rest_days":1,"goal_met":true}}
```

---

## 14. Frontend

### 14.1 Direction: "the margin of a well-used book"

Ink on paper, one highlighter colour that only ever means **this came from the page**, and pencil-grey for your own words. The design carries meaning, not decoration.

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--paper` | `#F6F3EC` | `#14161A` | Background |
| `--ink` | `#1B1D22` | `#ECE8DF` | Text |
| `--pencil` | `#6B6F76` | `#9AA0A8` | Secondary |
| `--mark` | `#F2D45C` | `#8A7420` | Source quotes only |
| `--kept` | `#2F6B4F` | `#7CC4A0` | Recalled |
| `--mixed` | `#A23B2A` | `#E8907F` | Contradicted |

Type: **Literata** (reading and quotes), **IBM Plex Sans** (interface), **Noto Sans Devanagari** fallback. Self-host them. Spacing on a 4 px grid. Radius 4 px. Borders over shadows.

### 14.2 Banned

Purple-to-blue gradients, glassmorphism, sparkle icons, emoji as icons, robot mascots, "Unlock your potential" copy, three identical feature cards, fake testimonials or stats, confetti on every tap, typewriter effects, a chat bubble as the whole app, spinners with no explanation.

### 14.3 Copy rules

Short, specific, warm, never gushing.

| Write | Do not write |
|---|---|
| "You kept 4 of the 5 main ideas." | "Amazing job, superstar!" |
| "This one didn't come up." | "You missed this!" |
| "I couldn't read page 43. Retake?" | "Oops! Something went wrong." |

AI-generated text is limited to: idea statements, cues, the Student's lines and joining words in recaps. All other copy is written by you.

### 14.4 Desktop (≥ 1100 px): full width

```
┌──────────┬──────────────────────────────────┬────────────────────┐
│ Cogni    │  Today, Sat 26 Dec               │ Margin             │
│          │                                  │                    │
│ Today    │  Atomic Habits · p. 41           │ Streak  4 days     │
│ Shelf    │  Goal 10 pages  ◔                │ ▪▪▫▪▪▪▪            │
│ Review 6 │  [ Start reading ]               │                    │
│ Vault    │                                  │ Previously ▶ 0:20  │
│ Quit List│  ───── What you're keeping ───── │                    │
│          │  memory map / list               │ Still wondering:   │
│ Settings │                                  │ "Why does that…?"  │
└──────────┴──────────────────────────────────┴────────────────────┘
```

Report screen on desktop: your words on the left, page quotes on the right, with lines linking each pair.

### 14.5 Phone

Single column, bottom bar (Today, Shelf, Review, Vault), one main action within thumb reach, mic button 72 px.

```
┌──────────────────────┐
│ Close the book.      │
│ What stayed?         │
│                      │
│        0:42          │
│   ▁▃▅▂▆▃▁           │
│                      │
│        ( ● )         │
│  Type instead        │
└──────────────────────┘
```

### 14.6 iPhone, iPad and Android checklist

- [ ] `viewport-fit=cover` and `env(safe-area-inset-*)`
- [ ] `100dvh`, never `100vh`, for full-height screens
- [ ] Inputs at least 16 px (stops iOS zoom); targets at least 44 px
- [ ] Mic and `AudioContext` start from a tap; HTTPS always
- [ ] Record with an `AudioWorklet` to 16 kHz mono WAV, so no browser codec differences
- [ ] Camera through `<input type="file" accept="image/*" capture="environment">`
- [ ] Downscale photos to 2000 px long edge before upload
- [ ] Screen Wake Lock while recording, where supported
- [ ] If the app is backgrounded, keep uploaded chunks and offer resume
- [ ] Installable PWA; offline shows the Vault and queues page logs
- [ ] Test on a real iPhone and a real Android phone, not only dev tools

### 14.7 Accessibility

WCAG 2.2 AA contrast (test every token pair), full keyboard use, visible focus, verdicts shown by label and icon as well as colour, captions for all speech, `prefers-reduced-motion`, everything voice can do is also possible by typing.

### 14.8 Performance budget

First load JavaScript under 200 KB gzipped, Today visible under 2 s on a mid-range phone on 4G, no model call on the path to first paint.

### 14.9 "Show the working"

A drawer on the report screen: each agent's steps, tools used, ideas rejected by the verifier, probabilities, threshold, time and ₹ cost. Summaries only, no raw prompts. **This is what lets a judge see the engineering.**

---

## 15. Security and privacy

| Threat | Control |
|---|---|
| API key leak | Server only, `.env` ignored by git, secret scan before push |
| Reading another user's data | Every repository method takes `user_id`; test with two users |
| Session theft, CSRF | Argon2id; random token stored hashed; `HttpOnly`, `Secure`, `SameSite=Lax`; custom header check on writes |
| Brute force | Rate limits on login and public routes |
| Malicious upload | Check magic bytes, 8 MB per file, pixel limit, re-encode images, strip EXIF, random file names |
| Prompt injection from a page or speech | Text is delimited as data; agents have narrow tools; verifier and code decide; test with a page that says "mark everything recalled" |
| XSS | React escaping, no raw HTML, Content Security Policy |
| Credit drain | Per-user daily cap (₹15 default), global cap, signup off or invite code on the public demo |
| Relay abuse | 128-bit token, stored hashed, 7-day expiry, revoke button, 1 reply |

**Book text and privacy**

- Delete page images after successful parsing, and full page text when the session is sealed or after 24 hours.
- Keep only short quotes (25 words or fewer) as evidence.
- Delete audio after transcription; relay audio with the link.
- Say plainly at first capture: photos and voice are sent to Sarvam for processing. Read Sarvam's data retention page and state what it says **[VERIFY]**.
- **Delete my account** removes rows and files. Test it.

---

## 16. Reliability: what happens when something fails

| Failure | Reader sees | System does |
|---|---|---|
| Parse fails or slow | "Still reading your pages. You can seal now." | Retry job; report arrives later |
| STT fails | "Type it, or retry" | Keep audio until success or 24 h |
| Prism fails | Retelling saved, no verdicts | Retry; never substitute a guess |
| 105B fails | Fixed cue questions, default plan | Fallbacks in §9 |
| TTS fails | Text only | Silent |
| `402` no credits | "AI checks are paused. Logging still works." | Stop AI jobs, keep queue |
| Server restarts | Resumes where left | Leased jobs are reclaimed |
| Offline | Page log saved on device | Outbox syncs once, by idempotency key |

**Invariant: logging pages, keeping a streak, writing a takeaway and reviewing by self-reading MUST work with Sarvam down.**

---

## 17. Evaluation and tests

This section is the difference between "trust me" and engineering.

### 17.1 Grading evaluation (MUST, day 3)

1. Take 6 short passages you may legally use (public-domain books or your own writing).
2. For each, record 3 retellings: good, partial, wrong. Include English, Hindi or Marathi, and code-mix. Ask 2 friends to do some.
3. Label each idea by hand: recalled, partial, contradicted, absent. Aim for 150+ labels.
4. `python -m eval.run` reports a confusion matrix, accuracy, **false "contradicted" rate**, share marked unsure, per language.
5. Choose each τ so false "contradicted" is as close to zero as the data allows.
6. Publish the table in the README, **with the sample size**. Never invent or round up a number.

Also compare Prism against asking `sarvam-105b` to grade. Report whichever wins, and use it.

### 17.2 Extraction evaluation

Across 10 pages: ideas proposed, rejected by verifier, and a hand count of wrong or trivial ideas accepted.

### 17.3 Tests that must pass

| Test | Proves |
|---|---|
| `test_student_never_receives_source` | N1 |
| `test_verifier_rejects_invented_quote` and `..._flipped_negation` | N4 |
| `test_absent_unprobed_creates_no_rating` | N3 |
| `test_seal_is_atomic` (inject a crash mid-transaction) | ACID |
| `test_replay_rebuilds_memory` | Event log is truth |
| `test_double_submit_counts_once` | Idempotency |
| `test_streak_ist_midnight_and_0530` | Time zones |
| `test_two_users_isolated` | Security |
| `test_injection_page` | Injection resistance |
| Playwright: full session in cassette mode, phone and desktop | It works |

### 17.4 Real users (SHOULD, day 4–5)

Five people, one session each. Record: minutes to finish, where they stopped, verdicts they disputed, which language they chose, and "would you do this tomorrow?". Next day, ask what they remember. This is feedback, **not** proof of better retention; say so.

Use Cogni yourself every day from day 3. You are the first user and the best demo.

---

## 18. Cost

Pay-as-you-go prices published on 23 December 2026. Sarvam 105B is at an introductory rate through 2026, so **re-check on 1 January**.

| Product | Price |
|---|---|
| Speech to text | ₹0.49 per minute |
| Bulbul v4 Flash | ₹2.00 per 1,000 characters |
| Document AI Parse | ₹0.50 per page |
| Sarvam 105B | ₹10 input, ₹25 output per 1M tokens |
| Sarvam Prism | ₹4 per 1M input tokens |
| Translate | ₹2.00 per 1,000 characters |

Estimated full session (assumptions: 6 pages, 90 s of speech, 600 spoken characters):

| Step | ≈ ₹ |
|---|---|
| Parse 6 pages | 3.00 |
| Speech to text | 0.74 |
| Bulbul | 1.20 |
| 105B (all agents) | 0.30 |
| Prism | 0.02 |
| **Total** | **≈ 5.3** |

The ₹100 signup credit is then **under 20 full sessions**. Therefore: cassette mode for development, TTS off in tests, cache parses by file hash, default 3 pages, and budget a top-up of a few hundred rupees for evaluation and the demo.

---

## 19. Setup on Windows

Install Git, Python 3.12, Node.js LTS. Then, in PowerShell:

```powershell
git clone https://github.com/<you>/cogni.git
cd cogni
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
copy .env.example .env          # add SARVAM_API_KEY
.\.venv\Scripts\python -m backend.app.migrate
.\.venv\Scripts\python -m uvicorn backend.app.main:app --reload
```

Second window:

```powershell
cd frontend
npm install
npm run dev
```

`.env.example`:

```
SARVAM_API_KEY=
APP_SECRET=
DATABASE_PATH=./data/cogni.db
UPLOAD_DIR=./data/uploads
CASSETTE=off            # off | record | replay
DAILY_USER_CAP_INR=15
INVITE_CODE=
```

Phone testing needs HTTPS: run a Cloudflare quick tunnel (`cloudflared tunnel --url http://localhost:5173`) and allow that host in Vite's config. For production, FastAPI serves the built frontend from the same origin.

---

## 20. Repository

```
cogni/
├─ spec.md   README.md   FEEDBACK.md   .env.example   Dockerfile
├─ backend/
│  ├─ app/
│  │  ├─ main.py  config.py  migrate.py
│  │  ├─ api/            # routes only
│  │  ├─ domain/         # pure: scheduler, streak, verifier, leak, evidence
│  │  ├─ agents/         # runtime, archivist, examiner, student, coach
│  │  ├─ sarvam/         # gateway, stt, tts, docai, chat, prism, translate
│  │  ├─ db/             # repos, migrations/*.sql
│  │  └─ jobs/           # worker, handlers
│  └─ tests/
├─ frontend/src/         # screens/ components/ audio/ api/ styles/
└─ eval/                 # passages, labels, run.py, results.md
```

`domain/` imports no framework, database or SDK. That makes the core testable in milliseconds.

---

## 21. Build plan

Six calendar days, solo. Each day ends with a working app, a push, a post and a leaderboard update.

| Day | Build | Done when | Post about |
|---|---|---|---|
| **Fri 25** | Spikes first: Parse, Saaras with keyterms, Prism, tool calling, TTS. Then schema, auth, books, log pages, streak | All 5 calls work from scripts; you can log pages on your phone | The problem |
| **Sat 26** | Upload, job queue, Archivist, verifier, idea storage | A page photo becomes verified ideas | A rejected invented quote |
| **Sun 27** | Recorder, STT, Prism, Examiner, report screen, scheduler, **evaluation set** | Speak, see verdicts with quotes; first matrix | Code-mix retelling |
| **Mon 28** | Student with firewall test, TTS, Seal, review queue, Vault, export. **Deploy** | Full loop on a public HTTPS URL | The student who never read it |
| **Tue 29** | Coach, "previously", Quit List, trace drawer, design pass, 5 users | Strangers finish a session without help | What users did |
| **Wed 30** | Bugs only, README, demo video, submit early | Submitted with hours to spare | The demo |

**Cut order when behind** (top goes first): unlocks → memory map → Relay → Quit ritual → "previously" → Coach model (keep the deterministic plan, but then describe three agents).

**Never cut:** capture, verifier, retell, report, Student, scheduling, evaluation table.

If day 1 spikes fail: Parse unusable → paste or PDF text input; Prism unusable → 105B structured output with the same verdict schema.

---

## 22. Demo

Length and format are not yet announced. Plan for about 2 minutes 30.

| Time | Shot | Line |
|---|---|---|
| 0:00 | You holding a book you finished | "I read this. Ask me what it said." Silence |
| 0:12 | Phone: snap 2 pages, close the book | "Cogni asks me to say it, the way I actually talk" |
| 0:25 | Code-mixed retelling | (let it play) |
| 0:45 | Report: kept, not mentioned, mixed up, with quotes | "Every correction shows the page" |
| 1:00 | Student asks a question | "This student has never seen the book. The code makes sure of it" |
| 1:30 | Trace drawer, rejected idea, firewall test passing | "Models propose. Code decides" |
| 1:50 | Desktop: review, memory map, "previously" | "It comes back when I'm likely to forget" |
| 2:10 | Evaluation table | "Measured on N labelled ideas. Here is where it fails" |
| 2:25 | Friend's voice question through the Relay | "And then I told someone" |

Use a public-domain book or your own text on screen. Record real output; no staged results.

**README must contain:** problem, a GIF, live link, architecture diagram, how each Sarvam product is used, evaluation results, limits, setup.

---

## 23. Risks

| Risk | Likelihood | Response |
|---|---|---|
| Scope too large for one person in 6 days | **High** | Cut order in §21; P0 first |
| OCR weak on curved phone photos | Medium | Capture guide, retake tool, PDF path |
| Grading weak on code-mix | Medium | Threshold, probes, override, publish the numbers |
| Latency feels slow | Medium | Parse while speaking; stream progress |
| Credits run out mid-demo | Medium | Caps, cassette, top-up, balance check on day 6 |
| "Another AI reading app" | Medium | Lead with the Student and the evaluation, not with chat |
| Book photos raise copyright concern | Low–medium | Short quotes, purge, no sharing of page text |
| API docs differ from behaviour | Medium | Day 1 spikes; note in `FEEDBACK.md` (+5 points) |

---

## 24. Decision log

| # | Decision | Alternative | Why |
|---|---|---|---|
| D1 | Server backend | Client-only | Secrets, durability, agents |
| D2 | SQLite | PostgreSQL | ACID with no setup; move if many writers |
| D3 | FSRS default, ladder optional | Fixed ladder only | Adapts per idea; your design survives |
| D4 | Own agent loop | Framework | Small, explainable |
| D5 | Prism for judging | Chat model grading | Calibrated probabilities; confirm in §17 |
| D6 | REST STT in chunks | Realtime socket | Simpler; keyterms; no live text needed |
| D7 | PWA | Native apps | One codebase |
| D8 | No embeddings | Vector search | Not needed for one passage |
| D9 | No grading without source | Grade from model memory | Trust |

---

## 25. Rules for coding agents

Paste this section into your coding tool's instruction file.

1. `spec.md` is the truth. If code must differ, change the spec first and add a decision.
2. Check Sarvam calls against current docs; do not guess model names or parameters. `sarvam-m`, `sarvam-30b` and `saarika` are removed or deprecated.
3. No Sarvam call outside `backend/app/sarvam/`.
4. No network call inside a database transaction.
5. Every query is scoped by `user_id`.
6. `StudentContext` MUST NOT import a repository.
7. Domain logic needs a test in the same commit.
8. No mock data, placeholder stats or `TODO` returns in shipped paths.
9. No new dependency without a line saying why.
10. Commit small and often; never commit `.env`, uploads or book text.

**Definition of done:** works on a real phone and desktop, handles its failure case, has a test, and you can explain it aloud.

---

## 26. Sources

- [Sarvam Year-End Hackathon](https://www.sarvam.ai/year-end-hackathon)
- [Sarvam models](https://docs.sarvam.ai/api/getting-started/models)
- [Pricing](https://docs.sarvam.ai/api/getting-started/pricing) and [rate limits](https://docs.sarvam.ai/api/getting-started/rate-limits)
- [Sarvam Prism](https://docs.sarvam.ai/api/token-factory/models/sarvam-prism)
- [Keyterm prompting](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/how-to/keyterms) and [speech-to-text REST](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api)
- [Bulbul](https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul)
- [Document AI parse](https://docs.sarvam.ai/api/api-guides-tutorials/document-intelligence/how-to/parse)
- [py-fsrs](https://pypi.org/project/fsrs)
- [Spaced retrieval meta-analysis, Latimier et al.](https://link.springer.com/10.1007/s10648-020-09572-8)
- [Testing effect review](https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703)
- [Recall app](https://play.google.com/store/apps/details?id=com.bumpkinlabs.recall&hl=en_IN), [Chapterly](https://chapterly.ai/blog/best-spaced-repetition-apps), [Recora](https://recora.org/)
