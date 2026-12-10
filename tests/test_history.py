from pathlib import Path

import pytest

from sltools.history import art9_par3, article_status_history, label_of, pinned_paths, pzf_note_222
from sltools.parse import load_elements

ROOT = Path(__file__).resolve().parent.parent
PATHS = pinned_paths(ROOT / "data" / "raw")
LABELS = ["Osnovni"] + [f"NPB {n}" for n in range(1, 15)]


@pytest.fixture(scope="module")
def history():
    return article_status_history(PATHS)


def test_labels(history):
    assert [h["label"] for h in history] == LABELS


def test_label_of():
    assert label_of(Path("zdr1_osnovni_11435208.json")) == "Osnovni"
    assert label_of(Path("zdr1_npb02_10924029.json")) == "NPB 2"
    assert label_of(Path("zdr1_npb14.json")) == "NPB 14"


def test_art222_in_body(history):
    got = {h["label"]: h["art222_in_body"] for h in history}
    want = {lab: lab not in ("NPB 13", "NPB 14") for lab in LABELS}
    assert got == want


def test_pzf_note_on_222(history):
    got = {h["label"]: h["pzf_note_on_222"] for h in history}
    want = {lab: lab in [f"NPB {n}" for n in range(2, 13)] for lab in LABELS}
    assert got == want


def test_art9_lists_222(history):
    assert all(h["art9_lists_222"] for h in history)


def test_art181_struck(history):
    got = {h["label"]: h["art181_struck"] for h in history}
    want = {lab: lab in ("NPB 12", "NPB 13", "NPB 14") for lab in LABELS}
    assert got == want


def test_art223_in_body(history):
    got = {h["label"]: h["art223_in_body"] for h in history}
    want = {lab: lab not in ("NPB 13", "NPB 14") for lab in LABELS}
    assert got == want


def test_pzf_note_on_223(history):
    got = {h["label"]: h["pzf_note_on_223"] for h in history}
    want = {lab: lab in [f"NPB {n}" for n in range(2, 13)] for lab in LABELS}
    assert got == want


def test_art222_text_original(history):
    got = {h["label"]: h["art222_text_original"] for h in history}
    want = {lab: lab not in ("NPB 13", "NPB 14") for lab in LABELS}
    assert got == want


def test_keys(history):
    for h in history:
        assert set(h) == {"label", "art222_in_body", "art222_text_original", "pzf_note_on_222",
                          "art223_in_body", "pzf_note_on_223", "art9_lists_222", "art181_struck"}


def test_art9_par3_unchanged():
    texts = {art9_par3(load_elements(p)) for p in PATHS}
    assert texts == {
        "(3) Ne glede na določbo prejšnjega odstavka se lahko v primerih iz 33., 54., 59., 94., 120., "
        "132., 144., 158., 172. in 222. člena tega zakona s kolektivno pogodbo določi tudi drugače."
    }


def test_pinned_paths_order():
    assert [p.name for p in PATHS][:3] == [
        "zdr1_osnovni_11435208.json", "zdr1_npb01_11468167.json", "zdr1_npb02_10924029.json"]
    assert [p.name for p in PATHS][-2:] == ["zdr1_npb13_9350787.json", "zdr1_npb14.json"]


def test_pzf_note_222():
    assert pzf_note_222(load_elements(PATHS[12])) == (
        "Zakon o spremembah in dopolnitvah Pomorskega zakonika – PZ-F (Uradni list RS, št. 33/16) "
        "spreminja 222. člen zakona tako, da se glasi: »222. člen (prenehal veljati)«;")
    assert pzf_note_222(load_elements(PATHS[13])) == ""
