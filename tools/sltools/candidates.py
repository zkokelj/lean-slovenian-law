"""Collect reference candidates for a second reading, with verbatim quotes.

CLI: uv run python -m sltools.candidates
(writes data/reading/refs/candidates.jsonl and data/reading/refs/pending.jsonl)

Candidates that have readings in data/reading/refs/reading-*.jsonl go to candidates.jsonl,
which the second-readings report covers; the rest (acts added since) wait in pending.jsonl.

A candidate is a reference that the mechanical layer flags:
- internal: cites an article not in force by number (not only via a range "N. do M."),
  or an article that does not exist;
- cross-act: cites an article of another act that is not in force;
- relative: "prejšnji člen/odstavek" with nothing before, or a target not in force.
Each carries the citing paragraph and the cited article as quoted, with the PIS element
indexes of the pinned text, so a reader can check the words.
"""
import json
import re

from sltools.gen_lean import ACTS, ROOT, cross_refs
from sltools.normalize import normalize
from sltools.parse import Article, load_elements, parse_act
from sltools.refs import extract_refs
from sltools.relrefs import extract_relative

OUT = ROOT / "data" / "reading" / "refs" / "candidates.jsonl"
PENDING = OUT.parent / "pending.jsonl"
# already read twice: data/reading/art9.jsonl
DONE = {("ZDR1", "9", "222")}


def _elements_of(texts: list[str], elements: list[dict]) -> list[int]:
    """Indexes of the elements whose normalised text contains one of `texts`."""
    norm = [normalize(e["vsebina"]) for e in elements]
    out = []
    for t in texts:
        key = t[:80]
        out.extend(i for i, n in enumerate(norm) if key and key in n)
    return sorted(set(out))


def _par_texts(a: Article, k: int | None = None) -> list[str]:
    pars = a.paragraphs if k is None else [a.paragraphs[k]]
    out = []
    for p in pars:
        out.extend([(f"({p.num}) " if p.num else "") + p.text, *p.items, *p.trailing])
    return out


_HEAD = re.compile(r"^(\d+)\.\s*(?:([a-zčšž]{1,2})\.?\s*)?člen\b")


def _header_elements(art_id: str, elements: list[dict]) -> list[int]:
    """Indexes of the header element(s) "N. člen" of an article outside quotations: the
    first match in the body (notes quote amended articles later)."""
    out = []
    for i, e in enumerate(elements):
        m = _HEAD.match(normalize(e["vsebina"]))
        if m and m.group(1) + (f".{m.group(2)}" if m.group(2) else "") == art_id:
            out.append(i)
            break
    return out


def _span(art_id: str, elements: list[dict]) -> tuple[int, int]:
    """Element range of an article in the body: its header up to the next header."""
    start = (_header_elements(art_id, elements) or [0])[0]
    end = next((i for i in range(start + 1, len(elements))
                if elements[i]["struktura"] == "clen" and _HEAD.match(normalize(elements[i]["vsebina"]))),
               len(elements))
    return start, end


def _quote(label: str, spec, a: Article, elements: list[dict], k: int | None = None) -> dict:
    texts = _par_texts(a, k)
    lo, hi = _span(a.id, elements)
    els = [lo + i for i in _elements_of(texts, elements[lo:hi])] if any(texts) else []
    if k is None or not els:
        els = sorted(set(els) | set(_header_elements(a.id, elements)))
    text = " ".join(texts) or " ".join(normalize(elements[i]["vsebina"]) for i in els)
    return {"para": label, "source": spec.raw.relative_to(ROOT).as_posix(), "elements": els,
            "title": a.title, "status": a.status, "text": text}


def _par_of(a: Article, needle: str) -> int | None:
    for k, p in enumerate(a.paragraphs):
        if any(needle in t for t in [p.text, *p.items, *p.trailing]):
            return k
    return None


