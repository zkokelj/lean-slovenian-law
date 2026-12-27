"""Citations of EU legislation in a parsed act.

A citation names an EU act by number ("Uredbe (EU) št. 575/2013", "Direktive 95/46/ES",
"Uredbo 1094/2010") or by a short name that the same act defines ("Splošna uredba"). Each becomes
an `EuCitation` with the CELEX number, the EU articles cited, the date written after the number,
the role and the verbatim words.

CELEX is `3` + year + letter + number. The letter comes from the governing keyword (uredba R,
direktiva L, sklep or odločba D, okvirni sklep F, priporočilo H, skupno stališče E): the last one
before the number, or, in an item of a list, the last one of the paragraph the list belongs to.
Which half of the number is the year:
- directives, decisions, recommendations: year/number; a decision written "št. N/YYYY/ES" is
  number/year (co-decision decisions, "Sklep št. 1692/96/ES");
- regulations: number/year up to 2014, year/number from 2015.
When both halves can be years and these rules do not decide, the date after the number decides;
without one the citation goes to the unresolved list. Nothing is looked up in EU data here, so a
number that names no EU act comes out as it is written.

Not covered: treaties and the Charter (PDEU, PEU, Listina), acts cited with neither a number nor a
short name defined in the same act, annexes, and the EU paragraph. Back references with an article
("6. člena te uredbe") and undefined names are listed as unresolved.
"""
import re
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass, field

from sltools.parse import Article

ROLES = ("cite", "shortDef", "amendTail", "inTitle", "transposed")

_SUF = (r"(?:EU|ES|EGS|EGP|EEC|EC|ESG|EURATOM|Euratom|ESPJ|ESAE|PNZ|SZVP|SVZP|JHA|CFSP)")
_NUM = r"(?P<a>\d{1,4})\s?/\s?(?P<b>\d{1,4})"
_END = r"(?!\d|\s?/\s?\d)"
_BEFORE = r"(?<![\d/.\-–])"
_ST = r"(?:(?P<st>št\.?|številka|No\.?)\s*)?"
_INST = (r"(?:Evropskega parlamenta in Sveta|Evropskega parlamenta|Sveta|Komisije|Evropske centralne banke)")
# "(EU) 2016/679", "(EU, Euratom) št. 1311/2013", "(EGS, ESAE, ESPJ) št. 259/68"
_PREFIXED = re.compile(rf"\(\s*{_SUF}(?:\s*,\s*{_SUF})*\s*\)\s*(?:{_INST}\s+)?{_ST}{_NUM}{_END}(?:\s?/\s?{_SUF}\b)?")
# "95/46/ES", "2006/43ES", "2016/679(EU)"
_SUFFIXED = re.compile(rf"(?:\b(?P<st>št\.)\s*)?{_BEFORE}{_NUM}(?:\s?/\s?{_SUF}|{_SUF}|\s?\({_SUF}\))\b")
# right after the keyword: "Uredbo 1094/2010", "Uredbe Sveta št. 2913/92", "uredbe EU št. 1768/92"
_BARE = re.compile(rf"\s*(?:{_INST}\s+)?(?:\(?{_SUF}\)?\s+)?{_ST}{_NUM}{_END}(?!\s*(?:–|-)\s*[A-ZČŠŽ])")
# right after another citation: "uredb Sveta (EGS) št. 1191/69 in št. 1107/70"
_NEXT = re.compile(rf"(?:,\s*|\s+(?:in|ali|ter|oziroma)\s+){_ST}{_NUM}{_END}")

_KW = re.compile(
    # a space may be missing: "izvajanjeUredbe", "Uredbe1072/2009/ES"
    r"(?:\b|(?<=[a-zčšž])(?=[UD]))(?:(?P<F>[Oo]kvirn\w+\s+sklep\w*)|(?P<L>[Dd]irektiv[a-z]*|[Dd]irective|DIR\b)"
    r"|(?P<R>[Uu]redb[a-z]*|[Rr]egulation)"
    r"|(?P<E>[Ss]kupn\w+\s+(?:ukrep\w*|stališč\w*))|(?P<D>[Ss]klep(?!a\w*[cč]|n|a?n)\w*|[Oo]dločb\w*|[Oo]dločit\w*|[Dd]ecision)"
    r"|(?P<H>[Pp]riporočil\w*)|(?P<O>[Ss]mernic\w*))")

