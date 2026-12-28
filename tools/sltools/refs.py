"""Extract article references from a parsed act.

Kinds of reference:
- explicit: "<list> člen… tega zakona" (or "tega zakonika"), where "tega zakona" may close a chain of
  several "<list> člen…" segments ("s 85. členom in tretjim odstavkom 89. člena
  tega zakona").
- parenthetical: "<list> člen…" inside a "( … )" group that names no law
  ("(151. in 152. člen)", "(prvi odstavek 86. člena)").
- external: "<list> člen… Zakona …" / "… zakona o …" (another act).
- relative: "prejšnji odstavek", "prejšnjega člena", … (counted only).

References to an article of "tega zakona" that are not read: numbers in words ("prvega člena", "peti
in tretji člen"), open ranges ("88. in nadaljnjih členov"), and lists that end in "tega člena tega
zakona" (KZ-1 Art. 14, ZKP Art. 154). A mention with no act named ("drugega odstavka 161. člena")
is read only inside parentheses.
"""
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

from sltools.parse import Article, quote_depth

_ORDINALS = ["prv", "drug", "tretj", "četrt", "pet", "šest", "sedm", "osm", "devet", "deset"]
# ordinal adjective in genitive/nominative/instrumental/locative: prvega, prvi, prvim, prvem
_ORD_WORD = rf"\b(?:{'|'.join(_ORDINALS)})(?:ega|em|im|i)\b"
_ORD_STEM = re.compile(rf"\b({'|'.join(_ORDINALS)})(?:ega|em|im|i)\b")
# "prvega odstavka", "prvega in tretjega odstavka", "tretjega do sedmega odstavka"
_ORD_PHRASE = rf"{_ORD_WORD}(?:(?:,\s*|\s+(?:in|ali|do|oziroma)\s+){_ORD_WORD})*\s+odstav\w*"
# Up to three letters after the number: "217.č", "70.da" (ZGD-1), "3.eaa" (ZKZ). A letter before
# it is part of the number: "a165.a" (ZKP) is not Art. 165.a (sltools.parse._HEADER).
_BEFORE = r"(?:(?<!\w)[a-hč](?=\d))?"
_NUM = rf"{_BEFORE}\d+\.(?:[a-zčšž]{{1,3}}(?!\w))?"
# Spellings accepted only right before "člen": "297. a člena", "37.b. člena",
# "110 člena", "4, člena", "6: člena", "544.. člena". Without the dot the noun is singular ("v 5
# členih" is "in 5 articles"). "7/a členu tega zakona" (ZDen Art. 3) is left out: it stands in a
# list of older acts and means an article of one of them.
_LAST_NUM = (rf"{_BEFORE}\d+(?:\.\s?[a-zčšž]\.?(?=\s*člen)|\.[a-zčšž]{{1,3}}\.(?=\s*člen)"
             r"|(?:\.\.|[,:])?(?=\s*[čČ]{1,2}len(?:a|u|om)?\b))")
_ITEM = rf"(?:{_ORD_PHRASE}\s+)?(?:{_LAST_NUM}|{_NUM})"
# separators inside one number list; "in iz" and "v povezavi z" occur in Arts. 189 and 13
_SEP = r"(?:,\s*(?:(?:in|ali|oziroma)\s+)?|\s+(?:in|ali|do|oziroma)\s+)(?:(?:iz|v povezavi z)\s+)?"
# "43.členom", "29. Člena", "53. čČlenu" (sic)
_SEG = re.compile(rf"(?P<list>{_ITEM}(?:{_SEP}{_ITEM})*)\s*(?:člen|Člen|čČlen)\w*")
# text allowed between two segments of one chain closed by "tega zakona"
_GAP = re.compile(r"(?:,\s*|\s+(?:in|ali|ter|oziroma)\s+)(?:(?:v skladu (?:s|z)|v primerih iz|iz|s|z|po)\s+)?")
# "tega zakona"; OZ is a zakonik: "tega zakonika". Typos: "tega zakon", "tega zakone" (ZTFI-1),
# "114. člena, tega zakona" (SZ)
_TEGA_ZAKONA = re.compile(r",?\s+tega zakon(?:a|ika|e)?\b")
_EXTERNAL = re.compile(r"\s+(?:Zakona\b|zakona o\b)[^,;()]*")
_PAREN = re.compile(r"\([^()]*\)")
# an act's abbreviation ("ZBan-3", "OZ", "KZ-1") or name right after "… člen…"
_ACT_NAME = re.compile(r"\s+(?:[A-ZČŠŽ][A-Za-zČŠŽčšž]*[A-ZČŠŽ][\w-]*|[Zz]akon\w*|Uredb\w*|Direktiv\w*)\b")
_RELATIVE = re.compile(r"\b[Pp]rejšnj\w+ (?:odstav\w*|člen\w*)")

