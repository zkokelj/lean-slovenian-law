"""Relative references: "prejšnji člen", "prejšnjega odstavka", "prejšnjih dveh odstavkov".

A relative reference to an article cites the article(s) right before the citing one in
document order (Art. 67.a's "prejšnji člen" is Art. 67), except that an unlettered article skips
articles inserted later: in Art. 11, "prejšnji člen" is Art. 10 even when 10.a and 10.b exist. One to a paragraph cites the
paragraph(s) right before the one it stands in (items and trailing text belong to their
paragraph). A plural without a number ("prejšnjih odstavkov") cites all earlier paragraphs;
for articles it is left unresolved (the text does not say how many).

Two kinds of result are worth a look: a reference with nothing before it ("prejšnji
odstavek" in a first paragraph), and one whose target is no longer in force (the article
before is "(prenehal veljati)", the paragraph before reads "(črtan)").
"""
import re
from dataclasses import dataclass

from sltools.parse import Article
from sltools.refs import _texts

_COUNT = {"dveh": 2, "dvema": 2, "treh": 3, "tremi": 3, "štirih": 4, "petih": 5}
_REL = re.compile(
    r"\b[Pp]rejšnj(?P<end>\w*)\s+(?:(?P<count>dveh|dvema|treh|tremi|štirih|petih)\s+)?"
    r"(?P<unit>odstav\w*|člen\w*)")
_PAR_STATUS = re.compile(r"^\(?(prenehal\w* veljati|črtan\w*|razveljavljen\w*)\)?\.?$")


@dataclass
class RelRef:
    citing: str
    citing_par: int  # 0-based index of the paragraph the reference stands in
    unit: str  # "article" or "paragraph"
    targets: list[str] | list[int]  # article ids, or 0-based paragraph indexes
    quote: str
    problem: str  # "" when the targets exist and are in force


def _how_many(m: re.Match) -> int | None:
    """How many units back: from "dveh"/"treh"…, from a dual ("prejšnjima odstavkoma"), 1 for
    a singular noun ("odstavka", "členom"), None for a plural without a number
    ("prejšnjih odstavkov", "prejšnje odstavke", "prejšnji odstavki")."""
    if m.group("count"):
        return _COUNT[m.group("count")]
    noun = m.group("unit")
    if noun.endswith("oma") or m.group("end") == "ima":
        return 2
    if re.fullmatch(r"(?:odstavk|člen)(?:ov|ih|e|i)", noun) or m.group("end") in ("ih", "imi"):
        return None
    return 1


def _counts_before(earlier: str, citing: str) -> bool:
    """Whether "prejšnji člen" in `citing` can mean `earlier`. An article inserted later (10.a, 10.b)
    does not shift it in the unlettered article after it: Art. 11's previous article stays Art. 10
    (ZTuj-2). Nor does one with a letter before its number: "a16.c" was added after 16.c."""
    if citing.isdigit():
        return earlier.isdigit()
    return not citing[0].isdigit() or earlier[0].isdigit()


def extract_relative(act: list[Article]) -> list[RelRef]:
    out: list[RelRef] = []
    for i, a in enumerate(act):
        texts = []
        for k, p in enumerate(a.paragraphs):
            texts.extend((k, t) for t in [p.text, *p.items, *p.trailing])
        unq = [t for _, t in _texts(a)]  # quotes blanked, same order as `texts`
        for (k, _), text in zip(texts, unq):
            for m in _REL.finditer(text):
                n = _how_many(m)
                quote = m.group()
                if m.group("unit").startswith("člen"):
                    if n is None:
                        continue
                    pool = [b for b in act[:i] if _counts_before(b.id, a.id)]
                    before = pool[max(0, len(pool) - n):]
                    problem = ""
                    if len(before) < n:
                        problem = "no article before"
                    elif any(b.status != "in_force" for b in before):
                        problem = "article before not in force: " + ", ".join(
                            f"{b.id} ({b.status})" for b in before if b.status != "in_force")
                    out.append(RelRef(a.id, k, "article", [b.id for b in before], quote, problem))
                else:
                    pars = list(range(k)) if n is None else list(range(max(0, k - n), k))
                    problem = ""
                    if not pars or (n is not None and len(pars) < n):
                        problem = "no paragraph before"
                    else:
                        dead = [j for j in pars if _PAR_STATUS.match(a.paragraphs[j].text.strip())]
                        if dead and len(dead) == len(pars):
                            problem = "paragraph before not in force: " + "; ".join(
                                a.paragraphs[j].text.strip() for j in dead)
                    out.append(RelRef(a.id, k, "paragraph", pars, quote, problem))
    return out