_REACH = 90  # characters between a keyword, or the last number it governs, and the next number

_MONTHS = ("januar", "februar", "mar", "april", "maj", "junij", "julij", "avgust", "septemb", "oktob",
           "novemb", "decemb")
_DATE = (r"(?P<day>\d{1,2})\s?\.\s*(?:(?P<mon>\d{1,2})\s?\.|(?P<month>[a-z]{3,10}))\s*(?P<year>\d{4})")
# an act cited by its date only: "Direktiva Sveta z dne 21. decembra 1988 o …"
_BY_DATE = re.compile(rf"\s+(?:\(?{_SUF}\)?\s+)?{_INST}\s+z dne\s+{_DATE}")
# the act's own date: "… Evropskega parlamenta in Sveta z dne 27. aprila 2016", before any "(UL L …"
_OWN_DATE = re.compile(rf"(?P<gap>[^;:()»«\d]{{0,90}}?(?:\((?:{_SUF}|prenovitev|kodificirana različica)\)[^;:()»«\d]{{0,20}}?)?)"
                       rf"\bz dne\s+{_DATE}")

_ORD = (r"(?:prv|drug|tretj|četrt|pet|šest|sedm|osm|devet|deset|(?:en|dva|tri|štiri|pet|šest|sedem|osem|devet)najst|\w*dvajset|\w*trideset|zadnj)"
        r"(?:ega|em|im|i|a|e|o|ih|imi)")
_ART = r"(?:člen\w*|čl\.)"
_NUM_ART = r"\d+[a-z]?\.(?:\s?[a-zčšž]{1,2}(?=\s+čl(?:en|\.)|\s*,|\s+(?:in|ali|do|oziroma|ter)\s))?"
_SEP = r"(?:\s*,\s*|\s+(?:in|ali|do|oziroma|ter|in/ali)\s+)"
_PAR = rf"(?:{_ORD}(?:{_SEP}{_ORD})*\s+(?:pod)?odstav\w*\s+)"
# Slovenian order: "prvega odstavka 6. člena", "31. in 32. člena", "5. do 8. člena"
_SEG_SL = re.compile(rf"(?<![\d.])(?P<list>{_PAR}?{_NUM_ART}(?:{_SEP}(?:iz\s+)?{_PAR}?{_NUM_ART})*)\s+{_ART}")
# EU order: "člen 4(1)", "členov 5, 6 in 7", "členom 10a(2)(b)"
_NUM_EU = r"\d+[a-z]{0,2}(?:\s?\(\w{1,4}\))*(?![\w./]*\s*čl(?:en|\.))"
_SEG_EU = re.compile(rf"\b(?:[Čč]len\w*|čl\.)\s+(?P<list>{_NUM_EU}(?:(?:{_SEP}|\s*[-–]\s*)(?:{_NUM_EU}|(?:\(\w{{1,4}}\))+))*)(?:\.(?=\s*$)|(?!\.))")
# what may stand between two article segments, or between the last one and the keyword
_GAP_TOKEN = re.compile(
    rf"\s*(?:,|»|\(?[a-zčšž]{{1,3}}\)|\([ivx\d]{{1,4}}\)|\d+\.(?=\s*(?:točk|alinej|odstav|pododstav|in|do|,))"
    rf"|(?:in|ali|ter|oziroma|do|iz|v|s|z|po|na|pri|zvezi|povezavi|skladu|k|ki)\b"
    rf"|(?:točk|alinej|podtočk|pododstav|odstav|stavk|uvodn|del)\w*|prilog\w*(?:\s+[IVX]+\b)?|{_ORD}\b)")
