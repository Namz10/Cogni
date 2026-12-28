"""From a book's web page to parts of two or three minutes, without the introductions that give the story away."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser

PART_WORDS = 480
LONGEST_PARAGRAPH = 220
_VOID = frozenset({"br", "hr", "img", "meta", "link", "input", "col"})
_BLOCKS = frozenset({"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "li", "section", "dd", "dt"})
_SKIP_TAGS = frozenset({"style", "script", "table", "head", "figure", "figcaption", "sup"})
_SKIP_IDS = frozenset({"pg-header", "pg-footer", "pg-start-separator", "pg-end-separator"})
_SKIP_CLASSES = re.compile(r"\b(?:toc|pagenum|page-?no|page_number|footnotes?|fnanchor|caption|figcenter|figleft|figright|illus\w*|transnote|tnote|covernote|boilerplate|ws-noexport|reference|references|mw-editsection|noprint)\b", re.IGNORECASE)
_LINE = "\x0b"  # a line break the author meant, as in a poem

_FIRST_CHAPTER = re.compile(r"(?:^|· )\W*(?:(?:chapter|letter|book|part|stave|canto|act|volume)\W+(?:the\W+)?(?:i|1|one|first)\b|(?:the )?first (?:book|chapter|part)\b)", re.IGNORECASE)
_ABOUT_THE_BOOK = re.compile(r"\b(?:introduct\w*|preface|foreword|translator|editor'?s?|publisher|biograph\w*|contents|list of illustrations|illustrations|bibliograph\w*|glossary|index|footnotes?|endnotes|notes|"
                             r"appendix|transcriber\w*|advertisements?|acknowledge?ments?|dedication|by the same author|works by|errata|first lines|"
                             r"भूमिका|प्रस्तावना|अनुक्रम\w*|विषय-?सूची|परिचय|ভূমিকা|সূচীপত্র|সূচিপত্র|प्रकाशक\w*)", re.IGNORECASE)
_BEFORE_THE_FIRST = re.compile(r"\b(?:prologue|prelude|proem|overture|induction)\b", re.IGNORECASE)
_NOISE = re.compile(r"\[(?:Illustration[^\]]*|Pg \d+|\d+|[A-Za-z]|[*†‡]+)\]|\{\d+\}", re.IGNORECASE)
_LAST_WORDS = re.compile(r"^(?:the end\W*|finis\W*|end of (?:the )?project gutenberg.*|.*\b(?:printers?|press|publishers|cover art|transcriber\W?s? notes?)\b.*|\W*translated\b.*|\W*)$", re.IGNORECASE | re.DOTALL)
_SMALL = frozenset({"A", "AN", "AND", "AS", "AT", "BY", "FOR", "FROM", "IN", "OF", "ON", "OR", "THE", "TO", "WITH"})
_TITLE_PAGE = re.compile(r"^\W*(?:by\b|copyright\b|all rights reserved\b|translated\b|first published\b)", re.IGNORECASE)
_CONTENTS_LINE = re.compile(r"\b(?:chapter|stave|act|book|part|canto)\W+(?:[ivxlc]+|\d+)\b", re.IGNORECASE)
_NUMBERED = re.compile(r"^\W*(?:[IVXLC]+|\d+)(?:[.:)]|\s*[-–—])\s*\w")
_ROMAN = re.compile(r"^[IVXLC]+\W*$")


@dataclass(frozen=True)
class Part:
    chapter: str | None
    chapter_part: int
    chapter_parts: int
    pages: tuple[tuple[str, ...], tuple[str, ...]]

    @property
    def words(self) -> int:
        return size([*self.pages[0], *self.pages[1]])


class CannotCut(ValueError):
    pass


def count(text: str) -> int:
    return len(text.split())


def size(paragraphs: list[str]) -> int:
    return sum(map(count, paragraphs))


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[str, bool]] = []
        self.blocks: list[tuple[bool, str]] = []  # (is a heading, text)
        self.now: list[str] = []
        self.heading = False
        self.over = False  # past the end of the book, where a mirror may add words of its own
        self.left_out = 0  # words skipped, apart from Gutenberg's own header and footer

    def _skipping(self) -> bool:
        return self.over or any(skip for _, skip in self.open)

    def _flush(self) -> None:
        lines = [" ".join(line.split()) for line in "".join(self.now).split(_LINE)]
        if text := "\n".join(line for line in lines if line):
            self.blocks.append((self.heading, text))
        self.now, self.heading = [], False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag == "br":
            self.now.append(_LINE)
        elif tag == "img" and len(a.get("alt", "")) == 1 and not self._skipping():
            self.now.append(a["alt"])  # a decorated first letter
        if tag in _VOID:
            return
        if a.get("id") in ("pg-end-separator", "pg-footer"):
            self._flush()
            self.over = True
        named = f"{a.get('class', '')} {a.get('id', '')}"
        skip = tag in _SKIP_TAGS or a.get("id") in _SKIP_IDS or (tag not in ("body", "html") and bool(_SKIP_CLASSES.search(named)))
        if tag in _BLOCKS and not self._skipping():
            self._flush()
            self.heading = tag[0] == "h" and not skip
        self.open.append((tag, skip))

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID:
            return
        if tag in _BLOCKS and not self._skipping():
            self._flush()
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                del self.open[i:]
                break

    def handle_data(self, data: str) -> None:
        if not self._skipping():
            self.now.append(data)
        elif not any(t in ("style", "script", "head") for t, _ in self.open) and any(t == "table" for t, _ in self.open):
            self.left_out += count(data)


def chapters(html: str) -> list[tuple[str, list[str]]]:
    """The book's own words as (heading, paragraphs), without introductions, contents, notes and advertisements."""
    reader = _Reader()
    reader.feed(html)
    reader.close()
    reader._flush()
    found: list[tuple[str, list[str]]] = [("", [])]
    for heading, raw in reader.blocks:
        text = _NOISE.sub("", raw).strip()
        if not text:
            continue
        if not heading:
            found[-1][1].append(text)
        elif size(found[-1][1]) >= 40:
            found.append((" ".join(text.split()), []))
        else:  # a title page, or "Part One" just above "Chapter One": one heading. A stray line under it stays with the text
            found[-1] = (" · ".join(h for h in (found[-1][0], " ".join(text.split())) if h), found[-1][1])
    everything = sum(size(p) for _, p in found)
    if reader.left_out > everything / 3:
        raise CannotCut("too much of the text is in tables")
    first = next((i for i, (h, _) in enumerate(found) if _FIRST_CHAPTER.search(h)), 0)
    if sum(size(p) for _, p in found[:first]) > everything * 0.3:
        first = 0  # stories before the first numbered chapter, not an introduction
    numbered = sum(bool(_NUMBERED.match(h.split(" · ")[-1])) for h, _ in found) >= 3  # then "I. Introduction" is a chapter
    kept, after_about = [], False
    for i, (heading, paragraphs) in enumerate(found):
        # Text belongs to the last heading above it. "Contents · A Scandal in Bohemia · I." is a story, "Introduction · I." is not.
        named = [h for h in heading.split(" · ") if not _ROMAN.match(h) and not re.match(r"\W*(?:by|translated)\b", h, re.IGNORECASE)]
        about = bool(named) and bool(_ABOUT_THE_BOOK.search(named[-1])) and not (re.match(r"\W*(?:chapter|letter|book|part)\b", named[-1], re.IGNORECASE)
                                                                                or numbered and _NUMBERED.match(named[-1]))
        opening = paragraphs[0] if paragraphs else ""
        about = about or (count(opening) <= 4 and bool(_ABOUT_THE_BOOK.search(opening)) and i < max(first, 1) + 1 and not _FIRST_CHAPTER.search(heading))
        about = about or (after_about and not named and bool(_ROMAN.match(heading)) and heading.strip(" .") != "I")  # parts II and III of an introduction
        after_about = about
        while paragraphs and count(paragraphs[0]) <= 60 and _TITLE_PAGE.match(paragraphs[0]):
            paragraphs = paragraphs[1:]
        if about or (i < first and not _BEFORE_THE_FIRST.search(heading)):
            continue
        kept.append((heading, paragraphs))
    while kept:
        while kept[-1][1] and count(kept[-1][1][-1]) <= 20 and _LAST_WORDS.match(kept[-1][1][-1]):
            kept[-1][1].pop()
        if kept[-1][1]:
            break
        kept.pop()
    kept = [(h, p) for h, p in kept if p]
    usual = sum(size(p) for _, p in kept) / max(1, len(kept))
    while len(kept) > 1 and size(kept[0][1]) < min(80, usual / 5) and not _BEFORE_THE_FIRST.search(kept[0][0]):
        kept.pop(0)  # a year, a list of the author's other books
    while kept and len(kept[0][1]) > 1 and (_is_front_matter(kept[0][1][0]) or _TITLE_PAGE.match(kept[0][1][0]) and count(kept[0][1][0]) <= 60):
        kept[0][1].pop(0)
    return kept


