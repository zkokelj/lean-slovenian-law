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