_ADJ = re.compile(r"(?:\s*\b(?:[Dd]elegiran|[Ii]zvedben|[Zz]adevn|[Tt]emeljn|[Tt]ehničn)\w*)*\s*$")
_SL_ART_END = re.compile(r"\d+\.(?:\s?[a-zčšž]{1,2})?\s+člen\w*\s+(?:(?:delegiran|izvedben)\w*\s+)?$", re.I)
_BACKREF = re.compile(r"\s+(?:te|iste|navedene|omenjene|zadevne|navedenih|teh)\s+(?:(?:delegirane|izvedbene)\s+)?"
                      r"(?:(?P<R>uredb)|direktiv)\w*")

_DEF = re.compile(r"(?:v\s+)?nadaljn\w+\s+(?:besedil\w*|tekst\w*)\s*:?\s*|v\s+nadaljevanju:\s*", re.I)
_CHANGED = re.compile(r"(?<!gensko )\b(?:spremenjen|dopolnjen|popravljen)\w*(?:\s+in\s+(?:dopolnjen|popravljen)\w*)?\s+(?:z|s)\s", re.I)
# what opens an act's title after its date, and after a bare number
_TITLE_LINK = re.compile(r"\s*,?\s*(?:o|s\s+kater\w+|za|glede|v\s+zvezi|na\s+podlagi|v\s+skladu)\b")
_TITLE_LINK_BARE = re.compile(rf"\s*(?:{_INST}\s+)?(?:o|za)\b.*(?:sprememb|razveljavit|dopolnit|izvaja|izvedb|uporab)", re.S)
_TRANSPOSES = re.compile(r"\bprenaša(?:jo|ta)?\b|\bv\s+(?:slovenski\s+)?pravni\s+red\b|\bimplementira|\bpovzema", re.I)
_ACCORDING = re.compile(r"\b(?:S tem zakonom|[Tt]a zakon|[Zz]akon)\b.*\bv skladu\b", re.S)
# the notes after an NPB's text: other acts' transitional provisions, quoted
_NOTE = re.compile(r"vsebuje\w*\s+(?:tudi\s+)?naslednj\w+.{0,80}\bdoločb", re.S)

LAST_YEAR = 2026


@dataclass(frozen=True)
class EuCitation:
    act: str  # module of the citing act
    citing: str  # its article
    citing_par: int  # its paragraph: the number, or the position if unnumbered; 0: the article's title
    celex: str
    arts: tuple[str, ...]  # EU articles cited, as "6", "10a"
    role: str
    date: str | None  # ISO date written after the number
    via: str  # "number", "name" (short name defined in the same act) or "backref" ("navedene uredbe")
    note: bool  # in the notes after the consolidated text (another act's provision)
    quote: str
    pos: tuple[int, int] = (0, 0)  # which text of the act, and where in it (for showing it in place)


@dataclass(frozen=True)
class Unresolved:
    act: str
    citing: str
    citing_par: int
    reason: str
    quote: str
    pos: tuple[int, int] = (0, 0)


@dataclass
class _Id:
    start: int
    end: int
    a: str
    b: str
    st: bool
    comm: str | None = None  # "EU", "ES", … as written
    kw: re.Match | None = None  # keyword in the same text
    letter: str | None = None
    role: str = "cite"
    date: str | None = None
    date_end: int = 0
    celex: str | None = None


@dataclass
class _Text:
    art: Article
    par: int
    lead: str  # the paragraph's text when this is one of its items
    text: str
    note: bool
    ids: list[_Id] = field(default_factory=list)


def _year(s: str) -> int | None:
    n = int(s)
    if len(s) == 2 and 52 <= n <= 99:
        return 1900 + n
    if len(s) == 4 and 1952 <= n <= LAST_YEAR:
        return n
    return None


def _community_years(comm: str | None) -> range:
    """Years in which acts carried the suffix: EGS to 1993, ES 1993 to 2010, EU from 2009."""
    if comm in ("ES", "EC"):
        return range(1993, 2011)
    if comm in ("EGS", "EEC", "ESG", "ESPJ", "ESAE"):
        return range(1952, 1995)
    if comm == "EU":
        return range(2009, LAST_YEAR + 1)
    return range(1952, LAST_YEAR + 1)


