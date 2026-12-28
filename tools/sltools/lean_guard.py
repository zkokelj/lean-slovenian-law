"""Check the Lean sources against the project's rules: core Lean only, no `sorry`, no axioms of
our own, no `native_decide`.

CLI: uv run python -m sltools.lean_guard [folder or file …]   (default: SlLaw, SlLaw.lean, lakefile.lean)

Reads the text, so it also covers files that no build imports. `tools/AxiomAudit.lean` asks the
kernel side of the same question: which axioms the compiled theorems rest on.
"""
import re
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ("SlLaw", "SlLaw.lean", "lakefile.lean")

_IN_CODE = re.compile(r'"(?:\\.|[^"\\])*"|--[^\n]*|/-', re.S)
_IN_COMMENT = re.compile(r"/-|-/")
_RULES = [
    ("sorry", re.compile(r"\b(?:sorry|sorryAx|admit)\b")),
    ("native_decide", re.compile(r"\bnative_decide\b|\bofReduceBool\b|\bofReduceNat\b|\btrustCompiler\b|\+native\b")),
    ("axiom", re.compile(r"(?<![\w.#])axiom\b")),
    ("import outside core and SlLaw", re.compile(
        r"^\s*(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?(?!(?:SlLaw|Init|Std|Lean|Lake)(?:\.|\s|$)).*", re.M)),
    ("dependency", re.compile(r"^\s*require\b.*", re.M)),
]


def code_only(src: str) -> str:
    """`src` with comments (nested ones too) and string literals blanked; lines keep their numbers."""
    out, pos, depth = [], 0, 0
    while m := (_IN_COMMENT if depth else _IN_CODE).search(src, pos):
        if depth == 0:
            out.append(src[pos:m.start()])
        out.append("\n" * src.count("\n", m.start() if depth == 0 else pos, m.end()))
        depth += {"/-": 1, "-/": -1}.get(m.group(), 0)
        pos = m.end()
    return "".join(out) + (src[pos:] if depth == 0 else "")


def violations(src: str) -> list[tuple[int, str, str]]:
    """(line, rule, offending text) for each breach in one Lean source."""
    code = code_only(src)
    return sorted((code.count("\n", 0, m.start() + len(m.group()) - len(m.group().lstrip())) + 1, rule, m.group().strip())
                  for rule, pat in _RULES for m in pat.finditer(code))


def lean_files(paths: Iterable[Path]) -> list[Path]:
    return sorted(f for p in paths for f in (p.rglob("*.lean") if p.is_dir() else [p]))


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or [ROOT / d for d in DEFAULT]
    missing = [p for p in paths if not p.exists()]
    files = lean_files(p for p in paths if p.exists())
    bad = [(f, *v) for f in files for v in violations(f.read_text(encoding="utf-8"))]
    for p in missing:
        print(f"{p}: not found")
    for f, line, rule, text in bad:
        print(f"{f}:{line}: {rule}: {text}")
    print(f"checked {len(files)} Lean files: {len(bad)} violations")
    return 1 if bad or missing or not files else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