def collect() -> list[dict]:
    elements = {s.module: load_elements(s.raw) for s in ACTS}
    acts = {m: parse_act(e) for m, e in elements.items()}
    specs = {s.module: s for s in ACTS}
    byid = {m: {a.id: a for a in act} for m, act in acts.items()}
    out: list[dict] = []

    def add(kind, m, citing, k, words, cm, cited, ck=None):
        a = byid[m][citing]
        q = [_quote(f"{m} {citing}" + (f"({k + 1})" if k is not None else ""), specs[m], a, elements[m], k)]
        if cited in byid[cm]:
            c = byid[cm][cited]
            q.append(_quote(f"{cm} {cited}" + (f"({ck + 1})" if ck is not None else ""), specs[cm], c, elements[cm], ck))
        fid = f"{kind}-{m}-{citing}-{cm}-{cited}" + (f"-p{ck + 1}" if ck is not None else "")
        out.append({"finding": fid, "kind": kind, "citing": f"{m} {citing}", "cited": f"{cm} {cited}",
                    "words": words, "mechanical": "", "quote": q})

    for m, act in acts.items():
        ids = {a.id: a for a in act}
        seen = set()
        for r in extract_refs(act):
            missing = r.cited not in ids
            dead = not missing and ids[r.cited].status != "in_force"
            direct = re.search(r"(?<![\d.])" + re.escape(r.cited) + r"\.", r.quote)
            if (m, r.citing, r.cited) in DONE:
                continue
            if (missing or (dead and direct)) and (r.citing, r.cited) not in seen:
                seen.add((r.citing, r.cited))
                a = ids[r.citing]
                add("internal", m, r.citing, _par_of(a, r.quote), r.quote, m, r.cited)
                if missing:
                    notes = _header_elements(r.cited, elements[m])
                    out[-1]["mechanical"] = ("cited article is not in the body; the NPB has it only in the "
                                             "notes (original transitional provisions)" if notes
                                             else "cited article does not exist")
                    if notes:
                        i = notes[0]
                        out[-1]["quote"].append({
                            "para": f"{m} {r.cited} (notes)", "source": specs[m].raw.relative_to(ROOT).as_posix(),
                            "elements": list(range(max(0, i - 2), i + 6)),
                            "text": " ".join(normalize(e["vsebina"]) for e in elements[m][max(0, i - 2):i + 6])})
                else:
                    out[-1]["mechanical"] = f"cited article is {ids[r.cited].status}"
    found, _ = cross_refs(ACTS, elements, acts)
    seen = set()
    for r in found:
        c = byid[r.cited_act].get(r.cited)
        if c and c.status != "in_force" and (r.citing_act, r.citing, r.cited_act, r.cited) not in seen:
            seen.add((r.citing_act, r.citing, r.cited_act, r.cited))
            add("cross", r.citing_act, r.citing, _par_of(byid[r.citing_act][r.citing], r.quote), r.quote,
                r.cited_act, r.cited)
            out[-1]["mechanical"] = f"cited article is {c.status}"
    for m, act in acts.items():
        seen = set()
        for r in extract_relative(act):
            if not r.problem or (r.citing, r.citing_par, r.unit) in seen:
                continue
            seen.add((r.citing, r.citing_par, r.unit))
            if r.unit == "article":
                add("relative", m, r.citing, r.citing_par, r.quote, m, r.targets[-1])
            else:
                tk = r.targets[-1] if r.targets else None
                add("relative", m, r.citing, r.citing_par, r.quote, m, r.citing if tk is not None else "-", tk)
            out[-1]["mechanical"] = r.problem
    return out


def split(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """(candidates with readings, candidates still waiting for a reading)."""
    read = {json.loads(line)["finding"] for f in OUT.parent.glob("reading-*.jsonl")
            for line in f.read_text(encoding="utf-8").splitlines()}
    return [r for r in rows if r["finding"] in read], [r for r in rows if r["finding"] not in read]


def jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def main() -> None:
    done, pending = split(collect())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(jsonl(done), encoding="utf-8")
    PENDING.write_text(jsonl(pending), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(done)} candidates with readings)")
    print(f"wrote {PENDING.relative_to(ROOT)} ({len(pending)} candidates waiting for a reading)")


if __name__ == "__main__":
    main()
