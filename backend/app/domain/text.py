"""Unicode text helpers shared by the verifier, leak check and Seal check."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
import unicodedata

from rapidfuzz import fuzz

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


def find_span(copy: str, text: str) -> str | None:
    """The words of `text` that a model copied, forgiving small slips. None if they aren't there."""
    text, wanted = tidy(text), normalise(copy)
    if len(words(wanted)) < 2:
        return None
    hit = fuzz.partial_ratio_alignment(wanted, fold(text), score_cutoff=90)
    inside = [m for m in WORD.finditer(text) if hit and m.end() > hit.dest_start + 1 and m.start() < hit.dest_end - 1] if len(wanted) <= len(text) + 5 else []
    return text[inside[0].start():inside[-1].end()] if inside else None


def longest_run(copy: str, text: str) -> str:
    """The longest stretch of `text` whose words also stand in a row in `copy`."""
    text = tidy(text)
    spans = [m for m in WORD.finditer(text)]
    a, b = words(normalise(copy)), [normalise(m[0]) for m in spans]
    hit = SequenceMatcher(None, a, b, autojunk=False).find_longest_match()
    return text[spans[hit.b].start():spans[hit.b + hit.size - 1].end()] if hit.size else ""


_SCRIPT_LANGUAGE = {"LATIN": "en-IN", "DEVANAGARI": "hi-IN", "BENGALI": "bn-IN", "GUJARATI": "gu-IN", "GURMUKHI": "pa-IN", "KANNADA": "kn-IN",
                    "MALAYALAM": "ml-IN", "ORIYA": "od-IN", "TAMIL": "ta-IN", "TELUGU": "te-IN"}


LANGUAGES = {"en-IN": "English", "hi-IN": "Hindi", "bn-IN": "Bengali", "gu-IN": "Gujarati", "kn-IN": "Kannada", "ml-IN": "Malayalam", "mr-IN": "Marathi", "od-IN": "Odia",
             "pa-IN": "Punjabi", "ta-IN": "Tamil", "te-IN": "Telugu"}


def spoken_language(s: str, preferred: str) -> str:
    """The language to read text aloud in. Hindi and Marathi share a script, so the reader's choice settles that."""
    found = _SCRIPT_LANGUAGE.get(script(s), preferred)
    return "mr-IN" if found == "hi-IN" and preferred == "mr-IN" else found


# Hindi typed in English letters. Two of these settle it, because a name or an English word can look like one.
_HINGLISH = re.compile(r"\b(?:hai|hain|hoon|hun|hu|mujhe|mera|meri|mere|mein|mai|nahi|nahin|kya|kyu|kyun|kyon|kaun|kaise|kab|kabhi|kahan|aur|bahut|lagta|lagti|kisi|koi|karna|karta|karti|chahta|chahti"
                       r"|zindagi|jeena|jina|marna|raha|rahi|gaya|gayi|hota|hoti|hoga|hogi|tha|thi|ka|ki|ko|se|ne|toh|bhi|yeh|woh|wo|kuch|sab|matlab|batao)\b", re.IGNORECASE)


def is_hinglish(s: str) -> bool:
    return script(s) == "LATIN" and len(_HINGLISH.findall(s)) > 1


def script(s: str) -> str:
    """Name of the most common script among the letters, for example LATIN or DEVANAGARI."""
    counts: dict[str, int] = {}
    for c in s:
        if c.isalpha():
            name = unicodedata.name(c, "UNKNOWN").split()[0]
            counts[name] = counts.get(name, 0) + 1
    return max(counts, key=counts.__getitem__) if counts else "NONE"
