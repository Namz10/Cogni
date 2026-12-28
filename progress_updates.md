# Points tracker, updates and posts

The rules behind this are in [build_plan.md §5](build_plan.md#5-leaderboard-gameplan), read on 25 Dec 2026.
**Everything closes at midnight at the end of Tue 29 Dec.** Scores shown on the leaderboard are the only real ones: "Target" is a plan.

## Tracker

| Category | Target | Done so far | Still to do |
|---|---|---|---|
| Progress stage | 50 | Started: 10 | Pick **Building** in the 26 Dec update. Pick **Shipped** once the final submission is in |
| Sarvam products | 45 | Ten used in the app: 105B, 105B conversations, Gemma 4, EmbeddingGemma, Prism, Saaras, Dictate, Bulbul, Document AI, Translate | Tick every one the form lists |
| Build streak | 40 | 25 and 26 Dec | A real commit pushed on **27, 28 and 29 Dec**. Missing one day loses 5 plus the bonus 15 |
| Project score | up to 50 | Days 1 to 3 built: loop, library, redesign, evaluation | Real phone, real voice, a few real readers |
| Indian languages | 20 | Whole loop run in all ten ([results](eval/languages.json)) | Name all ten in the update |
| Live link | 10 | https://cogni-tau-six.vercel.app, checked 26 Dec with real Sarvam calls, opens without a login | Put it in the 26 Dec update |
| Demo video | 10 | | 28 Dec |
| README | 5 | Rewritten with pictures, architecture and results, on `day-3` | Merge to `main`, which is what visitors see first |
| Social posts | 100 | 0 of 25 | Five a day. An unused day can't be made up |
| Product feedback form | 10 | | [Send it](https://tally.so/r/EqK2bo) once, from [FEEDBACK.md](FEEDBACK.md) |

## Every day

1. Push one real commit.
2. Post five times. X takes these as they are; LinkedIn, Threads, Bluesky, Instagram, Facebook, Reddit, Medium, DEV, Hashnode and YouTube count too. Tag **both** accounts and keep the hashtag.
3. Submit each link with "Add a social post" on the [hackathon page](https://www.sarvam.ai/year-end-hackathon), before midnight.
4. Send the day's update by 8 pm. Reviews take about 3 hours and stop from midnight to 8 am.
5. Once: the feedback form. Before 29 Dec: read Discord for the **final submission**, which is separate from updates.

## Updates to paste

### Sat 26 Dec, stage: Building

Sarvam products to tick: Sarvam 105B, Prism, Saaras, Bulbul, Mayura/Translate, Document AI.

```text
Cogni's core feature works, and you can try it on the live link.

Read, close the book, and say what stayed in any mix of languages. Cogni puts your words next to the sentence on the page: kept, partly, didn't come up, or the page differs. Then Axo, an axolotl who has never seen the book, asks up to three questions, and you finish with one sentence of your own. Ideas come back later as questions.

New today: four complete stories and essays to read inside the app in two-minute parts, including one in Hindi, a full redesign in light and dark, and links between books.

Try it without signing up: https://cogni-tau-six.vercel.app

How it uses Sarvam:
- Document AI reads page photos
- Sarvam 105B finds ideas, each with a quote that code checks against the page, and plays Axo
- Saaras v4 transcribes mixed speech, helped by names from the page
- Prism judges every verdict and checks that questions don't give the answer away
- Bulbul reads the questions and recap aloud
- Sarvam Translate puts ideas in the reader's language

Languages run through the whole loop: English, Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil, Telugu.

Measured on 184 retellings labelled by an AI assistant, not yet by a person: Cogni decided 163 and got 158 right. It never wrongly told a reader they were mistaken. Limits are in eval/results.md.
```

### Sun 27 Dec, stage: Building

Write it from that day's commits: real phone photos, human voices, the final evaluation. Add the live link again.

### Mon 28 Dec, stage: Building

Add the demo video link. Mention the README and the feedback form if they are done.

### Tue 29 Dec, by 8 pm, stage: Shipped

Only after the final submission is in, and after `books-and-doubts` is merged and live. Add the video link if there is one.

Sarvam products to tick, where the form lists them: Sarvam 105B, 105B conversations, Gemma 4, EmbeddingGemma, Prism, Saaras, Dictate, Bulbul, Document AI, Translate.

```text
Cogni is finished: it helps you remember what you read, and finish the book.

New since the last update:
- Ask Jugnu. Stuck on a word, a long sentence or a hidden meaning? Tap the line and ask, by voice or typing, in any mix of languages. Jugnu, a firefly, answers from the pages you've already read and shows the line it used.
- 34 classics in nine Indian languages, free to read inside the app: Godaan, Devdas, Ponniyin Selvan, Indulekha, Kanyasulkam and more.

So there are three separate things to do with a book: ask Jugnu while you read, check your memory when you close it, and talk to Axo, a curious friend who hasn't read it.

Try it without signing up: https://cogni-tau-six.vercel.app
Code and every test result: https://github.com/Namz10/Cogni

How it uses Sarvam:
- Document AI reads page photos
- Saaras v4 writes down what you say, and Dictate types spoken doubts
- Gemma 4 answers doubts, EmbeddingGemma finds the right earlier pages, and Prism stops answers that go beyond them
- Prism also judges what you remembered
- Sarvam 105B finds the ideas on a page, and 105B conversations speaks as Axo
- Bulbul reads answers aloud, and Translate puts ideas in your language

Tested on 152 questions, 113 of them fishing for spoilers: none was given away. An AI assistant wrote the questions and read the replies, not a person.
```

## Posts

Replace `VIDEO` before posting. A screen recording or screenshot helps most on the first post of each day. Drafts from 27 Dec on use results from 25 Dec: replace any number that has changed.

### Fri 25 Dec, before midnight

1. [ ]

```text
Finish a book, forget it in a month. I want to fix that.

For the @SarvamAI Year-End Hackathon I'm building Cogni: close the book, say what stayed with you, and see what you kept, with quotes from the page as proof.

Day 1 done.
@SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
Sarvam 105B proposed 30 ideas from 4 book pages. Cogni kept 12.

12 failed: the quote was wrong or didn't back the idea. 6 were repeats or extras.

Code finds the quote on the page, then Prism checks that it supports the idea.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
Reading at 1 am should count for the day you're still awake in.

In Cogni, the day ends at 4 am. Five days of reading earn a rest day. And logging pages still works when the AI is down.

Building it for the @SarvamAI hackathon. @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
Tip for tool calling with Sarvam 105B, from a small test today:

reasoning_effort "low": called the tool in 2 of 4 runs, 5 to 11 s
reasoning_effort "none": 4 of 4, under 1 s

Try "none" first for extraction.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
Cogni can now read a Hindi page, pick out the ideas, and prove each one with a quote in Hindi.

So far I've tested clean printed pages. Real phone photos are next, then retelling a book in Hinglish.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Sat 26 Dec

1. [ ]

```text
Cogni is live, and it has books in it now.

Read two minutes of Sherlock Holmes, Tagore or Premchand. Close the book. Tell an axolotl what stayed with you, in Hinglish if you like.

No sign-up: https://cogni-tau-six.vercel.app

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
Axo, the student in my reading app, has never read the book.

It gets your words, the title and one cue. No page text, no quotes. So its questions are real ones.

You can open the exact JSON it was sent.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
I told my own app "I got that backwards" and explained it properly. It said it couldn't tell.

I graded 22 answers. 9 of 17 verdicts were right. I changed what Prism is shown: 17 of 17. Then 12 of 13 on fresh ones.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
Today's bug: I retold a story well and my app said none of it came up.

The ideas it was checking were true, but nobody would mention them. A poker. A sum of money.

Now it asks: what would a friend tell you about this page?

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
"God से जो कुछ भी आता है उसमें कोई providence नहीं होती"

Cogni compared that Hinglish line with an English page from 1862 and found the one thing I'd got backwards.

Saaras wrote it down. Prism judged it.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Sun 27 Dec

1. [ ]

```text
If you don't mention an idea, did you forget it? Not necessarily.

Cogni says "Didn't come up", never "You missed this". Silence doesn't lower your score. Only an answer to a direct question does.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
184 retellings of book pages in English, Hindi and a mix. Which model should judge?

Sarvam Prism: 97% right when it decides, and it says "can't tell" for the rest.
Sarvam 105B picking a label: 88%.

Small set, AI labels.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
Give speech recognition the book's own names.

Without them, Therien in Walden came back as "Thalian". With Saaras keyterms, it was right.

Cogni takes the terms from your page photo before it transcribes you.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
To finish a session, you write one sentence to keep.

Paste the author's sentence and Cogni answers: "That is the book's sentence. How would you say it?"

My favourite error message so far.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
Next time you open the book, Cogni starts with "Previously, in your words": your last takeaway, read aloud by Bulbul, and the question you left open.

Like a series recap, except you wrote it.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Mon 28 Dec

1. [ ]

```text
Two minutes of Cogni, start to finish: read, close the book, retell it in Hinglish, get caught on one mistake, fix it for a student.

VIDEO

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
What does one full reading session cost in AI calls?

One I measured: 19 calls to Sarvam, about ₹0.79. Speech, judging, a student with three questions, and a voice.

The voice was the biggest part, at ₹0.51.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
"Trust me, it's AI" isn't good enough when an app says you remembered something wrong.

So Cogni has a "Show the working" button: every score, the bar it had to clear, what got thrown away, time and cost.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
Found while building with sarvam-105b-conversations: strict json_schema gave me no valid JSON in 12 of 12 calls at 300 max tokens.

A forced tool call: 12 of 12 worked. Hope it saves someone an evening.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
Your reading notes shouldn't be locked in an app.

Cogni exports everything as Markdown, opens your saved ideas offline, and deletes it all in two taps. Page photos are deleted once they're read.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Tue 29 Dec, all five before 8 pm

Post these once the new version is live.

1. [ ]

```text
Five days, one reading app.

Cogni: ask about a line you can't follow, close the book and say what stayed, then talk it over with a friend who hasn't read it. In any mix of languages.

No sign-up: https://cogni-tau-six.vercel.app

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
Ask most AI about a novel and it may spoil the ending.

Jugnu, the firefly in Cogni, only sees pages you've already read. I tried 113 questions fishing for what comes next. No spoilers.

Gemma 4 answers, Prism checks.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
गो-दान. দেবদাস. பொன்னியின் செல்வன். ഇന്ദുലേഖ.

34 classics in nine Indian languages, free inside Cogni. Stuck on a line? Ask in English, Hinglish or the book's language.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
Today's bug: ask about a Malayalam novel in English, and the answer came back in Malayalam.

Now code checks the script of every answer. Wrong one? The model is asked again.

Models propose, code decides.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
What Cogni can't do yet:

- Tests use synthetic voices and AI labels
- No Kannada classics: I found none I could use
- Sometimes it says "Can't tell". Better than a wrong verdict

Code: github.com/Namz10/Cogni

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```
