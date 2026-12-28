"""Makes backend/app/catalogue/indian/: classics in Indian languages from Wikisource, already cut into parts.

They ship with Cogni because Wikisource slows down anyone who asks for a novel's forty chapters at once, and a reader shouldn't wait for that.
Only authors who died before 1966, whose work is free in India, and only books this script could read from the first chapter to the last.
Run it from the repository root, read the sample it prints for each book, and take out any line of BOOKS that reads badly.
"""

import asyncio
import gzip
import hashlib
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlencode

import httpx
from rapidfuzz import fuzz

sys.path.insert(0, "backend")
from app.domain.bookcut import PART_WORDS, chapters, count, cut, size  # noqa: E402
from app.domain.text import spoken_language  # noqa: E402
from app.domain.titles import plain  # noqa: E402
from app.services.fetcher import WHO  # noqa: E402

OUT = Path("backend/app/catalogue/indian")
KEPT = Path("scratch/ws")
# language, page, author, year of death, how people type it in Latin letters, story or absorb
BOOKS = [line.split(" | ") for line in """
hi | निर्मला | प्रेमचंद | 1936 | Nirmala = Premchand; Munshi Premchand | story
hi | गो-दान | प्रेमचंद | 1936 | Godaan; Godan; The Gift of a Cow = Premchand; Munshi Premchand | story
hi | सेवासदन | प्रेमचंद | 1936 | Sevasadan; Seva Sadan = Premchand; Munshi Premchand | story
hi | रंगभूमि | प्रेमचंद | 1936 | Rangbhoomi; Rangbhumi = Premchand; Munshi Premchand | story
hi | कायाकल्प | प्रेमचंद | 1936 | Kayakalp = Premchand; Munshi Premchand | story
hi | कामायनी | जयशंकर प्रसाद | 1937 | Kamayani = Jaishankar Prasad | story
hi | तितली | जयशंकर प्रसाद | 1937 | Titli = Jaishankar Prasad | story
hi | स्कंदगुप्त | जयशंकर प्रसाद | 1937 | Skandagupta; Skandgupt = Jaishankar Prasad | story
hi | चन्द्रगुप्त मौर्य्य | जयशंकर प्रसाद | 1937 | Chandragupta; Chandragupta Maurya = Jaishankar Prasad | story
bn | আনন্দমঠ (১৮৮৩) | বঙ্কিমচন্দ্র চট্টোপাধ্যায় | 1894 | Anandamath; Anandamatha = Bankim Chandra Chattopadhyay; Bankim Chandra Chatterjee | story
bn | কপালকুণ্ডলা (বঙ্কিমচন্দ্র চট্টোপাধ্যায়, ১৮৭০) | বঙ্কিমচন্দ্র চট্টোপাধ্যায় | 1894 | Kapalkundala = Bankim Chandra Chattopadhyay; Bankim Chandra Chatterjee | story
bn | শ্রীকান্ত (প্রথম পর্ব) | শরৎচন্দ্র চট্টোপাধ্যায় | 1938 | Srikanta; Shrikanta = Sarat Chandra Chattopadhyay; Saratchandra Chatterjee | story
bn | দেবদাস (শরৎচন্দ্র চট্টোপাধ্যায়) | শরৎচন্দ্র চট্টোপাধ্যায় | 1938 | Devdas; Debdas = Sarat Chandra Chattopadhyay; Saratchandra Chatterjee | story
bn | পল্লী-সমাজ (শরৎচন্দ্র চট্টোপাধ্যায়, ১৯১৯) | শরৎচন্দ্র চট্টোপাধ্যায় | 1938 | Palli Samaj; Pallisamaj = Sarat Chandra Chattopadhyay; Saratchandra Chatterjee | story
bn | পথের দাবী (শরৎচন্দ্র চট্টোপাধ্যায়, ১৯৫৮) | শরৎচন্দ্র চট্টোপাধ্যায় | 1938 | Pather Dabi = Sarat Chandra Chattopadhyay; Saratchandra Chatterjee | story
bn | গোরা (রবীন্দ্রনাথ ঠাকুর) | রবীন্দ্রনাথ ঠাকুর | 1941 | Gora = Rabindranath Tagore | story
bn | শেষের কবিতা (রবীন্দ্রনাথ ঠাকুর, ১৯২৯) | রবীন্দ্রনাথ ঠাকুর | 1941 | Shesher Kabita; Sesher Kobita; The Last Poem = Rabindranath Tagore | story
bn | চাঁদের পাহাড় | বিভূতিভূষণ বন্দ্যোপাধ্যায় | 1950 | Chander Pahar; Mountain of the Moon = Bibhutibhushan Bandyopadhyay | story
ta | பாஞ்சாலி சபதம் | பாரதியார் | 1921 | Panchali Sabatham; Panchali Sapatham = Bharathiyar; Subramania Bharati | story
ta | பார்த்திபன் கனவு | கல்கி | 1954 | Parthiban Kanavu = Kalki; Kalki Krishnamurthy | story
ta | சிவகாமியின் சபதம் | கல்கி | 1954 | Sivagamiyin Sapatham = Kalki; Kalki Krishnamurthy | story
ta | பொன்னியின் செல்வன் | கல்கி | 1954 | Ponniyin Selvan = Kalki; Kalki Krishnamurthy | story
ta | அலை ஓசை | கல்கி | 1954 | Alai Osai = Kalki; Kalki Krishnamurthy | story
te | కన్యాశుల్కము | గురజాడ అప్పారావు | 1915 | Kanyasulkam; Kanyashulkam = Gurajada Apparao; Gurazada Apparao | story
te | రాజశేఖర చరిత్రము (ఎమెస్కో) | కందుకూరి వీరేశలింగం | 1919 | Rajasekhara Charitramu; Rajasekhara Charitra = Kandukuri Veeresalingam | story
gu | સત્યના પ્રયોગો અથવા આત્મકથા | ગાંધીજી | 1948 | Satya Na Prayogo; My Experiments with Truth; The Story of My Experiments with Truth = Mahatma Gandhi; M K Gandhi | absorb
gu | હિંદ સ્વરાજ | ગાંધીજી | 1948 | Hind Swaraj = Mahatma Gandhi; M K Gandhi | absorb
gu | વેવિશાળ | ઝવેરચંદ મેઘાણી | 1947 | Vevishal = Jhaverchand Meghani | story
gu | ભદ્રંભદ્ર | રમણભાઈ નીલકંઠ | 1928 | Bhadrambhadra = Ramanbhai Neelkanth | story
ml | ഇന്ദുലേഖ | ഒ. ചന്തുമേനോൻ | 1899 | Indulekha = O Chandu Menon | story
ml | മാർത്താണ്ഡവർമ്മ | സി.വി. രാമൻപിള്ള | 1922 | Marthandavarma; Marthanda Varma = C V Raman Pillai | story
pa | ਬਿਜੈ ਸਿੰਘ | ਭਾਈ ਵੀਰ ਸਿੰਘ | 1957 | Bijay Singh; Bijai Singh = Bhai Vir Singh | story
or | ଛମାଣ ଆଠଗୁଣ୍ଠ | ଫକୀରମୋହନ ସେନାପତି | 1918 | Chha Mana Atha Guntha; Six Acres and a Third = Fakir Mohan Senapati | story
mr | शेतकऱ्याचा असूड | जोतीराव फुले | 1890 | Shetkaryacha Asud; Shetkaryacha Asood; Cultivator's Whipcord = Jotirao Phule; Jyotiba Phule; Mahatma Phule | absorb
""".strip().splitlines()]