def celex(letter: str, a: str, b: str, st: bool = False, date: str | None = None,
          comm: str | None = None) -> str | None:
    """CELEX number of "a/b" for an act of the kind `letter`; None when the order of year and
    number is not certain, or neither half is a year. `st`: written with "št."; `comm`: the
    suffix ("ES", "EU", …), used only when both halves can be years."""
    ya, yb = _year(a), _year(b)
    if ya is None and yb is None:
        return None
    if ya is None or yb is None:
        year_first = ya is not None
    elif letter in "LFHE":
        year_first = True
    elif letter == "D" and not st and len(b) < 4:
        year_first = True
    elif letter == "R" and ya < 2015:
        year_first = False
    elif letter == "R" and yb >= 2015:
        year_first = True
    else:  # a regulation "2019/2006", a decision "1982/2006" or "št. 1692/96"
        fits = [ya in _community_years(comm), yb in _community_years(comm)]
        if letter == "D" and st and len(b) < 4:
            year_first = False
        elif fits[0] != fits[1]:
            year_first = fits[0]
        elif date and ya != yb and int(date[:4]) in (ya, yb):
            year_first = int(date[:4]) == ya
        elif letter == "D" and st:
            year_first = False
        else:
            return None
    y, n = (ya, b) if year_first else (yb, a)
    return f"3{y}{letter}{int(n):04d}"


def _iso(m: re.Match) -> str | None:
    mon = int(m["mon"]) if m["mon"] else next(
        (i + 1 for i, s in enumerate(_MONTHS) if m["month"].startswith(s)), 0)
    if not (1 <= mon <= 12 and 1 <= int(m["day"]) <= 31):
        return None
    return f"{int(m['year']):04d}-{mon:02d}-{int(m['day']):02d}"


def _find_ids(text: str) -> list[_Id]:
    kws = list(_KW.finditer(text))
    found: dict[int, _Id] = {}
    taken: list[tuple[int, int]] = []

    def add(m: re.Match) -> None:
        s = m.start() if m.re is _PREFIXED else m.start("st") if m["st"] else m.start("a")
        e = m.end()
        if any(s < y and x < e for x, y in taken):
            return
        taken.append((s, e))
        comm = re.search(_SUF, text[s:e])
        found[s] = _Id(s, e, m["a"], m["b"], bool(m["st"]), comm.group() if comm else None)

    for m in _PREFIXED.finditer(text):
        add(m)
    for m in _SUFFIXED.finditer(text):
        add(m)
    for k in kws:
        if k.lastgroup in "RL" and (m := _BARE.match(text, k.end())) and (_year(m["a"]) or _year(m["b"])):
            add(m)
    grew = True
    while grew:  # a list: each further number follows the one before it
        grew = False
        for i in list(found.values()):
            m = _NEXT.match(text, i.end)
            if m and len(m["a"] + m["b"]) >= 5 and (_year(m["a"]) or _year(m["b"])):
                n = len(found)
                add(m)
                grew |= len(found) > n
    ids = [found[s] for s in sorted(found)]
    starts = [k.end() for k in kws]
    for n, i in enumerate(ids):
        j = bisect_right(starts, i.start)
        i.kw = kws[j - 1] if j else None
        # the keyword stands close before the number, or before a list the number continues
        prev = ids[n - 1] if n else None
        listed = prev is not None and prev.kw is i.kw
        reach = 3 * _REACH if listed and re.search(r"(?:,|\b(?:in|ter|ali))\s*$", text[prev.end:i.start]) else _REACH
        if i.kw and i.start - (prev.end if listed else i.kw.end()) > reach:
            i.kw = None
        i.letter = i.kw.lastgroup if i.kw else None
        d = _OWN_DATE.match(text, i.end)
        if d and not _KW.search(d["gap"]) and not re.search(r"\bUL\b", d["gap"]):
            i.date, i.date_end = _iso(d), d.end()
    # acts named by their date; the number may follow the title in brackets: "Sklepom Sveta z dne
    # 28. februarja 2002 o … (2002/187/PNZ) (UL L …"
    for k in kws:
        m = _BY_DATE.match(text, k.end())
        if not m or any(i.kw is k and i.start < m.end() for i in ids):
            continue
        after = next((i for i in ids if i.start >= m.end() and not re.search(r"\(UL\b|;", text[m.end():i.start])
                      and (text[i.start - 1] == "(" and text[i.end:i.end + 1] == ")"
                           or not _KW.search(text, m.end(), i.start) and re.match(r"\s*\(UL\b", text[i.end:]))), None)
        if after:
            after.kw, after.letter, after.date = k, k.lastgroup, _iso(m)
        else:
            ids.append(_Id(k.start(), m.end(), "", "", False, None, k, k.lastgroup, date=_iso(m), date_end=m.end()))
    return sorted(ids, key=lambda i: i.start)


