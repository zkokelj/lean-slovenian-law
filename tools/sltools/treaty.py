"""The ratifying act's own text, without the treaty it ratifies.

A ratification act ("Zakon o ratifikaciji …") has a few articles of its own:
- Art. 1 ratifies ("Ratificira se Sporazum …").
- Art. 2 announces the treaty text ("Sporazum se v izvirniku v slovenskem in angleškem
  jeziku glasi:*").
- The last articles name who carries it out and when it takes effect.

Between the announcement and those last articles PIS gives the treaty itself, often in two
languages and with its own article numbering ("1. člen", "Article 1"). Only the ratifying act
is parsed. The treaty text is left out: it runs from the element after the announcement to the
run of headers that continues the act's own numbering (3., 4., …) and ends at the article
"Ta zakon začne veljati …". When there is no such article (PIS gives no closing articles and the
text ends inside the treaty), everything after the announcement is left out. Some texts give
the whole act first and the treaty after it; the treaty is left out there too: the act ends with
the article "Ta zakon začne veljati …" and the signature lines after it.
"""
from __future__ import annotations

import re

from sltools.normalize import normalize

# "Ratificira se …", "Ratifica se …" (sic), "S tem zakonom se ratificirajo …"
_RATIFIES = re.compile(r"ratifi", re.I)
# "glasi:", "glasita:", "glasi*:", "glasi(*):", "glasi (*1):", "glasita1:"; the verb left out:
# "Sporazum se v izvirniku v angleškem jeziku in prevodu v slovenskem jeziku:" (ZAKO8918)
_ANNOUNCES = re.compile(r"\bglas(?:i|ita|ijo|e)[\s*()\d:]{0,8}$|\bjeziku:$")
# an act header with the č lost: "1. len" (ZAKO1121)
_LOST_C = re.compile(r"^(\d+)\.\s*len$")
# "Ta zakon začne veljati", "Ta uredba …" (a decree ratifying), typos "Ta zakona", "začne, veljati"
_IN_FORCE = re.compile(r"\b(?:zakona?|uredba)\s+začne,?\s+veljati", re.I)
_PLAIN_HEADER = re.compile(r"^(\d+)\.?\s*člen$")


def _repair_headers(elements: list[dict]) -> list[dict]:
    """The act's own headers as "N. člen" where PIS garbled them: "1. len" (ZAKO1121), or the
    first header "1. člen" tagged napaka (ZAKO610). Only headers before the announcement."""
    out = []
    for e in elements:
        t = normalize(e["vsebina"])
        if e["struktura"] == "clen" and (m := _LOST_C.match(t)):
            e = {**e, "vsebina": f"{m.group(1)}. člen"}
        elif e["struktura"] == "napaka" and t == "1. člen" and not any(
                x["struktura"] == "clen" for x in out):
            e = {**e, "struktura": "clen"}
        out.append(e)
        if e["struktura"] == "odstavek" and _ANNOUNCES.search(t):
            return out + elements[len(out):]
    return elements


def ratifying_part(elements: list[dict]) -> list[dict]:
    """`elements` without the treaty text, for a ratification act; any other act unchanged."""
    repaired = _repair_headers(elements)
    if repaired is not elements:
        cut = _ratifying_part(repaired)
        if cut is not repaired:
            return cut
    return _ratifying_part(elements)


def _ratifying_part(elements: list[dict]) -> list[dict]:
    texts = [normalize(e["vsebina"]) for e in elements]
    headers = [(i, int(m.group(1))) for i, e in enumerate(elements)
               if e["struktura"] == "clen" and (m := _PLAIN_HEADER.match(texts[i]))]
    if len(headers) < 2 or headers[0][1] != 1:
        return elements
    # Art. 1's text, tagged odstavek or (ZAKO723, ZAKO1039) napaka
    first = next((i for i in range(headers[0][0] + 1, len(elements))
                  if elements[i]["struktura"] in ("odstavek", "napaka") and texts[i]), None)
    if first is None or not _RATIFIES.search(texts[first]):
        return elements
    # the announcement: a paragraph of the act's own leading articles 1, 2, … ending in "glasi:"
    announce, own = None, 0
    for i, n in headers:
        if n != own + 1:
            break
        own = n
        nxt = next((h for h, _ in headers if h > i), len(elements))
        hit = next((j for j in range(i + 1, nxt) if elements[j]["struktura"] == "odstavek"
                    and _ANNOUNCES.search(texts[j])), None)
        if hit is not None:
            announce = hit
            break
    if announce is None:
        return elements
    # the act's own closing articles: own+1, own+2, … up to the article "Ta zakon začne veljati …"
    # (a treaty says "Ta pogodba/konvencija začne veljati"); none when PIS gives none (ZAKO5839)
    after = [h for h in headers if h[0] > announce]
    ends = [k for k, (i, _) in enumerate(after)
            if any(_IN_FORCE.search(t) for t in texts[i + 1:(after[k + 1][0] if k + 1 < len(after) else len(texts))])]
    run: list[tuple[int, int]] = []
    if ends:
        for h in reversed(after[:ends[-1] + 1]):
            if run and h[1] != run[0][1] - 1:
                break
            run.insert(0, h)
        while run and run[0][1] != own + 1:
            run.pop(0)
    if not run:
        return elements[:announce + 1]
    # the act ends with that article and its signature lines (napaka: "Št. …", "EPA …", the
    # speaker); a treaty text after it (ZAKO5839 gives the whole act first) is left out too
    last = run[-1][0]
    nxt = next((h for h, _ in headers if h > last), len(elements))
    stop = max(j for j in range(last, nxt) if _IN_FORCE.search(texts[j])) + 1
    while stop < len(elements) and elements[stop]["struktura"] == "napaka":
        stop += 1
    return elements[:announce + 1] + elements[run[0][0]:stop]