# Where the author's own text starts, or stops, when the page around it says more: (book, a paragraph's first words).
STARTS = {"চাঁদের পাহাড়": "শঙ্কর একেবারে"}
ENDS = {"कामायनी": "कामायनी:", "तितली": "राजपाल एण्ड", "শ্রীকান্ত (প্রথম পর্ব)": "গুরুদাস চট্টোপাধ্যায় এণ্ড"}
NOT_THE_STORY = re.compile(r"PREFACE|preface|प्रस्तावना|भूमिका|उपोद्घात|परिचय|निवेदन|ভূমিকা|বিজ্ঞাপন|উৎসর্গ|મુદ્રક|પ્રસ્તાવના|ઉપોદ્ઘાત|નિવેદન|અર્પણ|പീഠിക|അവതാരിക|മുഖവുര|പ്രസ്താവന|பதிப்புரை|முன்னுரை|முகவுரை|முடிவுரை|அளவீடுகள்|పీఠిక|తొలిపలుకు|ముందుమాట|ਭੂਮਿਕਾ|ਅੰਤਮ ਬਿਨਯ|ମୁଖବନ୍ଧ|ಮುನ್ನುಡಿ|सूची|সূচী")
ONLY = {"चन्द्रगुप्त मौर्य्य": "अंक"}  # the play, without the essays before it and the songs' notation after it
LEFT_OUT = {"હિંદ સ્વરાજ": {"સંદેશો", "હિંદ સ્વરાજ વિશે"}}
NOTICES = ("આ કૃતિ/પૃષ્ઠ",)  # the site's own notes to its volunteers
PAGE_BY_PAGE = {"शेतकऱ्याचा असूड"}  # one web page for each printed page, not for each chapter
LONG_WORDS = {"ta": 330, "te": 360, "kn": 360, "ml": 300}  # one word there often says what takes two or three in Hindi


