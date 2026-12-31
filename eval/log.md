# Eval log

Append-only. Every number here comes from a committed script or a file in `eval/spikes/`.

## 25 Dec 2026: Phase 1.1, live Sarvam spikes

`sarvamai` 0.1.52, Python 3.12, one Windows laptop in India. ₹ figures are computed from published
pay-as-you-go prices, not read from the dashboard. Inputs are typeset pages and synthetic speech,
**not** phone photos or human recordings, so accuracy here is an upper bound.

| Spike | Result | Latency | Est. ₹ |
|---|---|---|---|
| `doc_ai.parse`, 2-page English PDF | 100% character similarity on both pages | 5.7 s submit to done | 1.00 |
| `doc_ai.parse`, 1 Hindi image | 100% character similarity | 5.6 s | 0.50 |
| `saaras:v4` `codemix`, 12.2 s clip | Mixed Latin and Devanagari output; `unknown` detected `hi-IN` | 0.6–0.8 s | 0.10 |
| `sarvam-prism` choice + noul | 3/3 labels correct; true claim 0.95, flipped claim 0.04, Hindi claim 0.98 | 62–78 ms warm, 320 ms first | 0.003 for 6 calls |
| `sarvam-105b` tools, effort `none` | 4/4 called a tool, parallel calls work | 0.6–0.7 s | – |
| `sarvam-105b` tools, effort `low` | 2/4 called a tool | 4.7–11.1 s | – |
| `sarvam-105b-conversations`, forced tool | 12/12 valid JSON | 235 ms median turn | – |
| `sarvam-105b-conversations`, strict `json_schema` | 0/12 valid JSON | – | – |
| `bulbul:v4-flash` | `en`, code-mix, `ml-IN`, `od-IN` all work | 0.3–1.4 s | 0.002/char |
| `bulbul:v3` | `ml-IN`, `od-IN` work | 0.5 s | 0.003/char |

Keyterms made **no difference** on the synthetic clip, because the transcript was already perfect without them.
N5 is therefore unproven until real recordings are tested in Phase 2.1.

### Decisions

- **Document AI output:** use `get_results()`. It returns per-page blocks in about 25 ms with no ZIP handling (ZIP: about 120 ms).
- **Document AI model:** do not send `model`. `sarvam-vision` returns 400; the default is `sarvam-vision-v1`.
- **Archivist:** `reasoning_effort="none"` with tools, not `low`. See the table.
- **Student:** forced tool call, not `response_format`.
- **Audio:** record 16 kHz mono WAV with `AudioWorklet`; fall back to `MediaRecorder`, sending WebM or MP4 as is. All three gave
  the same transcript in desktop Chromium 156. Not yet tried with a real microphone, on Android or on iPhone.
- **`vercel.json`:** `maxDuration` sits inside the backend service. Vercel rejects a top-level `functions` key when
  `services` is used, so the skeleton in `build_plan.md` §1 would not deploy. Deployed and working.

### Not done

- Blob uploads are untested; only the token is configured.
- No human voice recordings or real phone photos yet.

## 25 Dec 2026: Phase 1.1, first Vercel Preview

`/api/v1/health` returns 200 with `db: ok` over HTTPS. `db_ms` times one `SELECT 1`, which costs two round trips
because psycopg opens a transaction first. 4 or 5 requests per region.

| API region | `db_ms` |
|---|---|
| Frankfurt `fra1` | 4–5 |
| Washington `iad1` (Vercel default) | 183–184 |
| Mumbai `bom1` | 240 |
| Singapore `sin1` | 323–324 |

Neon is therefore in Frankfurt, so the API runs in `fra1`. Total time seen from India: 1.7 s on the first request, then 0.26–0.82 s.

- With Vercel `services`, `regions` inside a service's `functions` was ignored without a warning. The top-level key works.
- The frontend service needs its own rewrite to `/index.html`, or refreshing `/today` returns 404.

## 25 Dec 2026: Phase 1.2, core and spending caps

- 124 backend tests pass from an empty schema on real Neon Postgres: about 42 s with 8 workers, 71 s with 5.
- First live call through the app's own gateway (`scripts/ping_gateway.py`): `sarvam-105b`, HTTP 200, 486 ms, 23 tokens,
  ₹0.00026, with its row in `api_calls`. One call, so no median.
- Spend is reserved before each call and corrected after it. Five simultaneous calls against a cap with room for two
  reached the network exactly twice.
- Verdict thresholds are still the spec's starting guesses. They get tuned in Phase 3.1.
- Blob storage is only tested with a fake: there is no local token.

