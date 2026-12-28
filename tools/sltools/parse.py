"""Parse the PIS JSON of an act into an article tree."""
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from sltools.normalize import normalize

# "94. člen", "217.č člen", "70.da člen" (ZGD-1), optionally followed by "(title)" or a status.
# A letter before the number is a separate article, inserted next to that one: mostly before it
# ("a11. člen", then "11. člen", ZZVN), in four cases after it (ZIZ: 42.b, a42.b, 42.c). Spellings
# that vary: "25. a člen" (ZLPP), "5a. člen" (ZPOPSR), "a 48.a člen" (ZZad), no dot ("244 člen",
# ZPlaSSIED NPB 3), and a bare "35. člena", a typo (ZAgrS NPB 2). Quoted wording ("»48.a člen")
# does not match.
_HEADER = re.compile(
    r"^(?:(?P<before>[a-zčšž])\s?)?(?P<num>\d+)"
    r"(?:\.\s?(?P<letters>[a-zčšž]{1,3})\.?|(?P<tight>[a-zčšž]{1,2})\.|\.)?"
    r"\s*člen(?:a(?=\s*$))?\b\s*(?P<rest>.*)$")
# a header run into the article's first paragraph in one odstavek element: "14. člen Sodnik …"
# (ZSS NPB 26), "7 člen Revizijski organ …" (ZZPLP); taken only for the next article number
_MERGED_HEADER = re.compile(r"^(\d+)\.?\s*člen\s+(?=[A-ZČŠŽ])(.*)$")
# an amending instruction: the next element is the new wording, quoted even if PIS left out the »
_GLASI = re.compile(r"tako,? da se glasi:?$")
# Status markers: "(prenehal veljati)", repealed by a later act; "(črtan)", struck by an amending
# act; "(razveljavljen)", annulled (Ustavno sodišče). PIS also writes "(črta)" (ZDavP-2 Art. 150)
# and "(prenehal veljati" (ZS Art. 23). "(delno prenehal veljati)" is not one: the rest is in
# force; nor is "(črtano)", which marks a chapter (poglavje).
_MARK = re.compile(r"\((?:(?P<repealed>prenehal veljati)|(?P<struck>črtan?)|(?P<annulled>razveljavljen))\)?\.?")
# PIS element kinds of headings that can hold a mistagged article header, and nothing else:
# npb (ZDVP NPB 3, "6. člen"), oddelek (ZPPOLS, "25.e člen")
_HEADING_KINDS = ("npb", "del", "poglavje", "oddelek", "pododdelek", "odsek")
_ITEM_KINDS = ("alinea_za_odstavkom", "alinea", "stevilcna_tocka", "crkovna_tocka")
# Text that continues the current paragraph: `napaka` (see data/README.md), tables, annexes,
# `rocni_vnos` (hand-entered text) and `opombe` (in ZBan-4, paragraph text).
_TRAILING_KINDS = ("napaka", "tabela", "rocni_vnos", "opombe", "priloga")


def _is_item(kind: str) -> bool:
    """Indents and points at any level: alinea_za_crkovno_tocko, crkovna_tocka_za_odstavkom, …"""
    return kind in _ITEM_KINDS or kind.startswith("alinea") or "tocka" in kind
_PARA_NUM = re.compile(r"^\((\d+)\)\s*")


@dataclass
class Paragraph:
    num: int | None
    text: str
    items: list[str] = field(default_factory=list)
    trailing: list[str] = field(default_factory=list)


@dataclass
class Article:
    id: str
    title: str
    status: Literal["in_force", "repealed", "struck", "annulled"]
    chapter: str
    paragraphs: list[Paragraph] = field(default_factory=list)


def split_header(text: str) -> tuple[str, str] | None:
    """(article id, rest of the line) of an article header, None for any other text. The id has one
    spelling whatever the source's: "25. a člen" and "25.a člen" give "25.a"."""
    m = _HEADER.match(text)
    if not m:
        return None
    letters = m["letters"] or m["tight"]
    return (m["before"] or "") + m["num"] + (f".{letters}" if letters else ""), m["rest"]


def article_number(art_id: str) -> int:
    """The number in an article id: 25 for "25.a", 11 for "a11"."""
    return int(re.search(r"\d+", art_id).group())


def status_of(texts: list[str]) -> str | None:
    """The status that `texts` give when every one is a status marker, else None. Different
    markers together (ZJF Art. 9.b, struck and repealed paragraphs): the most frequent, the first
    on a tie."""
    marks = [_MARK.fullmatch(t) for t in texts]
    if not marks or not all(marks):
        return None
    return Counter(m.lastgroup for m in marks).most_common(1)[0][0]