_NUM_TOKEN = re.compile(rf"(?P<num>{_BEFORE}\d+)(?:\.(?P<tight>[a-zčšž]{{1,3}})(?!\w)"
                        r"|\.\s(?P<apart>[a-zčšž])(?=\.?\s*(?:$|[čČ])))?")
_ITEM_RE = re.compile(rf"(?:(?P<ord>{_ORD_PHRASE})\s+)?"
                      rf"(?P<num>{_BEFORE}\d+(?:\.[a-zčšž]{{1,3}}(?!\w)|\.\s[a-zčšž](?=\.?$)|\.)?)")


@dataclass
class PyRef:
    citing: str
    citing_par: int | None
    cited: str
    cited_par: int | None
    kind: Literal["explicit", "parenthetical"]
    quote: str


def parse_number_list(s: str) -> list[str]:
    """Article ids in a list such as "126. do 130., 133. do 135. in 137."."""
    out: list[str] = []
    prev, end = "", 0
    for m in _NUM_TOKEN.finditer(s):
        art = _token_id(m)
        if prev and re.fullmatch(r"[.,:]*\s*do\s+", s[end:m.start()]):
            if not (prev.isdigit() and art.isdigit()):
                raise ValueError(f"range over lettered article: {s!r}")
            out.extend(str(n) for n in range(int(prev) + 1, int(art) + 1))
        else:
            out.append(art)
        prev, end = art, m.end()
    return out


def _token_id(m: re.Match) -> str:
    """The article id of a number, in one spelling: "297. a" and "297.a" give "297.a"."""
    letters = m["tight"] or m["apart"]
    return m["num"] + (f".{letters}" if letters else "")


def named_articles(words: str) -> set[str]:
    """Articles that `words` name by number: the ends of a range, not what lies between them."""
    return {_token_id(m) for m in _NUM_TOKEN.finditer(words)}


def _ord_par(phrase: str | None) -> int | None:
    """Paragraph number of an ordinal phrase naming exactly one paragraph."""
    if not phrase:
        return None
    stems = _ORD_STEM.findall(phrase)
    return _ORDINALS.index(stems[0]) + 1 if len(stems) == 1 else None


def _texts(a: Article) -> Iterator[tuple[int | None, str]]:
    """Text of each paragraph, item and trailing sentence, with quoted text removed.

    Text between »…« (blanked with "#") is new wording for another act (ZPOmK-2 Art. 143 amends the Zakon o
    kmetijstvu), so its "tega zakona" is that act's; a quote may run over several elements."""
    depth = 0
    for p in a.paragraphs:
        for t in [p.text, *p.items, *p.trailing]:
            out, depth = _unquoted(t, depth)
            yield p.num, out


def _unquoted(text: str, depth: int) -> tuple[str, int]:
    """Blank out »…« with "#" (same length, so no match can join text around a quote).
    Quotes nest, so `depth` counts open ones; what carries over to the next text follows
    `quote_depth` (only a text that starts with » leaves a quote open)."""
    out = []
    d = depth
    for ch in text:
        if ch == "»":
            d += 1
        out.append("#" if d > 0 else ch)
        if ch == "«":
            d = max(0, d - 1)
    return "".join(out), quote_depth(text, depth)


# An item that lists another document's article ("- 80.g člen (povečanje dodatka iz 80.e
# člena)", ZSPJS Art. 49.b): its parentheses describe that article, not this act.
_LISTED_ARTICLE = re.compile(r"^\s*[-–]?\s*\d+\.\s*(?:[a-zčšž]{1,2}\.?\s*)?člen\b(?!.*tega zakon)")