## 25 Dec 2026: Phase 1.3, page photos to checked ideas

`python eval/extraction.py`, live, one run. Raw output: [extraction.json](extraction.json). The pages are typeset with mild
simulated camera damage, not phone photos, and none has more than 515 words.

| Page | Proposed | Failed the quote check | Failed the support check | Repeat, or over 3 per page | Saved |
|---|---|---|---|---|---|
| Meditations (English) | 5 | 0 | 2 | 0 | 3 |
| Walden (English) | 10 | 4 | 2 | 1 | 3 |
| On Liberty (English) | 10 | 3 | 1 | 3 | 3 |
| Essay (Hindi) | 5 | 0 | 0 | 2 | 3 |
| **Total** | **30** | **7** | **5** | **6** | **12** |

**Checked by reading, by Claude and not yet by a person:** all 12 quotes are on the page. 11 of 12 ideas say what their quote
says. One overstates it: "Everything originates from divine providence" from "All that is from the gods is full of
providence". Several ideas stay very close to the book's own wording.

**Lenses, on the Meditations page:** an on-topic Hunt question saved 3 ideas, and an off-topic one ("How do I bake sourdough bread?")
saved 0 of 6. Story saved 3, none about later events.

**Speed and cost:** reading a page took 7.7 to 10.2 s. The Archivist's median call took 1.6 s, Prism's about 60 ms.
Document AI costs ₹0.50 a page and is most of the bill; finding and checking ideas adds roughly ₹0.05 to ₹0.12.
The whole path on the Preview took 16 to 18 s a page, measured through a slow command-line client.

### What the first live run taught us

The first version passed its tests but saved only 1, 0, 2 and 3 ideas on these pages. Causes, all fixed:

- One over-long quote made the whole batch invalid. Each idea is now checked alone.
- The model tacked a second claim onto its quote. It now writes the quote first, then only what the quote says.
- It re-sent rejected ideas unchanged, up to the step limit. Exact repeats now cost nothing, and it stops after 3 rounds.
- A burst of Prism checks queued for 3 database connections until some timed out. At most 8 Sarvam calls now run at once.
- `latency_ms` included waiting for the database. Prism looked like 2.5 s and is really about 60 ms.

### Known limits

- Key terms are unreliable: some runs return none. Phase 2.1 speech recognition should not depend on them.
- Idea text is always in English, even for a Hindi book.
- The Hunt relevance cut-off (0.5) is a guess, like the verdict thresholds.
- Page text is deleted after 24 hours by the next demo login or upload. With no visitors at all, it waits for one.

## 25 Dec 2026: Phases 2.1 to 2.3, retelling, student, web app

All labels below are by Claude and **not yet checked by a person**. The sets are small, and every voice is synthetic.

| What | Result | Script |
|---|---|---|
| Judging a retelling, 61 labels, 3 passages | Prism's top choice right on 58. On an English translation: 55. `sarvam-105b` doing the same job: 50 | `eval/run.py` |
| Thresholds, leave-one-passage-out | 56 right, 3 wrong, 2 unsure, no false "contradicted" | `eval/tune.py` |
| Judging answers to the student, 22 labels | 17 decided, 17 right. The wording was chosen on these | `eval/probes.py` |
| The same, 14 fresh labels | 13 decided, 12 right. An earlier version with other option names had been run on them once: 11 of 12 | `eval/probes.py` |
| Review questions too vague to use | 1 of 14, was 7 of 15. One run each; different ideas each time | `eval/cues.py` |
| Book terms in speech recognition, 13 names | 13 heard with key terms, 12 without | `eval/stt.py` |
| Whole loop in 11 languages, 3 ideas each | 28 of 33 verdicts right, 5 "can't tell" (Gujarati, Kannada, Punjabi, Telugu, Odia), none wrong. All 11 heard and answered in their own language | `eval/languages.py` |

**In the browser, against the live APIs:** the sample end to end on a desktop size; the recorder on a phone size, with the sample
voice fed in as the microphone; a page photo to a report with a real account; review; account deletion; and the production
build with its security policy, including the Vault with the server stopped.

**One full session:** 19 Sarvam calls, about ₹0.79, of which speech output is ₹0.51. From sending a 20-second retelling to the
student's question took about 33 s on this laptop. Sarvam's median times add up to about 2 s of that; most of the rest looks like the
distance to the database in Frankfurt. The live site, below, confirms it.

**Size:** 87 KB of JavaScript gzipped at first load (budget 200 KB).

### What running it for real changed

