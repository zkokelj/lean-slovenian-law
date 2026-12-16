"""References between acts of the corpus: "<list> člen… <act>", where <act> is another
act's title in the genitive ("14. člena Zakona o delovnih razmerjih", "… Obligacijskega
zakonika") or its abbreviation ("(157. člen KZ-1)", "… 12. člena ZPP").

An older act with the same title (the 2002 Zakon o delovnih razmerjih, not ZDR-1) is told
apart by the Uradni list citation that often follows the title: when one follows and its
first number (the original publication, or an official consolidated text) is not one of
the act's own numbers, the reference is counted as one to another act with the same title.
The act's own numbers come from the PIS register citation and from the list of component
acts at the head of the NPB (its own abbreviation and its amendments: ZDavP-2, ZDavP-2A, …).
Later numbers of a citation can belong to other acts ("… 103/07 in 21/13 – ZDR-1").

When two acts of the corpus share a title (ZVO-1 and ZVO-2, ZTFI and ZTFI-1), the citation
picks the one whose numbers it names. A reference by title with no citation goes to the one
twin in force when the others are not (KZ-1, not the old KZ that PIS lists as still applied),
unless the citing act has that title too; otherwise, and when a citation names none of them,
it is left unresolved as ambiguous.

Descriptive references ("zakon, ki ureja delovna razmerja") are not recognised.
"""
import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from sltools.normalize import normalize
from sltools.parse import Article
from sltools.refs import _GAP, _SEG, _targets, _texts

_PREPOSITIONS = {"o", "za", "v", "na", "pri", "in"}
_CITATION = re.compile(r"\s*\(\s*Uradni list(?: RS| Republike Slovenije| SRS)?,?\s*št\.\s*(?P<nums>[^)]*)\)")
_UL_NUM = re.compile(r"\d+/\d+")


def genitive(title: str) -> str:
    """Title of an act in the genitive: "Zakon o X" → "Zakona o X", "Obligacijski zakonik" →
    "Obligacijskega zakonika", "Ustava Republike Slovenije" → "Ustave Republike Slovenije". Words
    after the first preposition do not change."""
    out = []
    words = title.split()
    for i, w in enumerate(words):
        if w.lower() in _PREPOSITIONS:
            return " ".join(out + words[i:])
        if w.lower() in ("zakon", "zakonik"):
            out.append(w + "a")
        elif w.lower() in ("ustava", "uredba"):  # "Ustava Republike Slovenije" → "Ustave …"
            out.append(w[:-1] + "e")
        elif w.endswith("i"):  # adjective: Obligacijski, Gradbeni, Kazenski
            out.append(w[:-1] + "ega")
        else:
            out.append(w)
    return " ".join(out)


def own_numbers(citat: str) -> set[str]:
    """Uradni list numbers of the act itself in the register's citation: unmarked numbers and
    those marked as a correction, official consolidated text or Constitutional Court decision,
    not "21/13 – ZDR-1" (a change made by another act)."""
    text = re.sub(r"<[^>]+>", "", citat)
    out = set()
    for m in _UL_NUM.finditer(text):
        mark = re.match(r"\s*–\s*([^,]*)", text[m.end():])
        if not mark or not re.match(r"[A-ZČŠŽ]{2}", mark.group(1)):
            out.add(m.group())
    return out


_HEAD_ITEM = re.compile(r"–\s*(?P<abbr>[A-ZČŠŽ][\w-]*)\s*\(Uradni list RS, št\.\s*(?P<num>\d+/\d+)")


def head_numbers(abbr: str, elements: list[dict]) -> set[str]:
    """Uradni list numbers of the act and its amendments in the list of component acts at the
    head of an NPB ("- Zakon o davčnem postopku – ZDavP-2 (Uradni list RS, št. 117/06 …)")."""
    own = re.compile(re.escape(abbr) + r"(?:-?[A-ZČŠŽ]{1,2}\d?)?")
    out = set()
    for el in elements:
        if el["struktura"] == "naslov":
            break
        for m in _HEAD_ITEM.finditer(normalize(el["vsebina"])):
            if own.fullmatch(m.group("abbr")):
                out.add(m.group("num"))
    return out


