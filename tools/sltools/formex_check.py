"""Cross-checks of a pinned EU act. Differences are printed, not resolved.

    uv run python -m sltools.formex_check                       Slovenian against English Formex
    uv run python -m sltools.formex_check --lean-eu-law DIR     also against a clone of
                                                                GustavFredrikson/lean-eu-law

The clone is only read as text; nothing in it is run.
"""
import argparse
import re
from collections import Counter
from pathlib import Path

from sltools.formex import EuDoc, Path_, load_dir, show_path
from sltools.formex_lean import ACTS
from sltools.formex_refs import extract

SLUGS = {"32019L1152": "transparent-working-conditions-directive"}
_TOKEN = re.compile(r"\d+[a-z]?|\([a-z]{1,5}\)")


def structure(doc: EuDoc) -> dict[str, object]:
    """What must be equal in every language: positions, printed labels, chapters, recital numbers."""
    out: dict[str, object] = {
        "articles": [a.id for a in doc.articles],
        "divisions": [(d.level, d.label.split()[-1], d.articles) for d in doc.divisions],
        "recitals": [n for n, _ in doc.recitals],
        "annexes": len(doc.annexes),
        "footnotes": doc.notes,
    }
    for a in doc.articles:
        out[f"art. {a.id}"] = [(pos, addr, u.printed, len(u.texts)) for pos, addr, u in a.walk()]
    return out


def number_tokens(doc: EuDoc) -> dict[str, Counter]:
    """Numbers and point labels in the text of each unit and recital. Languages order words
    differently but cite the same numbers, so a wrong number in one of them shows up."""
    out = {f"recital {n}": Counter(_TOKEN.findall(t)) for n, t in doc.recitals}
    for a in doc.articles:
        for addr, u in [((), a), *((x, u) for _, x, u in a.walk())]:
            out[show_path(a.id, addr)] = Counter(_TOKEN.findall(" ".join(u.texts)))
    return out


def compare(a: dict, b: dict) -> list[tuple[str, object, object]]:
    return [(k, a.get(k), b.get(k)) for k in dict.fromkeys([*a, *b]) if a.get(k) != b.get(k)]


def lean_eu_law(clone: Path, slug: str) -> tuple[dict[str, list[str]], set[tuple[str, str, str]]]:
    """Units per article, and internal references as (citing article, its unit, cited article and unit)."""
    arts: dict[str, list[str]] = {}
    for f in sorted(clone.glob("EuLaw/S/*/P*.lean")):
        for m in re.finditer(rf"def «{re.escape(slug)}»\.a\d+ : Art := ⟨\"([^\"]*)\", \.\w+, \[(.*?)\]⟩",
                             f.read_text(encoding="utf-8")):
            arts[m[1]] = re.findall(r'\("([^"]+)"', m[2])
    loc = rf'⟨[\w.]+, \d+, "{re.escape(slug)}", (?:some \d+|none), "([^"]*)", "([^"]*)", (?:some \d+|none)⟩'
    refs = set()
    for f in sorted(clone.glob("EuLaw/R/*.lean")):
        for m in re.finditer(rf"⟨{loc}, {loc}⟩", f.read_text(encoding="utf-8")):
            refs.add((m[1], m[2], m[3] + ("/" + m[4] if m[4] else "")))
    return arts, refs


def their_path(path: Path_) -> str:
    """Our address in lean-eu-law's notation, where it has one: an article without numbered
    paragraphs has "p-1", and nested points are kept nested here."""
    if not path or path[0][0] != "par":
        path = (("par", 1, ""),) + path
    names = {"par": "p", "sub": "sp", "point": "pt", "indent": "ind"}
    return "/".join(f"{names[s[0]]}-{s[1]}" + (s[2] if s[0] == "par" else "") for s in path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lean-eu-law", type=Path, metavar="DIR")
    clone = ap.parse_args().lean_eu_law
    for spec in ACTS:
        sl, en = load_dir(spec.folder / "sl"), load_dir(spec.folder / "en")
        print(f"== {spec.name}: Slovenian against English")
        for title, f in (("structure", structure), ("numbers in the text", number_tokens)):
            diff = compare(f(sl), f(en))
            print(f"{title}: {len(diff)} differences")
            for k, x, y in diff:
                print(f"  {k}\n    sl {x}\n    en {y}")
        if not clone:
            continue
        print(f"== {spec.name}: this repository against lean-eu-law")
        arts, refs = lean_eu_law(clone, SLUGS[spec.celex])
        print(f"articles: {len(sl.articles)} here, {len(arts)} there; only in one: "
              f"{sorted({a.id for a in sl.articles} ^ set(arts))}")
        for a in sl.articles:
            ours = [their_path(addr) for _, addr, _ in a.walk()] or ["p-1"]
            theirs = arts.get(a.id, [])
            if set(ours) != set(theirs):
                print(f"  art. {a.id}: only here {[x for x in ours if x not in theirs]}; "
                      f"only there {[x for x in theirs if x not in ours]}")
        found = extract(sl).internal
        by_article = {(r.citing, r.cited) for r in found if r.form == "absolute"}
        theirs_by_article = {(a, b.split("/")[0]) for a, _, b in refs}
        print(f"internal references: {len(found)} here, {len(refs)} there "
              f"({sum('/' in b for _, _, b in refs)} of them with a paragraph or point)")
        print(f"  pairs of articles, named explicitly: {len(by_article)} here, {len(theirs_by_article)} there")
        print(f"  only here: {sorted(by_article - theirs_by_article, key=lambda x: tuple(map(int, x)))}")
        print(f"  only there: {sorted(theirs_by_article - by_article)}")


if __name__ == "__main__":
    main()