def _texts(act: list[Article]) -> Iterator[_Text]:
    for a in act:
        note = False
        yield _Text(a, 0, "", a.title, False)
        label = 0  # an unnumbered paragraph after "(1)" continues it
        for pos, p in enumerate(a.paragraphs, 1):
            label = p.num or label
            n = label or pos
            for t in [p.text, *p.items, *p.trailing]:
                yield _Text(a, n, "" if t is p.text else p.text, t, note)
                note = note or bool(_NOTE.search(t))


def _roles(t: _Text) -> None:
    """The role of each citation of one text, from what stands between it and the citations before it."""
    text = t.text
    anchor: _Id | None = None  # the last act cited with its own title: a main act, or one that amends it
    tail = False  # in "zadnjič spremenjena z …"
    transposing_lead = _names_transposed(t, t.lead)
    prev_end = 0
    for i in t.ids:
        gap = text[prev_end:i.start]
        d = None
        for d in _DEF.finditer(text, prev_end, i.start):
            pass
        kw_word = i.kw.group().split()[-1].lower() if i.kw and i.kw.start() >= prev_end else ""
        if d and len(rest := text[d.end():i.start]) < 60 and not re.search(r"[);]", rest):
            i.role, anchor, tail = "shortDef", None, False
        elif anchor and _in_title(text, anchor, i):
            i.role = "inTitle"
        else:
            if _CHANGED.search(gap):
                tail = True
            elif d or ";" in gap or (kw_word and not re.search(r"(?:o|om|ama|ami)$", kw_word)):
                # "… spremenjena z Uredbo A in Direktiva B": B is not in the instrumental, a new act
                tail = False
            anchor = i
            if tail:
                i.role = "amendTail"
            elif i.letter in ("L", "F") and not t.note and (transposing_lead or _names_transposed(t, text[:i.start])):
                i.role = "transposed"
        prev_end = i.end


def _names_transposed(t: _Text, before: str) -> bool:
    """Whether a directive named after `before` is one the act declares to transpose: "S tem zakonom
    se v pravni red … prenaša …", or in Arts. 1-5 "Ta zakon v skladu z … ureja …"."""
    return bool(_TRANSPOSES.search(before)
                or (t.art.id.split(".")[0] in ("1", "2", "3", "4", "5") and _ACCORDING.search(before)))


def _in_title(text: str, head: _Id, i: _Id) -> bool:
    """Whether citation i stands in the title of head: "… z dne D o spremembi Direktive X", before
    the Official Journal reference, a semicolon or a short name."""
    s = head.date_end or head.end
    between = text[s:i.start]
    if re.search(r"\(\s*(?:UL|Uradni|v nadalj)|\bUL [LC]\b|;|nadaljn\w+ besedil", between) or _CHANGED.search(between):
        return False
    if not (_TITLE_LINK if head.date else _TITLE_LINK_BARE).match(between):
        return False
    # an article in Slovenian order right before the keyword belongs to the citing sentence
    return not (i.kw and i.kw.start() >= s and _SL_ART_END.search(text, max(s, i.kw.start() - 60), i.kw.start()))


