import pytest

from sltools.lean_guard import main, violations

CLEAN = '''import SlLaw.Kernel.Basic
import Std.Data.HashMap
/-- No `sorry`, no axiom, /- nested: native_decide -/ and import Mathlib are only words here. -/
theorem t : 1 = 1 := by decide -- sorry
def s := "a \\" sorry axiom native_decide"
def axioms := 1
#print axioms t
'''


def test_clean_source():
    assert violations(CLEAN) == []


@pytest.mark.parametrize("line, rule", [
    ("theorem x : False := sorry", "sorry"),
    ("theorem x : False := by admit", "sorry"),
    ("theorem x : 2 = 2 := by native_decide", "native_decide"),
    ("theorem x : 2 = 2 := by decide +native", "native_decide"),
    ("axiom x : False", "axiom"),
    ("@[simp] private axiom x : False", "axiom"),
    ("import Mathlib", "import outside core and SlLaw"),
    ("import Mathlib.Tactic", "import outside core and SlLaw"),
    ("public import Batteries.Data.List", "import outside core and SlLaw"),
    ('require mathlib from git "https://example.org"', "dependency"),
])
def test_planted_violation(tmp_path, line, rule):
    assert [(n, r) for n, r, _ in violations(CLEAN + line + "\n")] == [(8, rule)]
    planted = tmp_path / "Planted.lean"
    planted.write_text(CLEAN + line + "\n", encoding="utf-8")
    assert main([str(tmp_path)]) == 1
    planted.write_text(CLEAN, encoding="utf-8")
    assert main([str(tmp_path)]) == 0


def test_nothing_to_check_is_a_failure(tmp_path):
    assert main([str(tmp_path)]) == 1
    assert main([str(tmp_path / "gone")]) == 1


def test_repository():
    assert main([]) == 0
