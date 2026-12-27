"""References in the Slovenian text of an EU act.

EU Slovenian puts the noun first and the numbers after it: "člen 4(2)", "točka (f) člena 6(1)",
"odstavek 1", "členi 4 do 7". (Slovenian acts write "prvi odstavek 31. člena"; see `refs.py`.)

Internal references, one per cited unit, lists and ranges expanded:
- absolute: the article is named ("točke (a) člena 15(1)");
- relative: only a paragraph, point or subparagraph, so of the citing article ("odstavek 1");
- self: "tega člena", "ta odstavek".
Also "poglavje II". An article followed by the name of another act ("člena 5(2) Direktive
2014/67/EU") is a reference to that act, listed with its CELEX number, and so is each mention of
another act. Footnotes are not read: they repeat the full title of an act named in the text.

`Found.leftover` lists every "člen", "odstavek", "pododstavek", "točka" and "poglavje" that no
reference covers, so that a missed reference shows up.
"""
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from sltools.formex import EuArticle, EuDoc, Path_, Unit


@dataclass(frozen=True)
class Place:
    kind: str  # "citation", "recital" or "article"
    id: str  # number of the citation or recital, or the article
    path: Path_ = ()


@dataclass(frozen=True)
class IntRef:
    citing: str
    src: Path_
    cited: str
    path: Path_
    form: str  # "absolute", "relative" or "self"
    quote: str


@dataclass(frozen=True)
class ChapterRef:
    citing: str
    src: Path_
    cited: str  # "II"
    quote: str


@dataclass(frozen=True)
class OtherRef:
    place: Place
    celex: str  # "" if the act is named only by a phrase such as "navedene direktive"
    article: str  # "" if the act is cited as a whole
    path: Path_
    quote: str


@dataclass
class Found:
    internal: list[IntRef] = field(default_factory=list)
    chapters: list[ChapterRef] = field(default_factory=list)
    other: list[OtherRef] = field(default_factory=list)
    leftover: list[tuple[Place, str]] = field(default_factory=list)


_LAB = r"\((?:\d+|[a-zčšž]{1,5})\)"
_LABS = rf"(?:{_LAB})+"
_CONN = r"(?:,\s*(?:(?:in|ali|ter|oziroma)\s+)?|\s+(?:in|ali|ter|oziroma|do)\s+)"
_NUM = r"\d+[a-z]?(?![\w/])"
_ITEM = rf"(?:{_NUM}(?:{_LABS})?|{_LABS})"
_LIST = rf"{_ITEM}(?:{_CONN}{_ITEM})*"
_PLAB = rf"(?:{_LABS}|{_NUM})"
_ORDINALS = ["prv", "drug", "tretj", "četrt", "pet", "šest", "sedm", "osm", "devet", "deset"]
_ORD = rf"(?:{'|'.join(_ORDINALS)})(?:ega|emu|em|im|i)"

_THIS = r"(?:[Tt](?:a|ega|emu|em|e|ej|o)\s+)"
_POINTS = re.compile(rf"[Tt]očk\w*\s+({_PLAB}(?:{_CONN}{_PLAB})*)")
_SUBS = re.compile(rf"((?i:{_ORD})(?:{_CONN}{_ORD})*)\s+(?:pod)?odstav\w+")
_PARS = re.compile(rf"[Oo]dstav\w*\s+({_LIST})")
_OF_ART = re.compile(rf"[Čč]len\w*\s+(\d+[a-z]?)(?![\w(/])|{_THIS}člen\w*")
_ARTS = re.compile(rf"[Čč]len\w*\s+({_LIST})")
_START = re.compile(rf"\b(?:[Tt]očk|[Oo]dstav|[Čč]len|(?i:{_ORD})\b)")
_SELF = re.compile(rf"\b{_THIS}(?P<unit>člen|odstav|pododstav|točk)\w*")
_CHAPTER = re.compile(rf"\b[Pp]oglavj\w*\s+(?P<list>[IVXLC]+(?:{_CONN}[IVXLC]+)*)\b")
_KEYWORD = re.compile(r"\b(?:[Čč]len|[Oo]dstav|[Pp]ododstav|[Tt]očk|[Pp]oglavj)\w*")

_BODY = (r"(?:\s+(?:Evropskega\s+parlamenta(?:\s+in\s+Sveta)?|Sveta|Komisije|Evropske\s+centralne\s+banke))?")
_ACTNO = (r"(?:\((?:EU|ES|EGS|SZVP|Euratom)(?:,\s*Euratom)?\)\s+)?(?:št\.\s+)?"
          r"\d{1,4}/\d{1,4}(?:/(?:EU|ES|EGS|SZVP|PNZ|Euratom))?(?!\d)")