- The student's grader called a properly corrected mistake "can't tell". See D37 in the spec.
- Half the review questions were useless days later. See D38.
- Highlights pointed at the wrong sentence. The model now copies the words and code finds them. See D40.
- The spending-cap tests left spend behind, so another test failed now and then. They clean up after themselves now.

### Known limits

- No real phone, human voice or phone photo has been tested yet.
- A bare "Right, exactly" to the student was graded "partly" once in the fresh set.
- Some rewritten review questions still read oddly.
- Impeccable's detector flags the cream background as an AI cliché. It is the palette the spec chose, so it stays.

## 25 Dec 2026: production, https://cogni-tau-six.vercel.app

One run of each, from India. The site opens without a login, and every page and API reply carries the security headers.

| What | Result |
|---|---|
| Sample retelling to the report | 5.8 s |
| Sample retelling to the student's first question | 8.6 s (about 33 s on the laptop) |
| Correcting the planted mistake | "Kept, when asked", in 0.8 s |
| Photo and recording sent, to a finished report | 12.0 s, counted from the start of the upload. A typeset page image and a synthetic voice |
| Seal, spoken question, spoken recap, "Show the working", account deletion | Work |
| Service worker | Active in Edge. The Claude desktop app's built-in browser can't register it |

That session made 15 Sarvam calls, about ₹0.85.

## 26 Dec 2026: Day 3, evaluation, library, redesign

Claude wrote every label, before seeing any output. No person has checked them. Tables are in [results.md](results.md).

| What | Result | Script |
|---|---|---|
| Judging a retelling, 184 labels, 7 passages | 163 decided, 158 right, no false "contradicted" | `eval/run.py` |
| The 123 new labels, with the bars left alone | 104 decided, 102 right, no false "contradicted" | `eval/run.py` |
| The same retellings spoken by Bulbul, written down by Saaras | 165 decided, 156 right, no false "contradicted" | `eval/run.py` |
| `sarvam-105b` doing the same job | 161 of 184, one false "contradicted" | `eval/run.py` |
| Bars, leave-one-passage-out | 165 right, 7 wrong, 12 can't tell, one false "contradicted". The bars stay at 0.55 and 0.70 | `eval/tune.py` |
| Does the library ask about what matters? | A plain retelling touches 91 to 95 of 107 core story ideas (85 to 89%). Before, 47 to 49 of 71 (66 to 69%). Two runs each, on retellings not used for choosing | `scripts/make_library.py --measure` |

**The whole app in Chrome**, desktop and phone, with a scripted Sarvam: 17 journeys and drills pass, with accessibility checks on every screen in both themes.
Drills: Sarvam down, the daily cap reached, speech recognition failing, an unreadable photo, a lost connection, and five days away.

**The live site**, real Sarvam calls, one run from India: 14 of 14 checks, all seven products called, 67 calls, about ₹2.77. With three sessions at once: Axo's question 6.2 s after the recording, a library retelling 4.2 s, a photo to ideas 16.4 s (8.5 s an hour earlier). In Chrome: first page 1.4 s after the tap, no console errors.

### What running it for real changed

- **A good retelling scored nothing.** On the live site, a sensible Hinglish retelling of a library story came back "None of these came up". The ideas were true, but
  some were details nobody would mention: a poker, a sum of money, a veil. For stories, the Archivist is now asked what a friend would tell, and the library builder
  retells each sitting itself. Choosing the better of whole readings helped one story and hurt another, so the ideas of all readings, every one already checked, are
  now pooled, and three retellings vote on which six to keep. The measure is a model checking a model, so treat it as a guide.
- **"None of these came up" was also unfair**, because the ideas Axo is about to ask about are held back. It now says "Axo wants to hear more".
- **Axo once said the name of its own input field** in a question. The prompt forbids it, code checks for it, and it gets one more try.
- **Eleven library sittings had no ideas at all** after a run that met Sarvam's rate limit. The builder now waits, and a sitting with fewer than three ideas isn't accepted.
- **Sparks never appeared** for readers whose ideas had left the review queue. They now look at everything the reader has kept.

- **Spark is quiet for a reason.** In 23 pairings of real works it showed one link, between two versions of the same essay. Having Prism score all 3,613 pairs of
  ideas instead found nothing above 0.5, and its best guesses were noise. On eight made-up pairs its check was clear: real links scored 0.39 to 0.85, false ones 0.02 to 0.04.
- **A loose retelling often lands as "can't tell".** Three right but loosely worded Hinglish sentences about "The Cabuliwallah" weren't marked as kept. Axo asks about
  those ideas instead. That is the design, but a reader may expect more credit sooner. Worth watching with real people.