def _names_other_act(group: str) -> bool:
    """A "( … )" group whose last "člen…" is followed by more words names another act:
    "(75., 77.a in 77.b člen kazenskega zakonika)", "(… 805. členom OZ)", "(157. člen KZ-1)",
    "(… 11.a člena Uredbe 600/2014/EU)". An internal one ends right after it: "(151. in 152. člen)"."""
    segs = list(_SEG.finditer(group))
    if not segs:
        return False
    if group[segs[-1].end():].strip() != ")":
        return True
    # an act named after an earlier segment: "(… 336. člena ZBan-3 v zvezi s … 347. člena)"
    return any(_ACT_NAME.match(group, m.end()) for m in segs)


def _refs_in_text(citing: str, par: int | None, text: str,
                  order: list[str] | None = None) -> list[tuple[int, PyRef]]:
    found: list[tuple[int, PyRef]] = []
    groups = [g for g in _PAREN.finditer(text)
              if "člen" in g.group() and "tega zakon" not in g.group()
              and not re.search(r"Zakona|zakona o|Uradn\w* list", g.group())
              and not _names_other_act(g.group())
              and not _LISTED_ARTICLE.match(text)]

    def in_group(m: re.Match) -> re.Match | None:
        return next((g for g in groups if g.start() <= m.start() and m.end() <= g.end()), None)

    def add(m: re.Match, kind: str, quote: str) -> None:
        for cited, cited_par in _targets(m.group("list"), order):
            found.append((m.start(), PyRef(citing, par, cited, cited_par, kind, quote)))

    segs = list(_SEG.finditer(text))
    chain: list[re.Match] = []
    for i, m in enumerate(segs):
        g = in_group(m)
        if g:
            add(m, "parenthetical", g.group())
            chain = []
            continue
        chain.append(m)
        tz = _TEGA_ZAKONA.match(text, m.end())
        if tz:
            quote = text[chain[0].start():tz.end()]
            for c in chain:
                add(c, "explicit", quote)
            chain = []
        elif not (i + 1 < len(segs) and _GAP.fullmatch(text, m.end(), segs[i + 1].start())):
            chain = []
    return found


def _range_in_order(start: str, end: str, order: list[str] | None) -> list[str]:
    """Articles after start up to end. A range with a lettered end ("579. do 673.a",
    ZGD-1) follows the act's document order; a plain numeric range stays numeric."""
    if ("." in start or "." in end) and order and start in order and end in order:
        i, j = order.index(start), order.index(end)
        if i < j:
            return order[i + 1:j + 1]
    return parse_number_list(f"{start}. do {end}.")[1:]


def _targets(list_text: str, order: list[str] | None = None) -> list[tuple[str, int | None]]:
    """(cited, cited_par) for one segment. An ordinal paragraph phrase applies only to
    the number right after it, so a leading one sets cited_par on the first article only."""
    out: list[tuple[str, int | None]] = []
    pos = 0
    for m in _ITEM_RE.finditer(list_text):
        sep = list_text[pos:m.start()]
        num = m.group("num")
        par = _ord_par(m.group("ord"))
        if out and re.fullmatch(r"\s+do\s+", sep):
            for cited in _range_in_order(out[-1][0], parse_number_list(num)[0], order):
                out.append((cited, None))
        else:
            out.append((parse_number_list(num)[0], par))
        pos = m.end()
    return out


def extract_refs(act: list[Article]) -> list[PyRef]:
    """Explicit and parenthetical references, in document order, then by position in text."""
    refs: list[PyRef] = []
    order = [a.id for a in act]
    for a in act:
        for par, text in _texts(a):
            refs.extend(r for _, r in sorted(_refs_in_text(a.id, par, text, order), key=lambda x: x[0]))
    return refs


def extract_external(act: list[Article]) -> list[tuple[str, str]]:
    """(citing, quote) for references to articles of other acts."""
    out: list[tuple[str, str]] = []
    for a in act:
        for _, text in _texts(a):
            for m in _SEG.finditer(text):
                e = _EXTERNAL.match(text, m.end())
                if e:
                    out.append((a.id, text[m.start():e.end()].rstrip()))
    return out


def count_relative(act: list[Article]) -> int:
    """Number of "prejšnji odstavek" / "prejšnjega člena" style references."""
    return sum(len(_RELATIVE.findall(t)) for a in act for _, t in _texts(a))
