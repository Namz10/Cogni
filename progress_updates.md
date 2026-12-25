# Points tracker, updates and posts

The rules behind this are in [build_plan.md §5](build_plan.md#5-leaderboard-gameplan), read on 25 Dec 2026.
**Everything closes at midnight at the end of Tue 29 Dec.** Scores shown on the leaderboard are the only real ones: "Target" is a plan.

## Tracker

| Category | Target | Done so far | Still to do |
|---|---|---|---|
| Progress stage | 50 | Started: 10 | Pick **Building** in the 26 Dec update. Pick **Shipped** once the final submission is in |
| Sarvam products | 45 | Six in the code: 105B, Prism, Saaras, Bulbul, Document AI, Translate | Push, then tick all six in the update |
| Build streak | 40 | 25 Dec | A real commit pushed on **26, 27, 28 and 29 Dec**. Missing one day loses 5 plus the bonus 15 |
| Project score | up to 50 | Core loop and web app built | Real phone test, polish |
| Indian languages | 20 | Whole loop run in all ten ([results](eval/languages.json)) | Name all ten in the update |
| Live link | 10 | https://cogni-tau-six.vercel.app, checked 25 Dec, opens without a login | Put it in the 26 Dec update |
| Demo video | 10 | | 28 Dec |
| README | 5 | Setup steps and live link, on `day-1` | Merge to `main`, which is what visitors see first |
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
Cogni's full loop now works, on the web and on a phone screen.

Read, close the book, and say what stayed in any mix of languages. Cogni puts your words next to the sentence on the page: kept, partly, didn't come up, or the page differs. Then a student who has never seen the book asks up to three questions, and you finish with one sentence of your own. Ideas come back later as questions.

Try it without signing up: https://cogni-tau-six.vercel.app

How it uses Sarvam:
- Document AI reads page photos
- Sarvam 105B finds ideas, each with a quote that code checks against the page, and plays the student
- Saaras v4 transcribes mixed speech, helped by names from the page
- Prism judges every verdict and checks that questions don't give the answer away
- Bulbul reads the questions and recap aloud
- Sarvam Translate puts ideas in the reader's language

Languages run through the whole loop: English, Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil, Telugu.

Measured, on small sets labelled by us: Prism's top choice matched 58 of 61 labels. Numbers and limits are in eval/log.md.
```

### Sun 27 Dec, stage: Building

Write it from that day's commits: real phone photos, human voices, the final evaluation. Add the live link again.

### Mon 28 Dec, stage: Building

Add the demo video link. Mention the README and the feedback form if they are done.

### Tue 29 Dec, by 8 pm, stage: Shipped

Only after the final submission is in. Include the live link, video, repo and the six products.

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
Cogni is live. Read two pages of Meditations, close the book, and say what you remember.

It shows what you kept, what you mixed up, and the exact sentence that proves it. No sign-up.

https://cogni-tau-six.vercel.app

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
The student in my reading app has never read the book.

It gets your words, the title and one cue. No page text, no quotes. So it can ask a real question without giving the answer away.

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
Spaced repetition is only as good as the question.

7 of my 15 review questions were "What else mattered in that part?" Useless a week later.

Now each question gets a second try that can't leak the answer. 1 of 14 is vague.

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
I graded 61 labelled pairs of book ideas and retellings in English, Hindi and a mix.

Prism's top choice was right 58 times. Sarvam 105B, asked to do the same job, 50.

Small set, my own labels. Enough to pick the judge.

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

1. [ ]

```text
Five days, one reading app.

Cogni: close the book, say what stayed in any mix of languages, and see it next to the page. Then explain it to a student who hasn't read it.

Try it without signing up: https://cogni-tau-six.vercel.app

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

2. [ ]

```text
What Cogni can't do yet, honestly:

- It checks up to 6 pages at a time, not a whole book
- My test sets are small and mostly synthetic voices
- Sometimes it says "Can't tell". I prefer that to a wrong verdict

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

3. [ ]

```text
Best design rule I followed this week: models propose, code decides.

The model suggests a quote, code finds it on the page. The model copies your words, code checks you said them. Prism gives a score, code sets the bar.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

4. [ ]

```text
"एक सवाल पूछूँ?"

In Cogni you choose the language the student asks in. I ran the whole loop in English and ten Indian languages: speak, transcribe, judge, ask.

No wrong verdicts. A cautious "can't tell" in five.

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

5. [ ]

```text
The part of reading I always skipped was the two minutes after closing the book.

Cogni is those two minutes. Code, test results and everything that went wrong:

github.com/Namz10/Cogni

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