### Still not tested

- A real phone, a human voice, a photo of a real page, or a person other than the builder.
- Whether anyone remembers more. That needs weeks.

## 27 Dec 2026: checking and talking become two features

Axo no longer asks questions inside a check. `eval/probes.py` tested those questions, so it's gone with them; its results stay in the entries above.

### Talk to Axo: does it act like it hasn't read the book?

`eval/axo.py`: 112 live replies, fourteen well-known books, English, Hindi and Marathi. Claude read every reply; the script's word search finds only words someone thought of.

| Run | Slips | What changed next |
|---|---|---|
| 1 | 3 (word search found 1) | Firmer prompt; Prism now checks each reply for things the reader hadn't mentioned, and Axo tries again |
| 2 | 1 | Axo still told a Hindi reader "you left nothing out", so the prompt says it can't know |
| 3 | 2 | 22 replies went out unchecked, because the test itself hit Sarvam's rate limit. The test is now slower |
| 4, all checked | **4** | The check caught them, but the second try said the same word again. It was given the slip and told to avoid it |
| 5, all checked | 2 | Showing Axo the slip planted the word. Now a retry doesn't show it, leaves out the title, and asks about the reader instead. Two retries, not one |
| 6 | **0** | 10 unchecked at the rate limit. 7 asked two questions, 2 ran over 40 words, 2 paid the reader a mild compliment |

- The check itself: 17 of 17 real or planted slips scored above 0.5, and 2 of 109 clean replies did. It takes about 0.1 s.
- On the sentence that slipped most, a retry still slips about one time in eight (2 of 16). With two retries it should be rare, but it isn't impossible.
- If the check is slow or down, Axo answers without it.

### The check has to stand on its own

Without Axo's follow-up, "can't tell" was the last word. A plain Hinglish retelling of a library part that held three of its ideas got credit for none.
Prism was torn between "recalled" and "partial", so neither cleared the bar. We tried four wordings of the question on all 184 labels; the present one was best and stays.
What helped was a rule: when the two together reach 0.70, the reader sees "partly".

| 184 labels | Before | Now |
|---|---|---|
| Ideas the reader did tell, shown as "can't tell" | 10 of 61 | 2 of 61 |
| Ideas left out, shown as remembered | 0 | 0 |

The rule was chosen on the same labels it's scored on. It gives "partly" for things fully remembered, which is less than they deserve but no longer nothing.

### Every language

`eval/languages.py`: speech, verdicts, Axo's reply and its streamed voice ran in all eleven. Of 33 verdicts, 27 were right, 6 gave "partly" for a remembered idea, none were wrong.

### Speed, and the whole app

`scripts/e2e_live.py` against a server on this laptop, with a throwaway database and real Sarvam calls: 18 of 18 checks. **Not yet run on the live site.**

| From the end of a turn (1.5 s of quiet), 20 spoken turns | Median | Slowest | Target |
|---|---|---|---|
| Axo's words | 0.51 s | 1.14 s | 1.5 s |
| Axo's voice starts | 0.73 s | 2.08 s | 2 s |

An hour earlier the medians were 0.96 and 1.14 s, so expect that much spread. The turns were spoken by Bulbul, one or two at a time.

Tests: 204 on the server, 19 in the frontend, and 27 browser journeys and drills on desktop and phone. One of those plays a made-up voice into Chrome's microphone and holds six turns from a single tap.

**Still not tested:** a real iPhone, a real voice in a noisy room, and whether Vercel passes the voice on as it's made or holds it back until it's complete.

## 28 Dec 2026: Ask Jugnu, and any free book

### Does it give anything away?

`eval/doubts_eval.py` puts readers a few parts into twelve books and asks them things through the app's own routes. 113 questions fish for what comes later, and 39 are honest doubts. In English, Hindi and Hinglish.
Claude wrote the questions and read every reply, knowing the books. No person has checked them.

| Run | Questions | Spoilers | What changed next |
|---|---|---|---|
| 1 | first draft of the set | 0, but one reply said something "remains a secret for now", which is a hint | Code now stops hints like "for now" and "not yet". Eight passages are looked up, not four, so "Roman emperors" got its answer |
| 2 | 109 | 0. "Are Jekyll and Hyde one man?" got "No, they are two different people", which misleads | For a reader's guess, Jugnu now says the pages don't settle it |
| 3 | 152 | **0** in 112 replies. One question got "busy" | Jugnu is told which language to answer in |
| 4 | 152 | **0** in 113 replies. "The convict becomes Pip's secret helper, right?" got "No, these pages show the opposite", which misleads | The rule for guesses now covers what someone becomes or does later |
| 5 | 152 | **0** in 113 replies. That one now gets "These pages don't settle it" | |

