# Design

The logo's world: a girl, a laptop, a small axolotl. Beige paper by day, aubergine by night, lavender fields, and one thick ink line around everything drawn.

## Colour

Every colour is a token in `frontend/src/styles/base.css`, written once for both themes with `light-dark()`. `scripts/check_contrast.py` checks each pair used for text.

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--paper` | `#f5efe4` | `#191223` | The page. Beige, never white |
| `--leaf` | `#fffaf2` | `#241a32` | Cards and controls |
| `--well` | `#eae1d1` | `#30243f` | Empty and resting things |
| `--ink` | `#35204a` | `#f2eaf8` | Text |
| `--pencil` | `#665673` | `#b7a8c7` | Second-level text |
| `--field` | `#dfcdf2` | `#38264f` | The one important area of a screen |
| `--violet` | `#74479f` | `#cdb0f2` | Progress, links, focus |
| `--mark` | `#f7d65a` | `#6a540f` | Highlighter |
| `--kept` / `--mixed` | `#2b6a4c` / `#a83a2c` | `#86d1aa` / `#f2a08f` | Verdicts, always with a word and an icon |

**The highlighter rule.** Yellow behind text means one thing: these words are on the page. Never decoration.

**One field per screen.** Lavender says where to look. Home has one only when there is a book to carry on; the three features below it are equal, so all are plain cards. If two areas are lavender, one of them is wrong.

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

## Axo

Axo lives in one place: Talk to Axo, with its card on Home and its part of the front page. It never appears in a check, a review, a timer or a loading screen, because
someone who sees Axo beside a verdict will think Axo is the one judging. A browser test fails if it does. It has moods, not opinions: it is never disappointed by an answer. It is drawn in code (`frontend/src/axo.tsx`), so it follows the theme.

## Jugnu

Jugnu, a firefly, lives in Ask Jugnu, its Home card, its part of the front page, and beside a line you tap while reading. Its light is the only sign it gives: a soft glow when it's
ready, a pulse while it looks through your pages, bright when it found an answer, dim when your pages don't have one. It answers once and stops. It isn't a chat, so it has no bubbles.
The answer shows the line it came from, highlighted. Drawn in code (`frontend/src/jugnu.tsx`), in the logo's colours.

## Motion

Pages change with the browser's View Transitions; a tapped book cover travels to the next screen. Presses give a little. Progress fills once, when something was
really finished. With reduced motion switched on, all of it stops.

## Words

Plain and short. Say what happened and what to do next. Never "Oops". A result says "You left out", which is a fact, and never scolds.
The three features have fixed names, each with a time to use it: "Ask Jugnu" while you read, "Check my memory" after you read, "Talk to Axo" any time. Results have fixed headings: "You remembered", "You left out", "The book says it differently", "Couldn't tell".
