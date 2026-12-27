"""Print an article of a pinned act with the PIS element index of each element.

CLI: uv run python -m sltools.show <MODULE> <article> [<article> …]
     uv run python -m sltools.show ZDR1 88 89
     uv run python -m sltools.show ZDR1 --grep "prejšnjega odstavka"   (elements containing the words)
Modules: the folder names under SlLaw/Gen (ZDR1, ZGD1, ZTFI1, …). Quoted text (»…«) and the
notes after the last article are printed too: they are part of the pinned text.
"""
import sys

from sltools.gen_lean import ACTS
from sltools.normalize import normalize
from sltools.parse import load_elements, split_header


def main(argv: list[str]) -> None:
    spec = next(s for s in ACTS if s.module == argv[0])
    els = load_elements(spec.raw)
    norm = [normalize(e["vsebina"]) for e in els]
    if argv[1] == "--grep":
        for i, t in enumerate(norm):
            if argv[2] in t:
                print(f"[{i}] {els[i]['struktura']}: {t}")
        return
    for want in argv[1:]:
        start = None
        for i, t in enumerate(norm):
            head = split_header(t)
            if head and head[0] == want:
                start = i
                break
        if start is None:
            print(f"{argv[0]} {want}: no header found")
            continue
        print(f"=== {argv[0]} {want} ({spec.raw.name})")
        for i in range(start, len(els)):
            if i > start + 1 and els[i]["struktura"] == "clen" and split_header(norm[i].removeprefix("»").lstrip()):
                break
            print(f"[{i}] {els[i]['struktura']}: {norm[i]}")


if __name__ == "__main__":
    main(sys.argv[1:])
