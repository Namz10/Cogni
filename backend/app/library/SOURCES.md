# Library sources and rights

Every work here is complete and in the public domain in India and the United States.

| File | Work | Source |
|---|---|---|
| `speckled-band.json` | Arthur Conan Doyle, "The Adventure of the Speckled Band" (1892) | Project Gutenberg #1661 |
| `kabuliwala.json` | Rabindranath Tagore, "The Cabuliwallah", in *The Hungry Stones and Other Stories* (1916) | Project Gutenberg #2518 |
| `bade-ghar-ki-beti.json` | प्रेमचंद, "बड़े घर की बेटी" | [Hindi Wikisource](https://hi.wikisource.org/wiki/प्रेम-द्वादशी/५_बड़े_घर_की_बेटी), from *प्रेम-द्वादशी* |
| `meditations-2.json` | Marcus Aurelius, *Thoughts*, Book II, tr. George Long (1862) | Project Gutenberg #15877 |

Line breaks, footnote marks, italics marks, the translator's footnotes and a few scanning errors were removed. Nothing else was changed.

`scripts/make_library.py` cut each work into parts. The ideas, and the question at the end of each part, were chosen ahead of time with
Claude, one part at a time: what a person would tell a friend, one thing per idea. They are in `scripts/ideas/`, and
`scripts/library_ideas.py` puts them here after the app's own checks: every quote is on its page, and no cue gives its answer away.
In every other book the Archivist chooses, while the reader reads. The one-line hooks were written for Cogni.