_ACT = re.compile(rf"\b(?P<key>[Dd]irektiv|[Uu]redb|[Ss]klep|[Pp]riporočil)\w*{_BODY}\s+"
                  rf"(?P<nos>{_ACTNO}(?:{_CONN}{_ACTNO})*)")
_ACTNO_PARTS = re.compile(r"(?P<no>št\.\s+)?(?P<a>\d{1,4})/(?P<b>\d{1,4})")
_CELEX_KIND = {"direktiv": "L", "uredb": "R", "sklep": "D", "priporočil": "H"}
# Treaties and the Charter, in the consolidated version of 2016
_TREATIES = [
    (re.compile(r"\bPogodb\w*\s+o\s+delovanju\s+Evropske\s+unije|\bPDEU\b"), "12016E/TXT"),
    (re.compile(r"\bPogodb\w*\s+o\s+Evropski\s+uniji|\bPEU\b"), "12016M/TXT"),
    (re.compile(r"\bListin\w*(?:\s+Evropske\s+unije)?\s+o\s+temeljnih\s+pravicah|\bListin\w*"), "12016P/TXT"),
]
_THIS_ACT = re.compile(r"\s+(?:te|tej|to)\s+(?:direktiv|uredb)|\s+tega\s+sklepa")
_NAMED_ACT = re.compile(r"\s+(?:naveden\w+\s+)?(?:[Dd]irektiv|[Uu]redb|[Ss]klep|Konvencij|Protokol|Sporazum|Statut)\w*")
_CHAIN = re.compile(rf"{_CONN}|\s+v\s+(?:povezavi|zvezi)\s+(?:s|z)\s+")


def celex(key: str, number: str) -> str:
    """CELEX of an act from its Slovenian name. After "št." the year is second ("(EU) št. 1024/2012",
    "št. 1313/2013/EU"), otherwise first ("2014/67/EU", "(EU) 2017/159")."""
    m = _ACTNO_PARTS.search(number)
    year, n = (m["b"], m["a"]) if m["no"] else (m["a"], m["b"])
    if len(year) == 2:
        year = "19" + year
    return f"3{year}{_CELEX_KIND[key.lower()]}{int(n):04d}"


def _act_mentions(text: str) -> list[tuple[int, int, str]]:
    """(start, end, CELEX) of each other act named in the text."""
    out = []
    for m in _ACT.finditer(text):
        base = m.start("nos")
        for i, n in enumerate(re.finditer(_ACTNO, m["nos"])):
            out.append((m.start() if i == 0 else base + n.start(), base + n.end(), celex(m["key"], n.group())))
    for rx, c in _TREATIES:
        out += [(m.start(), m.end(), c) for m in rx.finditer(text)]
    return sorted(out)


# --- lists of labels -------------------------------------------------------------------------

def _labels(s: str) -> list[str]:
    return re.findall(r"\(([^()]+)\)", s)


def _num(s: str) -> str:
    m = re.match(r"\d+[a-z]?", s)
    return m.group() if m else ""


def _expand(text: str, item: str) -> list[tuple[tuple[str, ...], bool]]:
    """Items of a list as label tuples ("2(g) do (l)" gives ("2","g") and ("2","l")), each with
    whether "do" stands before it. An item without a number takes over the start of the one before."""
    out: list[tuple[tuple[str, ...], bool]] = []
    pos = 0
    for m in re.finditer(item, text):
        sep = text[pos:m.start()]
        num, labs = _num(m.group()), _labels(m.group())
        cur = ((num,) if num else ()) + tuple(labs)
        if not num and out:
            prev = out[-1][0]
            cur = prev[:max(len(prev) - len(cur), 0)] + cur if len(prev) >= len(cur) else cur
        out.append((cur, bool(re.search(r"\bdo\s", sep))))
        pos = m.end()
    return out


class _Act:
    """Order of articles and units, to expand ranges as the act prints them."""

    def __init__(self, doc: EuDoc) -> None:
        self.arts = {a.id: a for a in doc.articles}
        self.order = [a.id for a in doc.articles]

    def siblings(self, art: str, path: Path_) -> list[Path_]:
        """Addresses of the units next to `path`, in order; subparagraphs in between are left out."""
        a = self.arts.get(art)
        if a is None:
            return []
        return [short(addr) for _, addr, _ in a.walk()
                if len(short(addr)) == len(path) and short(addr)[:-1] == path[:-1] and addr[-1][0] == path[-1][0]]


