"""Unicode text helpers shared by the verifier, leak check and Seal check."""

from __future__ import annotations

import re
import unicodedata

# Python's \w excludes Indic vowel signs, which would split words apart. Danda marks stay out.
_INDIC = "\u0900-\u0963\u0966-\u0DFF"
WORD = re.compile(rf"(?:[^\W_]|[{_INDIC}]|(?<=\w)'(?=\w))+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
                         "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
                         "\u00ad": "", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""})


def tidy(s: str) -> str:
    """Normalise for display: NFKC, hyphenated line breaks joined, one style of quotes, dashes and spaces."""
    s = re.sub(r"(\w)[-‐\u00ad]\s*\n\s*(\w)", r"\1\2", s)
    s = unicodedata.normalize("NFKC", s).translate(_QUOTES)
    return " ".join(s.split())


def fold(s: str) -> str:
    """Case-fold without changing length, so offsets in the result also index into the input."""
    return "".join(f if len(f := c.casefold()) == 1 else c for c in s)


def normalise(s: str) -> str:
    return fold(tidy(s))


def words(s: str) -> list[str]:
    return WORD.findall(s)


def script(s: str) -> str:
    """Name of the most common script among the letters, for example LATIN or DEVANAGARI."""
    counts: dict[str, int] = {}
    for c in s:
        if c.isalpha():
            name = unicodedata.name(c, "UNKNOWN").split()[0]
            counts[name] = counts.get(name, 0) + 1
    return max(counts, key=counts.__getitem__) if counts else "NONE"