@dataclass(frozen=True)
class ActName:
    module: str
    abbr: str
    title: str  # without "(abbr)"
    numbers: frozenset[str]
    in_force: bool = True  # False: the register has a "velja do" date (no longer in force, still applied)

    @cached_property  # compiled once per act: hundreds of acts overflow re's own cache
    def pattern(self) -> re.Pattern:
        gen = genitive(self.title)
        name = rf"[{gen[0].upper()}{gen[0].lower()}]" + r"\s+".join(map(re.escape, gen[1:].split(" ")))
        # an abbreviation followed by a letter or "-letter" is an amending act: "ZDR-1A", "ZPP-E"
        if not self.abbr:
            return re.compile(rf"\s+(?P<name>{name})\b(?P<abbr>(?!))?")
        abbr = re.escape(self.abbr) + r"(?![\w-]|-[A-ZČŠŽ])"
        return re.compile(rf"\s+(?:(?P<name>{name})\b|(?P<abbr>{abbr}))")


@dataclass
class XRef:
    citing_act: str
    citing: str
    citing_par: int | None
    cited_act: str
    cited: str
    cited_par: int | None
    quote: str
    why: str = ""  # for a reference not resolved: the reason (CSV only)


def act_name(module: str, register: Path, elements: list[dict]) -> ActName:
    ev = json.loads(register.read_text(encoding="utf-8"))["data"]["evidencniPodatki"]
    # most titles end in "(ABBR)"; a few acts have none (a decree with the force of a law, ZAKO4611)
    m = re.fullmatch(r"(.*?)\s*\(([^()]+)\)", ev["naslov"].strip())
    title, abbr = (m.group(1), m.group(2)) if m else (ev["naslov"].strip(), "")
    own = own_numbers(ev["citat"]) | (head_numbers(abbr, elements) if abbr else set())
    return ActName(module, abbr, title, frozenset(own), ev.get("veljaDo") is None)


def extract_xrefs(citing_act: str, act: list[Article], names: list[ActName],
                  orders: dict[str, list[str]]) -> tuple[list[XRef], list[XRef]]:
    """References from `act` to other acts in `names`: (resolved to the act, those that a
    Uradni list citation shows are to another act with the same title)."""
    found: list[XRef] = []
    other: list[XRef] = []
    others = [n for n in names if n.module != citing_act]
    for a in act:
        for par, text in _texts(a):
            segs = list(_SEG.finditer(text))
            chain: list[re.Match] = []
            for i, m in enumerate(segs):
                chain.append(m)
                hit = next(((n, h) for n in others if (h := n.pattern.match(text, m.end()))), None)
                if hit:
                    n, h = hit
                    quote = text[chain[0].start():h.end()]
                    cit = _CITATION.match(text, h.end()) if h.group("name") else None
                    first = _UL_NUM.search(cit.group("nums")) if cit else None
                    twins = [t for t in names if t.title == n.title] if h.group("name") else [n]
                    why = ""
                    if len(twins) > 1:
                        # with no citation: the one twin in force, unless the citing act is a twin
                        # itself (KZ-1 Art. 377 cites the old KZ as "Kazenskega zakonika")
                        pick = ([t for t in twins if first.group() in t.numbers] if first
                                else [] if any(t.module == citing_act for t in twins)
                                else [t for t in twins if t.in_force])
                        n, same = (pick[0], True) if len(pick) == 1 else (n, False)
                        if not same:
                            why = "ambiguous: several acts of the corpus have this title"
                    else:
                        same = first is None or first.group() in n.numbers
                    for c in chain:
                        for cited, cited_par in _targets(c.group("list"), orders[n.module]):
                            (found if same else other).append(
                                XRef(citing_act, a.id, par, n.module, cited, cited_par, quote, why))
                    chain = []
                elif not (i + 1 < len(segs) and _GAP.fullmatch(text, m.end(), segs[i + 1].start())):
                    chain = []
    return found, other