def short(path: Path_) -> Path_:
    """An address as a point is normally cited: "točka (a) člena 6(1)" leaves out the subparagraph
    the point stands in. The address of a subparagraph itself stays as it is."""
    return path if path and path[-1][0] == "sub" else tuple(s for s in path if s[0] != "sub")


def _between(seq: list, a, b) -> list:
    """Elements strictly between a and b, nothing if either is missing."""
    if a in seq and b in seq:
        return seq[seq.index(a) + 1:seq.index(b)]
    return []


def _par_step(label: str):
    return ("par", int(re.match(r"\d+", label).group()), re.sub(r"^\d+", "", label))


def _steps(labels: tuple[str, ...]) -> Path_:
    """Labels after an article number: a leading number is a paragraph, the rest are points."""
    if labels and labels[0][0].isdigit():
        return (_par_step(labels[0]),) + tuple(("point", x) for x in labels[1:])
    return tuple(("point", x) for x in labels)


def _article_targets(text: str, act: _Act) -> list[tuple[str, Path_]]:
    out: list[tuple[str, Path_]] = []
    for labels, rng in _expand(text, _ITEM):
        cur = (labels[0], _steps(labels[1:]))
        if rng and out:
            art, path = out[-1]
            if art != cur[0]:
                out += [(x, ()) for x in _between(act.order, art, cur[0])]
            elif path:
                out += [(art, p) for p in _between(act.siblings(art, path), path, cur[1])]
        out.append(cur)
    return out


def _path_targets(text: str, item: str, art: str, base: Path_, points: bool, act: _Act) -> list[Path_]:
    """Paths for a list of paragraphs, or of points below `base`."""
    out: list[Path_] = []
    for labels, rng in _expand(text, item):
        cur = base + (tuple(("point", x) for x in labels) if points else _steps(labels))
        if rng and out:
            out += _between(act.siblings(art, out[-1]), out[-1], cur)
        out.append(cur)
    return out


# --- one text --------------------------------------------------------------------------------

@dataclass
class _Ref:
    """"[točke ...] [prvega pododstavka] [odstavka 1 [člena 5]] | [člena 4(2)]" as found in a text;
    each part holds its list of labels."""
    start: int
    end: int
    points: str = ""
    subs: str = ""
    pars: str = ""
    of_article: str = ""
    arts: str = ""


def _parse_ref(text: str, start: int) -> _Ref | None:
    r = _Ref(start, start)

    def part(rx: re.Pattern) -> re.Match | None:
        at = r.end
        if at > start:
            ws = re.compile(r"\s+").match(text, at)
            if not ws:
                return None
            at = ws.end()
        m = rx.match(text, at)
        if m:
            r.end = m.end()
        return m

    if m := part(_POINTS):
        r.points = m[1]
    if m := part(_SUBS):
        r.subs = m[1]
    if m := part(_PARS):
        r.pars = m[1]
        if m := part(_OF_ART):
            r.of_article = m[1] or ""
    elif m := part(_ARTS):
        r.arts = m[1]
    return r if r.end > start else None


def _refs_in(text: str) -> list[_Ref]:
    out: list[_Ref] = []
    pos = 0
    while m := _START.search(text, pos):
        r = _parse_ref(text, m.start())
        if r:
            out.append(r)
        pos = r.end if r else m.end()
    return out


def _targets(r: _Ref, art: str, base: Path_, act: _Act) -> list[tuple[str, Path_]]:
    """Cited (article, path) of a reference in article `art`; `base` is what a bare point or
    subparagraph belongs to. Points and subparagraphs before several articles or paragraphs are
    taken to belong to each of them."""
    if r.arts:
        out = _article_targets(r.arts, act)
    elif r.pars:
        in_art = r.of_article or art
        out = [(in_art, p) for p in _path_targets(r.pars, _ITEM, in_art, (), False, act)]
    else:
        out = [(art, base)]
    if r.subs:
        ns = [1 + next(i for i, o in enumerate(_ORDINALS) if w.lower().startswith(o))
              for w in re.findall(_ORD, r.subs, re.I)]
        out = [(a, p + (("sub", n),)) for a, p in out for n in ns]
    if r.points:
        out = [(a, q) for a, p in out for q in _path_targets(r.points, _PLAB, a, p, True, act)]
    return out