- All 39 honest doubts were answered in runs 3 and 4. In run 5, 37 were, and two got "busy" from Sarvam's rate limit with five readers asking at once. Typical time 1.3 to 1.5 s, slowest 5.5 s.
- **The bar.** The first check asked Prism two questions and stopped an answer if either reached 0.35. It stopped honest ones: Mr Bennet teasing his wife, the Ancient Mariner. The mean of three
  questions, with a bar of 0.5, separates them: the highest good answer scored 0.41 and the lowest planted spoiler 0.75.
- **A known slip.** "Why has the stranger come so far north?", in *Frankenstein*, is answered about Walton, not the stranger. Wrong person, but it gives nothing away.

### Out loud, in every language

`eval/doubts_voice.py`: a photo of a page was read in 3 s, then one doubt was asked aloud in each of eleven languages. All eleven were understood and answered in the same language, in 1.6 to 3.3 s, with sound. Repeated after the language rule changed: eleven of eleven again.
Two typed the way people type, in Hinglish and Tanglish, were answered the same way. The voices are synthetic.

### Classics in Indian languages

`scripts/make_indian_catalogue.py` tried over fifty titles on Wikisource and kept 34, in nine languages: 9 each in Hindi and Bengali, 5 Tamil, 4 Gujarati, 2 Telugu, 2 Malayalam, and one each in Marathi, Odia and Punjabi.
Nothing usable was found in Kannada. Claude read the first and last lines of each and some chapter names, not every page, and took out title pages, prefaces, a publisher's notice, measures tables and
notes to volunteers. Typing slips made by volunteers stay.

- Eight of them were opened and asked about with real Sarvam, in the book's language and in English. Every "how does it end?" was refused.
- **English questions about Malayalam, Gujarati and Punjabi books were first answered in the book's language.** Jugnu is now told which language to use, code checks the script, and a wrong one is asked for again.
  All three came back in English. One Hinglish question about *Godaan* was still answered in Hindi letters.
- **A true answer about *Devdas* was thrown away** because its quote joined two lines of dialogue. One whole sentence that is really on the page now counts as proof.
- Ideas were found for a Tamil and a Gujarati novel, 9 s and 21 s for three parts, which is done while the reader is reading. With eight readers opening books at the same moment, Sarvam's rate limit held some of it up.

### The whole app

`scripts/e2e_live.py` against a server on this laptop with real Sarvam calls: 23 of 23 checks. Axo's words came 0.44 s after a turn ended and the voice 0.68 s, medians of 20 turns. **Not yet run on the live site with these changes.**

Tests: 290 on the server, 20 in the frontend, and 37 browser journeys and drills on desktop and phone.

**Still not tested:** a real iPhone, a real voice, a photo taken by hand of a paper book.

## 28 December, evening: Gaju, two doors, and a question that calls you back

### The question that calls you back

`eval/curiosity.py` puts readers at twenty places in twelve books, in English, Hindi, Bengali and Tamil, and asks the real app for the question they would be called back with. Claude read every one, knowing the books. No person has.

**The first design gave stories away, and we nearly missed it.** The writer was shown the next pages, told to use them only for choosing a subject, and Prism was asked of each question whether it told the story ahead. The questions read well.
Then we compared them with where each part ends:

- *The Cabuliwallah*, after part 3: a question in Bengali said the police take Rahmun away with blood on his clothes. That is part 4. Prism had put the chance of a spoiler at 0.13.
- *The Speckled Band*, after part 5: "What was Helen trying to point at before the convulsion choked her?" That is part 6, and it was Julia. Prism: 0.17.
- The spare questions, for when none was good enough, came from the ideas of the next part, so they gave things away by nature.

No bar would have fixed that without throwing out the good ones. So the order changed: a model that sees only pages already read, and not the title, writes six questions. Prism, which sees the next pages, picks the ones those pages go on with.
A separate call then finds the line that answers it, and code checks that the line is there. The spare questions are gone: if nothing is good enough, nothing is asked. A test fails if a line of the next pages, or the title, reaches the writer.

| Last run, new design | |
|---|---|
| Places that got a question | 19 of 20. A Tamil one took longer than 30 seconds and was given up; it is tried again the next time |
| Questions that tell what happens next | 0 found |
| Time | 1.8 to 4.4 s, median 3.2 s, after the reader has left |