def load_elements(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["data"]


def quote_depth(text: str, depth: int) -> int:
    """Open »…« quotes after `text`, given `depth` open before it. Quotes nest
    (»… »upravni spor« …«). A quote carries over to the next element only if this element
    starts one (an amending article's new wording, a quoted note); an unclosed » inside a
    sentence (ZTuj-2 Art. 31) stays local to its element."""
    start = depth
    for ch in text:
        if ch == "»":
            depth += 1
        elif ch == "«":
            depth = max(0, depth - 1)
    if depth > start and not text.lstrip().startswith("»"):
        return start
    return depth


_STUB = re.compile(r"^(\d+)\.\s*člen\s*\((?:prenehal veljati|črtan|razveljavljen)\)$")
_PLAIN = re.compile(r"^(\d+)\.\s*člen\b")


def misplaced_stubs(elements: list[dict]) -> list[dict]:
    """Status-only headers ("34. člen (prenehal veljati)") that PIS put out of sequence, moved to
    their number's place. ZVRS NPB 19 gives "34.–37. člen (prenehal veljati)" between Arts. 28 and
    29, while Art. 34 also stands in place with its text. A stub whose number another article
    holds is dropped; the others go after the last article numbered below them. A stub is out of
    sequence when its number is above the next article's, which is above the previous one's."""
    nums = [(i, int(m.group(1)), bool(_STUB.match(t)))
            for i, e in enumerate(elements) if e["struktura"] == "clen"
            for t in [normalize(e["vsebina"])] if (m := _PLAIN.match(t))]
    moved: list[tuple[int, int]] = []  # (element index, number)
    for k, (i, n, stub) in enumerate(nums):
        if not stub:
            continue
        prev = next((x[1] for x in reversed(nums[:k]) if not x[2]), None)
        nxt = next((x[1] for x in nums[k + 1:] if not x[2]), None)
        if prev is not None and nxt is not None and prev < nxt < n:
            moved.append((i, n))
    if not moved:
        return elements
    gone = {i for i, _ in moved}
    held = {n for i, n, stub in nums if not stub}
    out = [e for i, e in enumerate(elements) if i not in gone]
    for i, n in sorted(moved, key=lambda x: x[1]):
        if n in held:
            continue
        # after the article numbered just below n: before the next header numbered above it
        at = next((j for j, e in enumerate(out) if e["struktura"] == "clen"
                   and (m := _PLAIN.match(normalize(e["vsebina"]))) and int(m.group(1)) > n
                   and any(e2["struktura"] == "clen" and (m2 := _PLAIN.match(normalize(e2["vsebina"])))
                           and int(m2.group(1)) == n - 1 for e2 in out[:j])), len(out))
        out.insert(at, elements[i])
        held.add(n)
    return out


def _is_paren(text: str) -> bool:
    return text.startswith("(") and text.endswith(")")


def parse_act(elements: list[dict]) -> list[Article]:
    """Articles in document order.

    Title placement differs between acts: on the header line ("14. člen (…)"), in the next
    element (kind `clen`, `del` or `napaka`, in parentheses), or, in OZ, in a `clen`
    element without parentheses before the header. A status marker ("(prenehal veljati)",
    "(črtan)", "(razveljavljen)") in any title position, or right after the title, sets the
    status; so do paragraphs that are all status markers (ZVCP-1 Art. 32). Inside »…« (an
    article quoting new wording for another act) every element is kept as text of the
    current paragraph, so a quoted "177.a člen" is not taken for an article.

    For a ratification act only the act's own articles are parsed, not the treaty text
    (sltools.treaty). Status-only headers out of sequence are moved (misplaced_stubs).
    """
    from sltools.treaty import ratifying_part
    elements = misplaced_stubs(ratifying_part(elements))
    articles: list[Article] = []
    chapter = ""
    cur: Article | None = None
    para: Paragraph | None = None
    expect_title = False
    after_title = False  # the last element was the current article's own title
    pending_title = ""  # OZ: unbracketed title before the article header

    def current_para() -> Paragraph:
        # implicit paragraph for items / trailing text with no odstavek yet
        nonlocal para
        if para is None:
            para = Paragraph(None, "")
            cur.paragraphs.append(para)
        return para

    def set_title(a: Article, text: str, inline: bool = False) -> None:
        # a marker on its own line is also kept as the title (ZDR-1 Art. 181: "(črtan)"),
        # unless the article already has one (OZ Art. 184); a marker on the header line
        # is not (ZDR-1 Arts. 218–223)
        # "(prenehal veljati), (prenehal veljati)" (ZPlaP): two amendments, each with its marker
        if status := status_of(text.split(", ")):
            a.status = status
            if inline or a.title:
                return
        a.title = text

    # paragraphs after the act's title but before any header: Art. 1 if the first header is
    # "2. člen" (ZFZ NPB 6 has no "1. člen" line); otherwise dropped
    titled = False
    lead: Article | None = None
    depth = 0  # nesting depth of »…«: quoted text is kept as text, never a new article
    prev = ""  # the last non-empty element's text
    opener = ""  # the kind of element that opened the current quote
    for el in elements:
        kind = el["struktura"]
        text = normalize(el["vsebina"])
        head = split_header(text)
        if kind in _HEADING_KINDS and articles and head and not head[1]:
            kind = "clen"
        # a quote opened by a paragraph (new wording of a paragraph) and left unclosed (PIS left
        # out the «) ends at the act's own next article: a plain "N. člen" with no », N one more
        # than the last article (ZIUOPDVE NPB 5, element 138). Quotes in the notes open with a
        # chapter or article header and are not ended this way.
        if (depth > 0 and kind == "clen" and opener == "odstavek" and head and head[0].isdigit()
                and articles and articles[-1].id.isdigit() and int(head[0]) == int(articles[-1].id) + 1):
            depth = 0
        was_quoted = depth > 0
        # "spreminja 66. člen zakona tako, da se glasi:" then "66. člen" with no » (ZZLPPO NPB 5)
        forced = depth == 0 and kind == "clen" and bool(_GLASI.search(prev)) and head is not None
        depth = quote_depth("»" + text if forced else text, depth)
        if depth > 0 and not was_quoted:
            opener = kind
        prev = text or prev
        # an article header never opens a quote, even with »…« in its inline title (ZPotK-3 Art. 38)
        opens_quote = forced or ("»" in text and kind != "odstavek" and kind not in _TRAILING_KINDS
                                 and not _is_item(kind) and not (kind == "clen" and head))
        if cur is not None and (was_quoted or opens_quote):
            if text:
                expect_title = after_title = False
                current_para().trailing.append(text)
            continue
        titled_before, after_title = after_title, after_title and not text
        if kind == "poglavje":
            chapter = text
        elif kind == "clen":
            if head:
                art_id, rest = head
                if not articles and lead is not None and art_id == "2":
                    articles.append(lead)
                lead = None
                cur = Article(art_id, "", "in_force", chapter)
                articles.append(cur)
                para = None
                if rest:
                    set_title(cur, rest, inline=True)
                    expect_title = False
                else:
                    expect_title = True
                if pending_title and not cur.title:
                    cur.title = pending_title
                pending_title = ""
            elif not _is_paren(text):
                pending_title = text
                expect_title = False
            elif cur is not None and expect_title:
                set_title(cur, text)
                expect_title, after_title = False, True
            elif cur is not None and titled_before and (status := status_of([text])):
                # "380. člen", "(odkup …)", "(črtan)": the title kept, then the status (ZISDU-3)
                cur.status = status
        elif cur is None:
            if kind in ("naslov", "npb"):
                titled = True
            elif kind == "odstavek" and titled and not articles:
                if lead is None:
                    lead = Article("1", "", "in_force", chapter)
                m = _PARA_NUM.match(text)
                lead.paragraphs.append(Paragraph(int(m.group(1)) if m else None, text[m.end():] if m else text))
            continue
        elif kind in ("del", "napaka") and expect_title and _is_paren(text):
            set_title(cur, text)
            expect_title, after_title = False, True
        elif kind == "odstavek":
            expect_title = False
            mh = _MERGED_HEADER.match(text)
            if mh and articles and int(mh.group(1)) == article_number(articles[-1].id) + 1:
                cur = Article(mh.group(1), "", "in_force", chapter)
                articles.append(cur)
                text = mh.group(2)
            m = _PARA_NUM.match(text)
            num = int(m.group(1)) if m else None
            para = Paragraph(num, text[m.end():] if m else text)
            cur.paragraphs.append(para)
        elif _is_item(kind):
            expect_title = False
            current_para().items.append(text)
        elif kind in _TRAILING_KINDS and text:
            expect_title = False
            current_para().trailing.append(text)
    for a in articles:
        if a.status == "in_force":
            texts = [t for p in a.paragraphs for t in [p.text, *p.items, *p.trailing] if t]
            a.status = status_of(texts) or "in_force"
    return articles
