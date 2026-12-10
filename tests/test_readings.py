import json
from pathlib import Path

import pytest

from sltools.readings import agreed, load_readings


def _write(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


R1 = {"finding": "f1", "reader": "reading-1", "verdict": "encoding as above"}


def test_agree(tmp_path):
    _write(tmp_path / "a.jsonl", [R1, {"finding": "f1", "reader": "reading-2", "verdict": "agree"}])
    assert agreed(load_readings(tmp_path), "f1") is True


def test_disagree(tmp_path):
    _write(tmp_path / "a.jsonl", [R1, {"finding": "f1", "reader": "reading-2", "verdict": "disagree"}])
    assert agreed(load_readings(tmp_path), "f1") is False


def test_agree_and_unsure(tmp_path):
    _write(tmp_path / "a.jsonl", [R1, {"finding": "f1", "reader": "reading-2", "verdict": "agree"},
                                  {"finding": "f1", "reader": "reading-2", "verdict": "unsure"}])
    assert agreed(load_readings(tmp_path), "f1") is False


def test_reading2_missing(tmp_path):
    _write(tmp_path / "a.jsonl", [R1])
    assert agreed(load_readings(tmp_path), "f1") is False


def test_unknown_finding(tmp_path):
    _write(tmp_path / "a.jsonl", [R1])
    assert agreed(load_readings(tmp_path), "nope") is False


def test_malformed_line(tmp_path):
    (tmp_path / "bad.jsonl").write_text(json.dumps(R1) + "\n{not json\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"bad\.jsonl.*line 2"):
        load_readings(tmp_path)


def test_reading_quotes_match_source():
    """Quotes that name a source file and element indexes are verbatim (normalised) from that file."""
    from sltools.normalize import normalize
    from sltools.parse import load_elements

    root = Path(__file__).resolve().parent.parent
    checked = 0
    for recs in load_readings(root / "data" / "reading").values():
        for r in recs:
            for q in r.get("quote", []):
                if "source" not in q:
                    continue
                els = load_elements(root / q["source"])
                assert q["text"] == " ".join(normalize(els[i]["vsebina"]) for i in q["elements"]), q["para"]
                checked += 1
    assert checked >= 7


def test_art9_readings_present():
    root = Path(__file__).resolve().parent.parent
    rs = load_readings(root / "data" / "reading")
    for fid in ("art9-ref-222", "pis-npb-222-lag"):
        assert any(r["reader"] == "reading-1" for r in rs[fid]), fid
    assert rs["art9-ref-222"][0]["verdict"].startswith("Candidate: Art. 9(3) still lists Art. 222")
