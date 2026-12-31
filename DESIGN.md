# Design

A well-made book jacket: full blocks of colour, confident type, one ink line around everything drawn. Made for adults who are tired, curious and a little guilty about their unread shelf. Bold, never cute. Warm paper by day, deep violet by night.

## Colour

Colour has a job here: it says whose screen this is before a word is read. Every colour is a token in `frontend/src/styles/base.css`. `scripts/check_contrast.py` checks 153 pairs, in every world and both themes.

| World | Block | Where |
|---|---|---|
| Lumen | Indigo `#3a45c2` | Ask Lumen. Night, so its light shows |
| Tembo | Coral `#ff9577` | Tell Tembo, results, Memory |
| Axo | Teal `#56cdb5` | Talk to Axo |
| The way back into the book | Marigold `#ffb52e` | The book to carry on, the question that calls you back, the place you are in the menu |
| Cogni itself | Violet `#5524b0` | The front page and the menu |

A block (`.solid`) is the same by day and by night, so a character is always recognised. Inside a character's own screens the paper, cards and buttons take a light tint of its colour (`data-world` on the page).
Everything else is quiet:

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--paper` | `#fdf5e8` | `#1a1130` | The page |
| `--leaf` | `#fffdf8` | `#271b44` | Cards and controls |
| `--well` | `#f2e6d3` | `#35265a` | Empty and resting things |
| `--ink` | `#2f1a4d` | `#f5eefc` | Text |
| `--violet` | `#6b34c4` | `#cfb0ff` | The main button, progress, links, focus. Each world has its own |
| `--mark` | `#f7d65a` | `#6a540f` | Highlighter |
| `--kept` / `--mixed` | `#1f6b48` / `#a83222` | `#86d9ae` / `#ffa692` | Verdicts, always with a word and an icon |

**Why so strong.** Saturated, bright colours are felt as [livelier and more pleasant](https://pubmed.ncbi.nlm.nih.gov/7996122/), and [saturation raises arousal more than hue does](https://pubmed.ncbi.nlm.nih.gov/28612080/). So the first screen is one
saturated field with one button in the opposite colour, as the apps people open every day do it. The page you read on stays calm.

**The highlighter rule.** Yellow behind text means one thing: these words are on the page. Never decoration. Marigold is orange enough not to be mistaken for it.

## Type

| Family | Job |
|---|---|
| Anek Latin | Headings, buttons, names. A sturdy grotesque by Ek Type, set tight and large |
| Mukta | Everything else in the interface, in Latin and Devanagari. By the same foundry, so Hindi headings fall back to it |
| Literata | Books, quotes and the reader's own words. If it's in Literata, somebody wrote it |

**The question that calls a reader back is set in Literata, large** (`.wonder`). It comes from the book, so it looks like the book. It is the loudest thing on any screen it appears on.

Fonts are served from our own site. Reading size is adjustable in the reader.

## Shape and space

Blocks and cards have 18 px corners, buttons 12, fields 10, small marks 8. Only the microphone and icon-only buttons are round. Nothing is tilted. Drawings use a thick aubergine line; interface borders are thin and quiet.
Books are objects, so covers cast a soft shadow, and so does a notification. Nothing else does. No colour blends, no glass. No small label above a heading: what a thing is for comes under its name.
Phones get a bottom bar and one column. From 1060 px, a dark side rail carries the navigation.

## The three companions

All three are drawn in code, in the same 5 px aubergine line, and follow what is happening. None of them is ever disappointed.

**Lumen, the firefly** (`frontend/src/lumen.tsx`). Drawn from above like a plate in a field guide, with no face. Ask Lumen, and beside what you pick while reading: a tap picks the line, a selection picks exactly those words, and a small bar offers Word, Line or Paragraph and one-tap questions. The pick is painted in the page's own lilac; yellow stays for quotes. Its light is the only sign it gives: a soft glow when it's ready, a pulse while it looks through your
pages, bright when it found an answer, dim when your pages don't have one. It answers once and stops. It isn't a chat, so it has no bubbles.

**Tembo, the elephant** (`frontend/src/tembo.tsx`), Swahili for elephant. Tell Tembo and Memory. An elephant never forgets. A grown animal in profile, with tusks. It moves its ears while
you talk, looks up while it compares, and lifts its trunk when something stuck. After a poor result it is friendly, not sad.

**Axo, the axolotl** (`frontend/src/axo.tsx`). Talk to Axo. It has moods, not opinions. Axo never sits beside a verdict or a page, because someone who sees it there will think Axo is judging; browser tests fail
if it does. It is offered only where something has ended: the end of a reading, and the end of a check.

## Motion

Pages change with the browser's View Transitions; a tapped book cover travels to the next screen. Presses give a little. Progress fills once, when something was
really finished, and the highlighter is drawn across a line when it arrives in a result. With reduced motion switched on, all of it stops.

## Words

Plain and short. Say what happened and what to do next. Never "Oops". A result says "You left out", which is a fact, and never scolds.
The three features have fixed names, each with what it is for: "Ask Lumen" clears a doubt, "Tell Tembo" checks my memory, "Talk to Axo" is just a chat.
In Memory an idea is "Yours now", it "Slipped away", or Tembo is "Not sure yet". A question that calls someone back is about the book, never about Cogni. Results have fixed headings: "You remembered", "You left out", "The book says it differently", "Couldn't tell".