def scan(text: str, place: Place, act: _Act, found: Found) -> None:
    acts = _act_mentions(text)
    covered: list[tuple[int, int]] = []
    ms = _refs_in(text)

    def act_after(end: int) -> tuple[str, int] | None:
        """CELEX and end of the act named right after a reference; "" if it cannot be identified."""
        ws = re.match(r"\s+", text[end:])
        if not ws:
            return None
        for s, e, c in acts:
            if s == end + ws.end():
                return c, e
        if m := re.match(r"\s+Pogodb\w*", text[end:]):  # "Pogodbe" alone: the treaty named before it
            before = [c for s, _, c in acts if s < end and c.startswith("1") and "P/" not in c]
            return (before[-1] if before else ""), end + m.end()
        if (m := _NAMED_ACT.match(text, end)) and not _THIS_ACT.match(text, end):
            return "", m.end()
        return None

    owner: dict[int, tuple[str, int]] = {}
    for i in reversed(range(len(ms))):
        m = ms[i]
        if a := act_after(m.end):
            owner[i] = a
        elif (i + 1 in owner and m.arts and not _THIS_ACT.match(text, m.end)
              and _CHAIN.fullmatch(text, m.end, ms[i + 1].start)):
            owner[i] = owner[i + 1]  # "točke (b) člena 153(2) v povezavi s točko (b) člena 153(1) Pogodbe"

    others: list[tuple[int, OtherRef]] = []  # with the position in the text, to sort them
    used_acts: set[int] = set()
    for i, m in enumerate(ms):
        if i in owner:
            c, end = owner[i]
            others += [(m.start, OtherRef(place, c, a, p, text[m.start:end])) for a, p in _targets(m, "", (), act)]
            used_acts.update(s for s, e, _ in acts if e == end)
        elif place.kind == "article":
            form = "absolute" if m.arts or m.of_article else "relative"
            base = tuple(s for s in place.path if s[0] == "par")  # of a bare "točka (a)"
            found.internal += [IntRef(place.id, place.path, a, p, form, text[m.start:m.end])
                               for a, p in _targets(m, place.id, base, act)]
        else:
            continue  # articles are not cited from a recital without naming an act; see leftover
        covered.append((m.start, m.end))
    others += [(s, OtherRef(place, c, "", (), text[s:e])) for s, e, c in acts if s not in used_acts]
    found.other += [r for _, r in sorted(others, key=lambda x: x[0])]

    for m in _CHAPTER.finditer(text):
        if place.kind == "article" and not act_after(m.end()):
            found.chapters += [ChapterRef(place.id, place.path, r, m.group())
                               for r in re.findall(r"\b[IVXLC]+\b", m["list"])]
            covered.append(m.span())
    for m in _SELF.finditer(text):
        if place.kind == "article" and not any(s <= m.start() < e for s, e in covered):
            found.internal.append(IntRef(place.id, place.path, place.id,
                                         _self_path(place.path, m["unit"]), "self", m.group()))
            covered.append(m.span())
    for m in _KEYWORD.finditer(text):
        if not any(s <= m.start() < e for s, e in covered):
            found.leftover.append((place, text[max(0, m.start() - 30):m.end() + 30]))


def _self_path(path: Path_, unit: str) -> Path_:
    kind = {"člen": None, "odstav": "par", "pododstav": "sub", "točk": "point"}[unit]
    if kind is None:
        return ()
    last = max((i for i, s in enumerate(path) if s[0] == kind), default=-1)
    return path[:last + 1]


def _article_texts(a: EuArticle) -> Iterator[tuple[Path_, Unit]]:
    yield (), a
    for _, addr, u in a.walk():
        yield addr, u


def extract(doc: EuDoc) -> Found:
    """All references, in document order: citations, recitals, articles."""
    act, found = _Act(doc), Found()
    for i, t in enumerate(doc.citations, 1):
        scan(t, Place("citation", str(i)), act, found)
    for n, t in doc.recitals:
        scan(t, Place("recital", n), act, found)
    for a in doc.articles:
        for addr, u in _article_texts(a):
            for t in u.texts:
                scan(t, Place("article", a.id, addr), act, found)
    return found


def resolves(doc: EuDoc, r: IntRef) -> int:
    """How many units the reference can mean: 0 if none, more than 1 if a label repeats."""
    arts = [a for a in doc.articles if a.id == r.cited]
    if not r.path:
        return len(arts)
    return sum(r.path in (addr, short(addr)) for a in arts for _, addr, _ in a.walk())
