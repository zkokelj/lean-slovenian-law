from pathlib import Path

import pytest

from sltools.normalize import normalize
from sltools.parse import load_elements, parse_act

RAW = Path(__file__).resolve().parent.parent / "data" / "raw" / "zdr1_npb14.json"


@pytest.fixture(scope="module")
def act():
    return parse_act(load_elements(RAW))


def by_id(act, art_id):
    return next(a for a in act if a.id == art_id)


def test_article_count(act):
    assert len(act) == 243


def test_lettered(act):
    ids = [a.id for a in act]
    assert [i for i in ids if "." in i] == ["65.a", "67.a", "67.b", "141.a", "142.a", "167.a", "168.a", "189.a", "189.b", "217.a", "217.b", "217.c", "217.č"]


def test_repealed(act):
    assert [a.id for a in act if a.status == "repealed"] == ["218", "219", "220", "221", "222", "223"]


def test_struck(act):
    assert [a.id for a in act if a.status == "struck"] == ["181"]


def test_titles(act):
    assert by_id(act, "94").title == "(minimalni odpovedni roki)"


def test_art94_trailing(act):
    p = {p.num: p for p in by_id(act, "94").paragraphs}
    assert p[2].trailing == ["S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni."]
    assert len(p[3].trailing) == 2 and p[3].trailing[0].startswith("Nad dve leti") and p[3].trailing[1].startswith("Nad 25 let")


def test_all_napaka_kept(act):
    assert sum(len(p.trailing) for a in act for p in a.paragraphs) == 9  # 12 napaka, 3 whitespace-only


def test_midsentence_napaka(act):
    assert any(t.startswith("je dolžan izdelati program") for p in by_id(act, "98").paragraphs for t in p.trailing)


def test_chapter(act):
    assert by_id(act, "217").chapter.startswith("IX.")


def test_normalize():
    assert normalize("94. člen<div>(prenehal veljati)</div>") == "94. člen (prenehal veljati)"