def _is_front_matter(paragraph: str) -> bool:
    """A subtitle in capitals, a contents list, or an editor's note above the first line of the book."""
    return (paragraph.isupper() and count(paragraph) <= 12) or len(_CONTENTS_LINE.findall(paragraph)) >= 3 or bool(re.match(r"\[(?:redactor|transcriber|editor)", paragraph, re.IGNORECASE))


def label(heading: str) -> str | None:
    """A chapter's name as a reader would write it: the last of its headings, not in capitals."""
    parts = [h for h in heading.split(" · ") if h.strip(" .")]
    if not parts:
        return None
    name = parts[-1]
    if _ROMAN.match(name) and len(parts) > 1 and not re.match(r"(?:by|translated)\b", parts[-2], re.IGNORECASE) and len(parts[-2]) < 60:
        name = f"{parts[-2]}, {name}"
    name = name.strip(" .")
    if name.isupper():
        said = name.split()
        name = " ".join(w if _ROMAN.match(w) else w.lower() if i and w in _SMALL and said[i - 1][-1] not in ".:" else w.capitalize() for i, w in enumerate(said))
    return name if len(name) <= 90 else name[:88].rsplit(" ", 1)[0] + "…"


def split_long(paragraph: str, limit: int = LONGEST_PARAGRAPH) -> list[str]:
    if count(paragraph) <= limit:
        return [paragraph]
    out, now = [], ""
    for sentence in re.split(r"(?<=[.!?।॥”])\s+(?=\S)", paragraph):
        if now and count(now) + count(sentence) > limit:
            out.append(now)
            now = sentence
        else:
            now = f"{now} {sentence}".strip()
    return [*out, now]


