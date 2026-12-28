# Design

The logo's world, turned up: three small friends, one thick ink line around everything drawn, and full blocks of colour. Warm paper by day, deep violet by night.

## Colour

Colour has a job here: it says whose screen this is before a word is read. Every colour is a token in `frontend/src/styles/base.css`. `scripts/check_contrast.py` checks 153 pairs, in every world and both themes.

| World | Block | Where |
|---|---|---|
| Jugnu | Indigo `#3a45c2` | Ask Jugnu. Night, so its light shows |
| Gaju | Coral `#ff9577` | Tell Gaju, results, Memory |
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
| Baloo 2 | Headings and buttons. Drawn for Indian scripts as well as Latin, and round like the logo |
| Mukta | Everything else in the interface, in Latin and Devanagari |
| Literata | Books, quotes and the reader's own words. If it's in Literata, somebody wrote it |

Fonts are served from our own site. Reading size is adjustable in the reader.

## Shape and space

Cards have 22 px corners, fields 28 px, buttons are pills. Drawings use a thick aubergine line; interface borders are thin and quiet. No shadows, no colour blends, no glass.
Phones get a bottom bar and one column. From 1060 px, a dark side rail carries the navigation.

## The three friends

All three are drawn in code, in the same 5 px aubergine line, and follow what is happening. None of them is ever disappointed.

**Jugnu, the firefly** (`frontend/src/jugnu.tsx`). Ask Jugnu, and beside a line you tap while reading. Its light is the only sign it gives: a soft glow when it's ready, a pulse while it looks through your
pages, bright when it found an answer, dim when your pages don't have one. It answers once and stops. It isn't a chat, so it has no bubbles.

**Gaju, the baby elephant** (`frontend/src/gaju.tsx`), from *gaja*. Tell Gaju and Memory. An elephant never forgets, and the red thread on its trunk is the knot people tie to remember something. It flaps its ears while
you talk, looks up while it compares, and lifts its trunk when something stuck. After a poor result it is friendly, not sad.

**Axo, the axolotl** (`frontend/src/axo.tsx`). Talk to Axo. It has moods, not opinions. Axo never sits beside a verdict or a page, because someone who sees it there will think Axo is judging; browser tests fail
if it does. It is offered only where something has ended: the end of a reading, and the end of a check.

## Motion

Pages change with the browser's View Transitions; a tapped book cover travels to the next screen. Presses give a little. Progress fills once, when something was
really finished. With reduced motion switched on, all of it stops.

## Words

Plain and short. Say what happened and what to do next. Never "Oops". A result says "You left out", which is a fact, and never scolds.
The three features have fixed names, each with what it is for: "Ask Jugnu" clears a doubt, "Tell Gaju" checks my memory, "Talk to Axo" is just a chat.
In Memory an idea is "Yours now" or it "Slipped away". A question that calls someone back is about the book, never about Cogni. Results have fixed headings: "You remembered", "You left out", "The book says it differently", "Couldn't tell".
