# How well does Cogni judge?

Written by `python eval/tune.py` from saved runs. Live calls to Sarvam, 25 to 27 December 2026.

**Read this first.** Claude wrote every label, before seeing any model output. No person has checked them. The voices are synthetic. The sets are small,
so a difference of two or three answers means little.

## Did the reader keep the idea?

184 labels: 7 passages (essays, a story, a Hindi essay, a note written for this test), retold in English, Hindi and both at once.
"Decided" leaves out the times the grader said it can't tell.

| Grader | Top choice right | Decided | Right when decided | Wrongly said "contradicted" |
|---|---|---|---|---|
| **Prism, the reader's own words** (in the app) | 171 of 184 (93%) | 163 of 184 (89%) | 158 of 163 (97%) | 0 |
| Prism, after Bulbul spoke them and Saaras wrote them down | 170 of 184 (92%) | 165 of 184 (90%) | 156 of 165 (95%) | 0 |
| Prism, on an English translation | 168 of 184 (91%) | 162 of 184 (88%) | 154 of 162 (95%) | 1 |
| `sarvam-105b` picking a label | 161 of 184 (88%) | 184 of 184 (100%) | 161 of 184 (88%) | 1 |

**The fairest number.** The app's thresholds were chosen on the first 61 labels. The other 123 were written later and chose nothing.
On those, Prism decided 104 of 123 (85%) and was right on 102 of 104 (98%), with 0 false "contradicted".
95 of them are about passages the thresholds had never met.

| Language | Labels | Top choice right | Right when decided | The same, spoken |
|---|---|---|---|---|
| English | 102 | 93 of 102 (91%) | 85 of 88 (97%) | 81 of 88 (92%) |
| Hindi | 37 | 35 of 37 (95%) | 33 of 34 (97%) | 34 of 35 (97%) |
| Hindi and English mixed | 45 | 43 of 45 (96%) | 40 of 41 (98%) | 41 of 42 (98%) |

### What it says against what is true

| Truth | recalled | partial | contradicted | absent | can't tell |
|---|---|---|---|---|---|
| **recalled** | 58 | 0 | 0 | 1 | 2 |
| **partial** | 0 | 4 | 0 | 2 | 4 |
| **contradicted** | 0 | 0 | 26 | 2 | 3 |
| **absent** | 0 | 0 | 0 | 78 | 4 |

Since 27 December a tie counts. When "recalled" and "partial" together reach 0.70, but neither is sure alone, it did come up, and the reader gets credit for it.
Here that covers 8 ideas: 8 the reader did recall, 0 they recalled in part and 0 they left out or got wrong.
Since 29 December a second bar says how much: "recalled" at 0.25 or more is the whole idea, less is "partly". People who tell a story in their own words were shown "Half of it" for things
they had told in full. The ten true halves reach 0.17 at most, typed or spoken, so the bar sits in the empty space above them.
Both bars were picked on these same labels, so expect a little less on new ones. Only the table just above uses the rule. The other numbers on this page leave it out.

### Is a high score worth trusting?

| Prism's score | Answers | Average score | Actually right |
|---|---|---|---|
| 0% to 50% | 11 | 42% | 45% |
| 50% to 70% | 26 | 60% | 88% |
| 70% to 90% | 82 | 81% | 96% |
| 90% to 97% | 65 | 94% | 98% |

### Thresholds, cross-validated

Each passage is scored with thresholds picked on the others (general / contradicted). Held out in turn: **165 right, 7 wrong, 12 can't tell, 1 false "contradicted"**.
The app uses 0.55 / 0.70. Picking on everything would give 0.45 / 0.55, so they stay as they are: the difference is within the noise, and telling a reader they are wrong should need more certainty.

| Passage left out | Labels | Thresholds | Right | Wrong | Can't tell | False contradicted |
|---|---|---|---|---|---|---|
| art_of_war | 25 | 0.50 / 0.65 | 21 | 1 | 3 | 0 |
| hindi_essay | 30 | 0.45 / 0.55 | 27 | 2 | 1 | 0 |
| kabuliwala | 23 | 0.45 / 0.55 | 17 | 1 | 5 | 0 |
| meditations | 31 | 0.45 / 0.55 | 31 | 0 | 0 | 0 |
| on_liberty | 24 | 0.45 / 0.45 | 22 | 1 | 1 | 1 |
| radio_note | 28 | 0.45 / 0.55 | 27 | 1 | 0 | 0 |
| walden | 23 | 0.45 / 0.55 | 20 | 1 | 2 | 0 |

## Are the ideas really on the page?

The 4 built-in works have 37 parts and **215 ideas**, 5 to 6 in each. Claude chose them by hand, because a story's first check decides
whether a reader trusts the second. Code checks that each quote is on its page, word for word, and that no question gives its answer away. Prism checks that the quote
backs the idea up, and Claude read the ones it doubted again (`scripts/library_ideas.py`). No person has checked them.

Every other book goes through the app's own page reader. Its numbers are in `eval/log.md`.

## The rest

| What | Result | Script |
|---|---|---|
| Names from the book heard correctly | 13 of 13 with the book's own terms, 12 without. Too easy with a synthetic voice to show much | `stt.py` |
| The whole loop in every language | 11 languages, 3 ideas each: 27 of 33 right, 6 remembered ideas shown as "partly", 0 can't tell, 0 wrong. Axo answered out loud, in the reader's language, in 11 of 11 | `languages.py` |

## What these numbers can't tell you

- How it does with a real voice, in a real room, on a real phone.
- Whether people agree with the labels, or with each other.
- Whether anyone remembers more a month later. Nobody has used it for a month.
