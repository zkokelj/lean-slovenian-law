"""Seeded sample of articles that mention EU law, for measuring the extractor by hand.

    uv run python -m sltools.euref_sample show [--seed N] [--size N]    # print for reading
    uv run python -m sltools.euref_sample show --saved seed2             # print a saved sample again
    uv run python -m sltools.euref_sample score                          # recall and precision

`show` draws articles by a broad word search that does not use the extractor, and prints each text
that has such a word, with the extracted citations marked: ⟦CELEX a.6 role|words⟧, and ⟪words⟫ for
those listed as unresolved. The reading is kept in `data/eu/refs/sample.json`: for each article of a
sample the citations it should give (CELEX, articles, role), and what the extractor scored when the
sample was read. `score` compares the current extractor with that reading.
"""
import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

from sltools.euref import EuCitation, Unresolved, _texts, extract_eu
from sltools.euref_gen import eu_acts, corpus_citations
from sltools.parse import Article

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data" / "eu" / "refs" / "sample.json"
# broad on purpose; a "uredba" of the Slovenian government is let in and read as not EU
MENTION = re.compile(r"[Dd]irektiv|[Uu]redb|\b(?:EU|ES|EGS|EEC|EC|EGP|Euratom|EURATOM|ESPJ|PNZ|SZVP|PDEU|PEU|GDPR)\b"
                     r"|\bEvropsk\w+ (?:unij|skupnost|komisij|parlament)|\bUL [LC]\b|[Pp]ravn\w+ red\w* (?:EU|Unije|Skupnosti)")


def frame() -> dict[tuple[str, int], Article]:
    """Every article that mentions EU law, by (citing act, position of the article)."""
    return {(m, k): a for m, act in eu_acts() for k, a in enumerate(act)
            if any(MENTION.search(t.text) for t in _texts([a]))}


def draw(seed: int, size: int) -> list[tuple[str, int]]:
    return sorted(random.Random(seed).sample(sorted(frame()), size))


def marked(text: str, items: list[EuCitation | Unresolved]) -> str:
    """`text` with each citation marked in place."""
    out, pos = [], 0
    for c in sorted(items, key=lambda c: (c.pos[1], len(c.quote))):
        s, e = c.pos[1], c.pos[1] + len(c.quote)
        out.append(text[pos:s])
        if isinstance(c, Unresolved):
            out.append(f"⟪{text[max(s, pos):e]}⟫")
        else:
            arts = f" a.{','.join(c.arts)}" if c.arts else ""
            via = "" if c.via == "number" else f" {c.via}"
            out.append(f"⟦{c.celex}{arts} {c.role}{via}|{text[max(s, pos):e]}⟧")
        pos = max(pos, e)
    return "".join(out) + text[pos:]


def saved(name: str) -> list[tuple[str, int]]:
    """The articles of a saved sample, found again by their ids."""
    acts = dict(eu_acts())
    keys = [(x["act"], x["article"]) for x in json.loads(SAMPLE.read_text(encoding="utf-8"))["samples"][name]["articles"]]
    return [(m, k) for m, i in keys for k, a in enumerate(acts[m]) if a.id == i]


def show(chosen: list[tuple[str, int]]) -> None:
    acts = dict(eu_acts())
    for n, (m, k) in enumerate(chosen, 1):
        a = acts[m][k]
        found, left = extract_eu(m, acts[m])
        offset = sum(1 for _ in _texts(acts[m][:k]))
        texts = list(_texts([a]))
        print(f"\n#{n} {m} {a.id}")
        for i, t in enumerate(texts, offset):
            here = [c for c in [*found, *left] if c.pos[0] == i]
            if here or MENTION.search(t.text):
                print(f"  ({t.par}) {marked(t.text, here)}")


def _prf(want: Counter, got: Counter) -> dict:
    hit = (want & got).total()
    return {"read": want.total(), "extracted": got.total(), "right": hit,
            "recall": round(hit / want.total(), 4), "precision": round(hit / got.total(), 4)}


def score() -> dict:
    """Per saved sample: citations by act, cited articles, and citations by act and role."""
    found, _ = corpus_citations()
    out = {}
    for name, sample in json.loads(SAMPLE.read_text(encoding="utf-8"))["samples"].items():
        keys = {(x["act"], x["article"]) for x in sample["articles"]}
        want = [((x["act"], x["article"]), c, tuple(arts), role) for x in sample["articles"] for c, arts, role in x["citations"]]
        got = [((r.act, r.citing), r.celex, r.arts, r.role) for r in found if (r.act, r.citing) in keys]
        out[name] = {
            "citations": _prf(Counter((k, c) for k, c, _, _ in want), Counter((k, c) for k, c, _, _ in got)),
            "cited articles": _prf(Counter((k, c, a) for k, c, arts, _ in want for a in arts),
                                   Counter((k, c, a) for k, c, arts, _ in got for a in arts)),
            "with role": _prf(Counter((k, c, o) for k, c, _, o in want), Counter((k, c, o) for k, c, _, o in got))}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["show", "score"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--size", type=int, default=0)
    ap.add_argument("--saved", help="name of a sample in sample.json")
    a = ap.parse_args()
    if a.what == "show":
        show(saved(a.saved) if a.saved else draw(a.seed, a.size))
    else:
        print(json.dumps(score(), indent=1))


if __name__ == "__main__":
    main()
