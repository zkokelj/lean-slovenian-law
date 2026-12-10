"""Trace the status of Arts. 9(3), 181 and 222 across the pinned ZDR-1 consolidated texts.

Works on the raw PIS element lists, not on parse_act: older texts carry amending-act
tails whose quoted article headers (e.g. "»222. člen") must not be read as the act's own.
"""
import re
from pathlib import Path

from sltools.normalize import normalize
from sltools.parse import load_elements

_HEADER = re.compile(r"^(\d+)\.(?:([a-zčšž])\.?)?\s*člen")
_FILE = re.compile(r"^zdr1_(?:(osnovni)|npb(\d+))(?:_\d+)?\.json$")


def label_of(path: Path) -> str:
    """'zdr1_osnovni_….json' -> 'Osnovni'; 'zdr1_npb02_….json' -> 'NPB 2'."""
    m = _FILE.match(Path(path).name)
    if not m:
        raise ValueError(f"not a ZDR-1 text file name: {Path(path).name}")
    return "Osnovni" if m.group(1) else f"NPB {int(m.group(2))}"


def _texts(elements: list[dict]) -> list[tuple[str, str]]:
    return [(e["struktura"], normalize(e["vsebina"] or "")) for e in elements]


def _header_at(texts: list[tuple[str, str]], art: str) -> int | None:
    """Index of the act's own header for article ``art`` ("222. člen", possibly with an inline title)."""
    for i, (kind, t) in enumerate(texts):
        m = _HEADER.match(t)
        if kind == "clen" and m and m.group(1) == art and not m.group(2):
            return i
    return None


def _title_after(texts: list[tuple[str, str]], art: str) -> tuple[str, str]:
    """(header text, text of the element after it); empty strings if the header is missing."""
    i = _header_at(texts, art)
    if i is None or i + 1 >= len(texts):
        return "", ""
    return texts[i][1], texts[i + 1][1]


def _art9_par3(texts: list[tuple[str, str]]) -> str:
    i = _header_at(texts, "9")
    if i is None:
        return ""
    for kind, t in texts[i + 1:]:
        if kind == "clen" and _HEADER.match(t):
            break
        if t.startswith("(3) "):
            return t
    return ""


def art9_par3(elements: list[dict]) -> str:
    """Normalised text of Art. 9(3), or "" if not found."""
    return _art9_par3(_texts(elements))


def pzf_note_222(elements: list[dict]) -> str:
    """The tail note saying PZ-F changes Art. 222, joined with the two quoted header elements; "" if absent."""
    texts = _texts(elements)
    for i, (_, t) in enumerate(texts):
        if "PZ-F" in t and "spreminja 222" in t:
            return " ".join(t for _, t in texts[i:i + 3])
    return ""


def version_status(elements: list[dict], label: str) -> dict:
    texts = _texts(elements)
    h222, t222 = _title_after(texts, "222")
    _, t181 = _title_after(texts, "181")
    return {
        "label": label,
        "art222_in_body": t222 == "(dodatek za delovno dobo)" and "prenehal veljati" not in h222,
        "pzf_note_on_222": any("PZ-F" in t and "spreminja 222" in t for _, t in texts),
        "art9_lists_222": bool(re.search(r"\b222\. člena tega zakona", _art9_par3(texts))),
        "art181_struck": t181 == "(črtan)",
    }


def pinned_paths(raw: Path) -> list[Path]:
    """The 15 pinned texts in order: data/raw/npb/* (Osnovni, NPB 1..13), then data/raw/zdr1_npb14.json."""
    def key(p: Path) -> int:
        lab = label_of(p)
        return 0 if lab == "Osnovni" else int(lab.split()[1])
    return sorted(Path(raw).glob("npb/*.json"), key=key) + [Path(raw) / "zdr1_npb14.json"]


def article_status_history(paths: list[Path]) -> list[dict]:
    """One status dict per file, in the order given."""
    return [version_status(load_elements(p), label_of(p)) for p in paths]


def render_table(history: list[dict]) -> str:
    cols = ["art222_in_body", "pzf_note_on_222", "art9_lists_222", "art181_struck"]
    rows = ["| Version | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for h in history:
        rows.append(f"| {h['label']} | " + " | ".join("yes" if h[c] else "no" for c in cols) + " |")
    return "\n".join(rows)
