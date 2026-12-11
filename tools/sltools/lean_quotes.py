"""Read `(id, site, quote)` string tables out of Lean source files.

A table is a Lean definition of the form

    def <name> : List (String × String × String) := [
      ("id", "site", "quote"),
      ...
    ]

The reader is a small scanner, not a Lean parser: it finds `def <name>`, then collects the string
literals up to the list's closing bracket, skipping `--` line comments and `/- ... -/` block comments.
"""
import re
from pathlib import Path

_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}


def _scan(src: str, start: int, stop_at_bracket: bool) -> tuple[list[str], int]:
    """Collect Lean string literals from ``src[start:]``. With ``stop_at_bracket``, stop at the `]`
    that closes the first `[` met. Returns the strings and the index where scanning stopped."""
    out: list[str] = []
    depth = 0
    i, n = start, len(src)
    while i < n:
        c = src[i]
        if src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if src.startswith("/-", i):
            j = src.find("-/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == '"':
            buf: list[str] = []
            i += 1
            while i < n and src[i] != '"':
                if src[i] == "\\":
                    nxt = src[i + 1]
                    if nxt not in _ESCAPES:
                        raise ValueError(f"unsupported Lean string escape \\{nxt} at {i}")
                    buf.append(_ESCAPES[nxt])
                    i += 2
                else:
                    buf.append(src[i])
                    i += 1
            if i >= n:
                raise ValueError("unterminated string literal")
            out.append("".join(buf))
            i += 1
            continue
        if stop_at_bracket:
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    return out, i
        i += 1
    if stop_at_bracket:
        raise ValueError("unterminated list")
    return out, i


def lean_strings(src: str) -> list[str]:
    """Every string literal in ``src``, comments skipped."""
    return _scan(src, 0, stop_at_bracket=False)[0]


def read_table(path: Path, name: str) -> list[tuple[str, str, str]]:
    """The `(id, site, quote)` rows of the table ``name`` in the Lean file ``path``."""
    src = Path(path).read_text(encoding="utf-8")
    m = re.search(rf"^def {re.escape(name)}\b[^\[]*:=\s*\[", src, re.M)
    if not m:
        raise KeyError(f"{name} not found in {Path(path).name}")
    strings, _ = _scan(src, m.end() - 1, stop_at_bracket=True)
    if len(strings) % 3:
        raise ValueError(f"{name}: {len(strings)} strings, not a multiple of 3")
    return [tuple(strings[k:k + 3]) for k in range(0, len(strings), 3)]