def _even(paragraphs: list[str], pieces: int) -> list[list[str]]:
    """Cut at paragraph ends into pieces of about the same length."""
    each, out, done = size(paragraphs) / pieces, [[]], 0  # type: ignore[var-annotated]
    for p in paragraphs:
        n = count(p)
        if out[-1] and len(out) < pieces and done + n / 2 > each * len(out):
            out.append([])
        out[-1].append(p)
        done += n
    return out


def _two_pages(paragraphs: list[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if len(paragraphs) == 1:
        paragraphs = split_long(paragraphs[0], max(1, count(paragraphs[0]) // 2 + 5))
    if len(paragraphs) == 1:  # one long sentence
        w = paragraphs[0].split()
        paragraphs = [" ".join(w[:len(w) // 2]), " ".join(w[len(w) // 2:])]
    cut = min(range(1, len(paragraphs)), key=lambda i: abs(size(paragraphs[:i]) - size(paragraphs) / 2))
    return tuple(paragraphs[:cut]), tuple(paragraphs[cut:])


def cut(sections: list[tuple[str, list[str]]], part_words: int = PART_WORDS) -> list[Part]:
    """A part never crosses into the next chapter."""
    out = []
    for heading, whole in sections:
        paragraphs = [q for p in whole for q in split_long(p)]
        if size(paragraphs) < 2:
            continue
        groups = _even(paragraphs, max(1, round(size(paragraphs) / part_words)))
        out += [Part(label(heading), n, len(groups), _two_pages(g)) for n, g in enumerate(groups, 1)]
    return out
