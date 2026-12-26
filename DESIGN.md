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

**One field per screen.** Lavender says where to look. If two areas are lavender, one of them is wrong.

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

Axo is the student, so it appears where it is listening, asking, or pleased with what you said. It has moods, not opinions: it is never sad about a missed
day and never disappointed by an answer. It is drawn in code (`frontend/src/axo.tsx`), so it follows the theme.

## Motion

Pages change with the browser's View Transitions; a tapped book cover travels to the next screen. Presses give a little. Progress fills once, when something was
really finished. With reduced motion switched on, all of it stops.

## Words

Plain and short, the way a friend talks. Say what happened and what to do next. Never "Oops", never "You missed".
"Didn't come up", "Page differs" and "Can't tell" are fixed terms; use them as they are.