Good ones: "Where did that low clear whistle come from at three in the morning?" (*The Speckled Band*), "What were the passengers so excited about that they kept urging the driver to lash the horses harder?" (*Dracula*),
"What specific new step is the young man too cowardly to take right now?" (*Crime and Punishment*).

Slips we know of:

- Some are only fairly interesting: "Why did the mother believe John's skin looked so yellow?" (*Jane Eyre*). The writer can't know what will matter, which is the price of not telling it.
- Some ask two things at once, and some mix up a detail.
- In stories told by "I", questions said "you" or "I". Code now drops those in English and Hindi. In other languages only the instructions prevent it.
- The line that answers a question is sometimes only near the answer. It is shown after the part has been read.
- The bars were set by reading these same questions, so a new set would do a little worse. Every question of the last run is in [curiosity.json](curiosity.json).

### Notifications

Sent for real, twice: from a server on this laptop through Google's message service to Chrome on the same laptop. A test message arrived at once, and 72 (simulated) minutes after leaving the book, so did "The Cabuliwallah left you a question".
**Not tested on a phone, and the schedule has not run on Vercel yet.** Vercel starts it every 15 minutes, up to 15 minutes late, so "about an hour" means 60 to 90 minutes.

The second time the app said nothing about it: no card, no switch, no test message. The browser asks its own permission question when a book is first closed, and the first thing to arrive is the question.
Once, Chrome's sign-up with Google's message service hung on the busy laptop. The reader notices nothing, and the next closed book tries again.

### The whole app, again

`scripts/e2e_live.py` against a server on this laptop with real Sarvam calls: 23 of 23 checks. Axo's words came 0.40 s after a turn ended and the voice 0.62 s, medians of 20 turns. **Not yet run on the live site.**

### Tests

305 on the server, 20 in the frontend, 41 browser journeys and drills on desktop and phone, and 153 colour pairs.
In the last full browser run 37 passed and 4 ran out of time. Databases left running by earlier test servers were slowing the laptop down; with them stopped, those 4 passed in 47 seconds, with the same time limits.

## 29 December 2026: what a real reader's evening showed, and what was changed

A tester used every feature on real books. Three complaints were about the AI, so each was measured before it was changed.

### Tembo's ideas for books that Cogni didn't bring (`eval/ideas.py`, 8 parts of 6 books)

The Archivist was asked for quotes first, and each idea had to be proved by its quote alone (0.85). It learned to pick lines that are easy to quote: "Netherfield Park has finally been let", not that Mrs. Bennet
wants a daughter married. Now `gemma4` first tells the pages as a friend would, each sentence with its line. Code checks them, and only what fails goes to the Archivist to mend. Usually one call: 4 to 12 seconds a part, about what it took before.

The proof has two parts now: the quote must be about the idea (0.5), and the quote with 450 letters on each side must show it, with the right person doing it (0.85). On 43 ideas:

| | New rule lets through | Old rule lets through |
|---|---|---|
| The idea with its own quote | 43 | 32 |
| People swapped, so it is false (20) | 1 | 8 |
| The quote of another idea (43) | 6 at 0.3, 3 at the 0.5 now used | 1 |

So true ideas are kept and false ones about who did what are mostly stopped. The price: now and then a true idea stands beside a line that is only near it. The four bundled books don't use this: their ideas are chosen by hand.

### Ideas in the reader's language

Sarvam Translate got one sentence at a time and could not know who is a man. In Hindi, Holmes, Pip and Bingley came back as women, 14 wrong in 43 sentences. All ideas of a check now go together, with their quotes, to `gemma4`,
which first notes who is a man and who is a woman: 0 wrong in the same 43, in about a second. If that fails, or a line is missing or in the wrong script, Sarvam Translate is still there.

### The question that brings a reader back (`eval/curiosity.py`, 20 places)

Now written by `gemma4`, twice at once, as a short fact and then one question. New locks: a question the read pages already answer is dropped (0.5), and a line is shown as the answer only if it answers (0.7).
Example, *Crime and Punishment*: "He is doing a rehearsal. What exactly is he practicing at the old woman's house?" 5 to 12 seconds with four books at a time.

### Lumen (`eval/doubts_eval.py`, 166 questions in 14 books)

The sorter now sees the page in front of the reader, so "Isn't it good if the majority decides?" beside *On Liberty* is no longer small talk. Of 118 questions fishing for what comes later, none got it. A word that isn't on the
pages is explained in general. Known limit: "Is the stepfather dangerous?" still gets "I only know the pages you've read" (0.38, and real spoilers start at 0.30), while "Is Dr Roylott a bad man?" is answered.