def _expand(lst: str, eu_order: bool) -> tuple[list[str], bool]:
    """Article ids of a list; False when a range has a lettered end and cannot be expanded."""
    if eu_order:
        toks = [(m.group(1), m.start(), m.end()) for m in re.finditer(r"(?<![(\w])(\d+[a-z]{0,2})((?:\s?\(\w{1,4}\))*)", lst)]
        dash = r"\s*(?:[-–]|do)\s*"
    else:
        toks = [((m.group(1) + (m.group(2) or "")), m.start(), m.end())
                for m in re.finditer(r"(\d+[a-z]?)\.(?:\s?(?!in\b|do\b|iz\b)([a-zčšž]{1,2})(?!\w))?", lst)]
        dash = r"\s*do\s+"
    out: list[str] = []
    ok = True
    for k, (num, s, _) in enumerate(toks):
        if k and re.fullmatch(dash, lst[toks[k - 1][2]:s]):
            lo = toks[k - 1][0]
            if lo.isdigit() and num.isdigit() and int(lo) < int(num) <= int(lo) + 300:
                out += [str(x) for x in range(int(lo) + 1, int(num) + 1)]
                continue
            if re.fullmatch(r"\d+[a-z]", lo) and lo[:-1] == num[:-1] and lo < num:  # "107.i do 107.k"
                out += [lo[:-1] + chr(x) for x in range(ord(lo[-1]) + 1, ord(num[-1]) + 1)]
                continue
            ok = False
        out.append(num)
    return list(dict.fromkeys(out)), ok


def _gap_ok(text: str, s: int, e: int) -> bool:
    while s < e:
        m = _GAP_TOKEN.match(text, s, e)
        if not m or m.end() == s:
            return not text[s:e].strip()
        s = m.end()
    return True


def _articles_before(text: str, end: int) -> tuple[int, list[str], bool]:
    """(start of the first segment, article ids, ranges expanded) of the article list that ends at
    `end`: "5. člena in točke (a) prvega odstavka 6. člena" before "Uredbe …"."""
    adj = _ADJ.search(text, max(0, end - 60), end)
    stop = adj.start() if adj else end
    lo = max(0, end - 1500)
    segs = sorted([(m.start(), m.end(), m["list"], False) for m in _SEG_SL.finditer(text, lo, stop)]
                  + [(m.start(), m.end(), m["list"], True) for m in _SEG_EU.finditer(text, lo, stop)])
    chain: list[tuple[int, int, str, bool]] = []
    right = stop
    for seg in reversed(segs):
        if seg[1] > right:
            continue  # overlaps the segment already taken
        if not _gap_ok(text, seg[1], right):
            break
        if chain and not re.search(r",|\b(?:in|ali|ter|oziroma|do|zvezi|povezavi)\b", text[seg[1]:right]):
            break
        chain.insert(0, seg)
        right = seg[0]
    arts: list[str] = []
    ok = True
    for _, _, lst, eu in chain:
        got, fine = _expand(lst, eu)
        arts += [g for g in got if g not in arts]
        ok &= fine
    return (chain[0][0] if chain else end), arts, ok


def _name_pattern(name: str) -> re.Pattern:
    """Inflected forms of a short name: "Splošna uredba o varstvu podatkov" also as "Splošne
    uredbe o varstvu podatkov"; words after the noun do not change."""
    words = name.split()
    k = next(i for i, w in enumerate(words) if _KW.fullmatch(w))
    out = []
    for i, w in enumerate(words):
        if i > k:
            out.append(re.escape(w))
        else:
            stem = re.sub(r"(?:a|e|i|o)$", "", w)
            first = f"[{stem[0].upper()}{stem[0].lower()}]" if i == 0 and k > 0 else re.escape(stem[0])
            out.append(first + re.escape(stem[1:]) + r"(?:a|e|i|o|am|ami|ah|om|em|u|ega|emu|im)?")
    return re.compile(r"\b" + r"\s+".join(out) + r"\b")


