import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KERNEL = ROOT / "SlLaw" / "Logic" / "Kernel"
COMMIT = "07d1dc154aefdea4e156a0fdb794ed8ac71d43cc"


def kernel_files():
    files = sorted(KERNEL.glob("*.lean"))
    assert files, "no vendored kernel files"
    return files


def test_vendored_headers():
    for f in kernel_files():
        head = f.read_text(encoding="utf-8")[:600]
        assert "lexifina/lean-us-law" in head, f
        assert COMMIT in head, f
        assert "CC0-1.0" in head, f


def test_third_party_lists_files():
    text = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")
    for f in kernel_files():
        line = next((l for l in text.splitlines() if f.name in l), None)
        assert line is not None, f.name
        assert re.search(r"\b[0-9a-f]{40}\b", line), f.name


def test_no_forbidden():
    for f in (ROOT / "SlLaw").rglob("*.lean"):
        t = f.read_text(encoding="utf-8")
        assert "sorry" not in t, f
        assert "native_decide" not in t, f
        assert not re.search(r"^\s*axiom\s", t, re.M), f