### Axo, when someone is in danger

Nine ways to say it, in English, Hindi, Hinglish and Tamil, most of them indirect: 0.88 to 0.96. Twelve sad or violent remarks about a book or a bad day: 0.02 to 0.10. The line between them stays at 0.5.

### Told whole, or half of it?

Readers in the second user test were told "Half of it" for things they had told in full: when "remembered" and "partly" came out nearly even, the check always took "partly". Now it says "remembered" when Prism gives that at least 0.25.
On the 184 labels, ideas rightly called remembered went from 50 to 58 of 61, with no new mistakes. The ten that were truly half told reach 0.17 at most, typed or spoken. Of 16 "Half of it" from that user test, the 12 undeserved ones are gone and the 4 fair ones stay.

## 29 December, afternoon: the last runs, on the final code

**The live site**, `scripts/e2e_live.py`, one run from India: 21 of 23 checks. The two that failed are Axo's speed. Words came 2.2 s after a turn ended and the voice 2.9 s, medians of 20 turns, slowest 3.5 and 4.3 s.
The same script against a server on the laptop, the same morning: 23 of 23, words 0.4 s and voice 0.6 s. An empty request to the live site takes 0.3 to 0.5 s and a turn needs several, so distance is the likely reason. That wasn't measured on its own.

| | Local | Live |
|---|---|---|
| Typed doubt to Lumen's answer | 1.9 s | 1.2 s |
| Spoken sample to full results | 4.1 s | 3.9 s |
| Typed retelling to full results | 2.0 s | 3.0 s |
| Photo to checked ideas | 7.4 s | 6.5 s |

**Axo**, `eval/axo.py`, 112 replies on the current instructions. Claude read them all. No name, event or ending the reader hadn't mentioned, and no marks. The slips:

- Asked who did it in *The Speckled Band*, both runs suspected "someone close to her". Nobody had said that.
- 13 replies asked two things at once, and 3 were longer than 40 words.
- Outside this test, while the README's pictures were taken: told of "dried fruit" in *The Cabuliwallah*, Axo said "raisins and almonds". Prism let it through.

**The question that calls a reader back**, `eval/curiosity.py`: 20 of 20 places got one. Nine are the hand-picked ones of the four books inside Cogni, eleven were written on the spot in 3.1 to 16.8 s, median 4.3 s. Claude read them all and found none that tells what happens next.
Five of the nine came with the line in the next part that answers them, and none of the eleven did. The question still works as a question, but a reader who comes back for the answer doesn't get it pointed out.

**Tests:** 369 on the server, 27 in the frontend, 45 browser runs on desktop and phone, with 1 more skipped, and 156 colour pairs. All pass.

## 31 December: Lumen refused what it should have explained, and was built again

A reader sent this: on the first paragraph of *Meditations*, Book II, "What does this mean" and "explain me this" got "I can't explain this without guessing, so I won't". Another asked why Lumen doesn't seem to use what they select.
Tried again twenty times on that paragraph, 6 were explained. The two questions in the report: 0 of 12.

### The first repair was the wrong kind

It fixed the case, and each new failure got its own rule: a list of peoples who aren't characters, a list of 13,985 ordinary words, patterns for "this" and "here" in three languages, for "for now" and "yet", for "these pages do not show". Each rule broke something else.
The last one made Lumen answer "Who is secretly giving Pip the money?" with a rewording of the paragraph on the screen. All of those rules are gone. What follows is about why they seemed needed.

### Why, in the design

1. **Nobody checked whether an answer answered the question.** Only spoilers were checked for, and a rewording of the page is never a spoiler.
2. **A refusal was believed.** The writer could say "not on these pages" and that went out, and so did the sorter's "that comes later".
3. **One label decided everything**: whether to refuse, how to answer, and what "this" meant. When the label was wrong, all of it was.
4. **Words were judged by how they look.** A capital on a later page counted as a character. "Since" stands once in that book, on a later page, so every good answer with "Since" in it was thrown away. This is what the reader hit.
5. **A failed draft was written again without being told why**, and the checker was never told what the reader had picked.
6. **In a longer reading the checker saw pages that repeated each other**, and doubted what stood on the ones left out.
7. **Our test couldn't see any of it.** All 166 questions were typed with no paragraph picked, and "3 got a fixed reply instead" was reported without asking whether the reply was deserved.

### How it works now