def key(title: str) -> str:
    return hashlib.sha256(title.encode()).hexdigest()[:20]


async def get(client: httpx.AsyncClient, gate: asyncio.Semaphore, lang: str, title: str) -> str | None:
    kept = KEPT / f"{lang}-{key(title)}.html"
    if kept.exists():
        return kept.read_text(encoding="utf-8") or None
    async with gate:
        for wait in (2, 5, 10, 0):
            try:
                r = await client.get(wiki_url(lang, title))
            except httpx.HTTPError:
                r = None
            await asyncio.sleep(0.25)
            if r is not None and r.status_code in (200, 404):
                break
            await asyncio.sleep(int(r.headers.get("retry-after", wait)) if r is not None else wait)
    if r is None or r.status_code not in (200, 404):
        raise RuntimeError(f"Wikisource refused {title}: {r and r.status_code}")
    text = json.loads(r.text).get("parse", {}).get("text", "") if r.status_code == 200 else ""
    kept.write_text(text, encoding="utf-8")
    return text or None


def wiki_url(lang: str, title: str) -> str:
    return f"https://{lang}.wikisource.org/w/api.php?" + urlencode({"action": "parse", "format": "json", "formatversion": 2, "page": title, "prop": "text", "redirects": 1, "disableeditsection": 1})


def own_heading(paragraph: str, root: str, name: str) -> bool:
    """The book's or the chapter's name, printed again above the text."""
    if count(paragraph) > 9:
        return False
    said = plain(paragraph)
    return not re.search(r"[।.?!…,;:”\"'’—-]$", paragraph) or not re.search(r"\w", said) or re.fullmatch(r"[\d\s०-९০-৯૦-૯௦-௯]+", said) is not None or any(
        fuzz.ratio(said, plain(n)) >= 70 for n in (re.sub(r"\(.*", "", root), name, *name.split(" · ")))


def cleaned(paragraph: str) -> str:
    """Without invisible characters, private letters from scanning, and bits of wiki code. A bar typed for a danda becomes one."""
    text = re.sub("[\ufeff\u2060\ue000-\uf8ff]|</?\\w+>|</?poem>?|/?poem>|\\{+\\[?(?:gap|nop)\\s*\\}*|\\{\\{|\\}\\}", "", paragraph, flags=re.IGNORECASE)
    text = re.sub(r"(?<=\w)\s?>\s?", " ", text).replace("__", "—").strip()
    return re.sub(r"(?<=[\u0900-\u0aff])\s?\|(?=\s|$)", "।", text).replace("।।", "॥")


def wiki_sections(pages: list[tuple[str, str]], root: str) -> list[tuple[str, list[str]]]:
    """(title, web page) for each chapter as (chapter, paragraphs). The chapter's name comes from the page's own title."""
    out: list[tuple[str, list[str]]] = []
    for title, html in pages:
        name = title.removeprefix(root + "/").replace("/", " · ").strip() if title != root else ""
        if NOT_THE_STORY.search(name) or ONLY.get(root, "") not in name or name in LEFT_OUT.get(root, ()):
            continue
        html = re.sub(r'<div class="licen[sc]etpl".*', "", html, flags=re.DOTALL)
        paragraphs = [q for _, ps in chapters(f"<h2>{name or 'x'}</h2>{html}") for p in ps if re.search(r"\w", q := cleaned(p)) and not q.startswith(NOTICES)]
        if (start := STARTS.get(root)) and not out:
            paragraphs = paragraphs[next((i for i, p in enumerate(paragraphs) if p.startswith(start)), 0):]
        while len(paragraphs) > 1 and own_heading(paragraphs[0], root, name):
            paragraphs = paragraphs[1:]
        if end := ENDS.get(root):
            paragraphs = paragraphs[:next((i for i, p in enumerate(paragraphs) if p.startswith(end)), len(paragraphs))]
        only_a_list = title != root and size(paragraphs) < 200 and any(t.startswith(title + "/") for t, _ in pages)  # "Part One", above its chapters
        if paragraphs and not only_a_list and (size(paragraphs) >= 20 or root in PAGE_BY_PAGE):
            out.append((name, paragraphs))
    if root in PAGE_BY_PAGE:
        return [("", [p for _, ps in out for p in ps])]
    return out