# "(v nadaljnjem besedilu: Splošna uredba o varstvu podatkov)", and the name an act carries in its
# own title: "… (Splošna uredba o varstvu podatkov) (UL L …"
_UNNUMBERED = re.compile(r"(?P<name>(?:[A-Za-zčšžČŠŽ]+\s+)?(?:[Uu]redba|[Dd]irektiva)(?:\s+[A-Za-zčšžČŠŽ]+){0,5})\s*[),]")


def _short_names(texts: list[_Text]) -> dict[str, str]:
    """Short names without a number defined in the act, with the CELEX of the act they name. A
    name defined for two acts is left out."""
    names: dict[str, set[str]] = {}
    for t in texts:
        for i in t.ids:
            if i.role not in ("cite", "transposed") or not i.celex:
                continue
            nxt = next((x for x in t.ids if x.start > i.start and x.role in ("cite", "transposed")), None)
            stop = nxt.start if nxt else len(t.text)
            region_end = t.text.find(";", i.end, stop)
            for d in _DEF.finditer(t.text, i.end, stop):
                m = _UNNUMBERED.match(t.text, d.end())
                if m:
                    names.setdefault(m["name"], set()).add(i.celex)
                break
            m = re.compile(r"\((?=[^()]*\)\s*,?\s*\(?\s*UL\b)").search(
                t.text, i.end, region_end if region_end > 0 else stop)
            if m and i.date and (u := _UNNUMBERED.match(t.text, m.end())) and " " in u["name"]:
                names.setdefault(u["name"], set()).add(i.celex)
    return {n: next(iter(c)) for n, c in names.items() if len(c) == 1}