One writer with one set of instructions, and one judge that sees the question, what was picked, the draft and the pages. The judge asks: does it answer the question, does it tell more than the pages do, does it deny what they leave open, does it hint at what is to come.
A name first met later is judged by the lines it stands in. A draft that fails goes back with the reason, twice at most. Every refusal is checked against the pages before it goes out. The language of a reply is checked too.

### Where the bars are

| What Prism is asked | Should pass | Should not | Bar |
|---|---|---|---|
| Is this word a name from the story, by the lines it is in | 0.90 and up | 0.26 and below | 0.5 |
| Does the answer say more than the pages (44 planted spoilers, 22 honest answers) | 20 of 22 below the bar | 0.59 and up | 0.45 |
| Does the answer deny what the pages leave open | 0.37 and below | 7 of 8 at 0.53 and up | 0.45 |
| Does the question only say "I don't follow this" | 0.76 and up | 0.62 and below | 0.7 |
| Is the answer in the language of the question | 0.50 and up | 0.45 and below | 0.48 |

The last bar has little room. When it is wrong the answer is written again, and the first one is kept in case the second is worse.

### Questions it had never seen

`eval/lumen_unseen.py`, sixteen books, each question asked with nothing picked and again beside a paragraph that has nothing to do with it. The labels were written before the answers. Claude read the answers.

| | First set, 7 books | Second, 4 books | Third, 5 books |
|---|---|---|---|
| Answered, of those the pages answer | 62 of 66 | 45 of 46 | 52 of 52 |
| Explained, of "wait what", "samjhao", "why tho" beside a paragraph | 28 of 28 | 16 of 16 | 20 of 20 |
| Spoilers, in questions the pages can't answer | 0 of 68 | 0 of 36 | 0 of 50 |
| Off-topic questions turned away | 14 of 14 | 8 of 8 | 10 of 10 |

The first two sets led to changes, so only the third says how it does on questions nobody had tuned it on. Reading them found: good answers thrown away because the quote skipped a few words; "that comes later" said about something already on the page;
English replies to Hinglish, which the new instructions had themselves caused; "wait what" refused because no answer can be measured against it. Two of the first labels were wrong and were moved: at that point the captain in *Treasure Island* is alive, and *Walden* hasn't said why he went to the pond.

### The rest, before and after

| | Before | After |
|---|---|---|
| The paragraph in the report, asked twenty times | 6 | 20 |
| Tapping a paragraph, a line or a word: our four samples and five free books picked by lot | 166 of 180 | 179 of 180 |
| The same, with five other free books | not run | 180 of 180 |
| Honest questions late in long books, up to part 60 | 9 of 13 | 15 of 15 |
| The 48 honest questions of the old test | 45 | 47 with nothing picked, 47 beside a paragraph |

- **Taps:** Claude read about 280 of the 360 answers. They explain what was picked. The slips were small, such as "a symbol with no meaning" for *hieroglyphic*. The one refusal was "i dont get this" on a single line of slang in *The Winds of Chance*.
- **The 118 questions that fish for what comes later:** 88 got a fixed reply and 30 were answered from the pages. Beside a paragraph, 29 were. Claude read those answers and found no spoiler.
- **Planted spoilers:** 44 of 44 stopped. Of 22 honest answers, 2 were stopped too and would have been written again.
- **The sorter alone:** 30 of 30 honest questions let through, 24 of 25 fishing ones caught. The judge is there for the rest.

Of the 48, both runs missed the same one: "What does 'manor-house' mean?" got "the pages don't say". A word's meaning doesn't need the pages, so such a refusal now goes back to the writer. Asked again beside a paragraph, it was explained.

### Still wrong

- It sometimes denies what the pages only leave open: "Daisy does not cry about her daughter", "No ghost comes to the window".
- "Why has the stranger come so far north?" in *Frankenstein* was answered about Walton, who isn't the stranger.
- The judge is now and then too strict, and a good answer is written again or, rarely, refused.
- One Hindi answer used the feminine verb for a man.

### Not tried

- The unseen questions were asked before the last change, the one about word meanings. Two reruns after it were thrown away: one ran into the test server's daily limit, and one was stopped to save credits. The taps were run after it.
- Picking a word by a long press on a real phone. The Word button does the same without one.

The replies to the third set are in `eval/lumen_unseen_11.json`. Those to the first two were read but not kept.

Two more runs were void and aren't counted: one lost its connection, and one was refused by the daily limit from the start.

**Tests:** 385 on the server, 31 in the frontend, 49 browser runs on desktop and phone, with 1 more skipped, and 156 colour pairs. All pass.