def links(html: str, root: str) -> list[str]:
    """Pages under this book, in the order its contents list them."""
    seen: dict[str, None] = {}
    for href in re.findall(r'<a [^>]*href="/wiki/([^"#?]+)"', html):
        name = unescape(unquote(href)).replace("_", " ")
        if name.startswith(root + "/"):
            seen[name] = None
    return list(seen)


def following(html: str, root: str) -> str | None:
    """Where the page's own "next" arrow leads."""
    at = re.search(r'(?:id="headernext"|headertemplate-right|headertemplate-next)(.{0,900})', html, re.DOTALL)
    found = links(at[1], root) if at else []
    return found[0] if found else None


async def one(client: httpx.AsyncClient, gate: asyncio.Semaphore, row: list[str]) -> dict | None:
    lang, root, author, died, latin, lens = row
    code = "od-IN" if lang == "or" else f"{lang}-IN"
    if int(died) >= 1966:
        return None
    first = await get(client, gate, lang, root)
    if first is None:
        print(f"-- {root}: no such page")
        return None
    chain, page = [], following(first, root)
    while page and page not in chain and len(chain) < 200:
        chain.append(page)
        page = following(await get(client, gate, lang, page) or "", root)
    pages = max((chain, links(first, root)), key=len) or [root]
    texts = await asyncio.gather(*(get(client, gate, lang, p) for p in pages))
    if missing := [p for p, t in zip(pages, texts, strict=True) if t is None]:
        print(f"-- {root}: {len(missing)} of {len(pages)} chapters are missing, like {missing[0]}")
        return None
    sections = wiki_sections([(p, t or "") for p, t in zip(pages, texts, strict=True)], root)
    parts = cut(sections, LONG_WORDS.get(lang, PART_WORDS))
    text = " ".join(p for _, ps in sections for p in ps)
    if len(text.split()) < 1500 or spoken_language(text, code) != code:
        print(f"-- {root}: only {len(text.split())} words")
        return None
    shortest = min(sections, key=lambda s: sum(map(len, s[1])))
    print(f"\n## {lang} {root}: {len(sections)} of {len(pages)} pages, {len(parts)} parts, {len(text.split())} words, shortest {shortest[0]!r} {sum(len(p.split()) for p in shortest[1])}"
          f"\n   chapters: {[h for h, _ in sections][:4]} … {[h for h, _ in sections][-2:]}\n   starts: {sections[0][1][0][:110]!r}\n   2nd: {sections[min(1, len(sections) - 1)][1][0][:90]!r}\n   ends: {sections[-1][1][-1][-110:]!r}\n   short lines: {sum(count(p) <= 3 for _, ps in sections for p in ps)} of {sum(len(ps) for _, ps in sections)}, English words {len(re.findall('[A-Za-z]{3,}', text))}", flush=True)
    titles, writers = ([n.strip() for n in side.split(";")] for side in latin.split("="))
    return {"slug": f"ws-{lang}-" + re.sub(r"[^a-z]+", "-", titles[0].lower()).strip("-"), "lang": code, "title": re.sub(r" \([^)]*(?:[০-৯]{4}|ঠাকুর|চট্টোপাধ্যায়|ఎమెస్కో)\)$", "", root), "author": author,
            "title_also": titles, "author_also": writers, "lens": lens, "source_url": f"https://{lang}.wikisource.org/wiki/{root.replace(' ', '_')}",
            "parts": [{"chapter": p.chapter, "chapter_part": p.chapter_part, "chapter_parts": p.chapter_parts, "pages": p.pages} for p in parts]}


async def main(only: str) -> None:
    KEPT.mkdir(parents=True, exist_ok=True)
    gate = asyncio.Semaphore(2)
    async with httpx.AsyncClient(headers=WHO, timeout=20) as client:
        found = await asyncio.gather(*(one(client, gate, r) for r in BOOKS if r[0].startswith(only)), return_exceptions=True)
    for e in found:
        if isinstance(e, BaseException):
            print("!!", repr(e)[:200])
    books = list({b["slug"]: b for b in found if isinstance(b, dict)}.values())
    if not only and not any(isinstance(e, BaseException) for e in found):
        OUT.mkdir(exist_ok=True)
        for b in books:
            (OUT / f"{b['slug']}.json.gz").write_bytes(gzip.compress(json.dumps(b, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0))
        index = [{k: b[k] for k in ("slug", "lang", "title", "author", "title_also", "author_also")} for b in books]
        (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"\n{len(books)} books")


sys.stdout.reconfigure(encoding="utf-8")
asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else ""))