def extract_eu(module: str, act: list[Article]) -> tuple[list[EuCitation], list[Unresolved]]:
    """Citations of EU acts in document order, and what looks like one but cannot be resolved."""
    texts = list(_texts(act))
    for t in texts:
        t.ids = _find_ids(t.text)
        lead_kw = [k.lastgroup for k in _KW.finditer(t.lead)]
        for i in t.ids:
            if i.a and i.letter is None and not _KW.search(t.text[:i.start]) and lead_kw:
                i.letter = lead_kw[-1]  # "… naslednjih uredb: – (EU) št. 1/2013, – …"
            if i.a and i.letter and i.letter != "O":
                i.celex = celex(i.letter, i.a, i.b, i.st, i.date, i.comm)
        _roles(t)
    # a number with no keyword ("10. člena 2024/1143/EU") names the act that number names elsewhere
    # in the same citing act, if only one
    known: dict[tuple[str, str], set[str]] = {}
    for i in (i for t in texts for i in t.ids if i.celex):
        known.setdefault((i.a, i.b), set()).add(i.celex)
    for i in (i for t in texts for i in t.ids if i.a and i.letter is None):
        if len(c := known.get((i.a, i.b), set())) == 1:
            i.celex = next(iter(c))
    self_is_decree = module.startswith("Uredba")  # its "te uredbe" is the decree itself
    before: dict[tuple[int, int], dict[str, set[str]]] = {}  # acts cited so far, per paragraph
    names = [(n, _name_pattern(n), c) for n, c in sorted(_short_names(texts).items(), key=lambda x: (-len(x[0]), x[0]))]
    found: list[EuCitation] = []
    left: list[Unresolved] = []
    for n, t in enumerate(texts):
        rows: list[tuple[int, EuCitation]] = []

        def miss(reason: str, s: int, e: int) -> None:
            left.append(Unresolved(module, t.art.id, t.par, reason, t.text[s:e].strip(), (n, s)))

        para = before.setdefault((id(t.art), t.par), {})
        spans: list[tuple[int, int]] = []
        for k, i in enumerate(t.ids):
            prev_end = t.ids[k - 1].end if k else 0
            direct = i.kw is not None and prev_end <= i.kw.start() and i.start - i.kw.end() < 80
            start, arts = i.start, []
            if direct or i.letter is None or not i.a:
                at = i.kw.start() if i.kw else i.start
                start, arts, ok = _articles_before(t.text, at)
                nxt = t.ids[k + 1] if k + 1 < len(t.ids) else None
                listed = (nxt is not None and nxt.role == i.role and nxt.kw is i.kw
                          and re.fullmatch(r"\s*,?\s*(?:in|ali|ter|oziroma)?\s*", t.text[i.end:nxt.start]))
                if arts and listed:
                    miss("article before a list of acts", start, nxt.end)
                    arts = []
                elif not ok:
                    miss("range with a lettered end", start, i.end)
                spans.append((at, i.end))
            end = i.date_end or i.end
            if i.celex is None:
                reason = ("cited by date, without a number" if not i.a else
                          "no keyword (kind of act unknown)" if i.letter is None else
                          "guidelines: CELEX not derivable from the number" if i.letter == "O" else
                          "no year in the number" if not (_year(i.a) or _year(i.b)) else
                          "year and number cannot be told apart")
                miss(reason, max(0, start - (0 if direct else 60)), end)
                continue
            rows.append((i.start, EuCitation(module, t.art.id, t.par, i.celex, tuple(arts), i.role, i.date,
                                             "number", t.note, t.text[start:end], (n, start))))
        used: list[tuple[int, int]] = list(spans)
        for _, pat, c in names:
            for m in pat.finditer(t.text):
                if any(m.start() < y and x < m.end() for x, y in used):
                    continue
                # "Uredbe (EU) …", "uredba, ki jo izda Vlada": a one-word name must stand alone
                if re.match(r"\s*(?:\(?(?:E[US]|EGS)\b|\d|št\.|Evropsk|Sveta|Komisije|Vlade|o\s)", t.text[m.end():]):
                    continue
                if _DEF.search(t.text, max(0, m.start() - 30), m.start()) or t.text[m.start() - 1:m.start()] == "(":
                    continue  # the definition itself
                used.append((m.start(), m.end()))
                start, arts, ok = _articles_before(t.text, m.start())
                if not ok:
                    miss("range with a lettered end", start, m.end())
                rows.append((m.start(), EuCitation(module, t.art.id, t.par, c, tuple(arts), "cite", None, "name",
                                                   t.note, t.text[start:m.end()], (n, start))))
        for m in _SEG_SL.finditer(t.text):
            b = _BACKREF.match(t.text, m.end())
            if not b or any(m.end() < y and x < b.end() for x, y in used):
                continue
            letter = "R" if b["R"] else "L"
            if self_is_decree and letter == "R" and re.match(r"\s+te\b", b.group()):
                continue
            # "navedene uredbe": the one regulation the paragraph has cited before it
            cited = {r.celex for _, r in rows if _ < m.start()} | para.get("all", set())
            cited = {c for c in cited if c[5] == letter}
            start, arts, ok = _articles_before(t.text, m.end() + 1)
            if len(cited) == 1 and ok:
                rows.append((m.start(), EuCitation(module, t.art.id, t.par, cited.pop(), tuple(arts), "cite", None,
                                                   "backref", t.note, t.text[start:b.end()], (n, start))))
            else:
                miss("back reference (te/navedene uredbe) with no single act before it", start, b.end())
        para.setdefault("all", set()).update(r.celex for _, r in rows)
        for m in re.finditer(r"\b[Ss]plošn\w+\s+uredb\w*(?:\s+o\s+varstvu(?:\s+osebnih)?\s+podatkov)?", t.text):
            if not any(m.start() < y and x < m.end() for x, y in used) and not (
                    _DEF.search(t.text, max(0, m.start() - 30), m.start()) or t.text[m.start() - 1:m.start()] == "("):
                miss("name not defined in the act", _articles_before(t.text, m.start())[0], m.end())
        found += [r for _, r in sorted(rows, key=lambda x: x[0])]
    return found, left
