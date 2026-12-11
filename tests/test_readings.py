import json
import re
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


# ---- working-time fault readings (data/reading/working-time/faults.jsonl) --------------------

FAULTS = Path(__file__).resolve().parent.parent / "data" / "reading" / "working-time"


def test_fault_verdicts_never_agreed():
    """Fault reading-2 verdicts (not-a-fault / encoding-gap / candidate / unclear) are not "agree",
    so `agreed()` is False for every fault: a candidate is never an agreed finding."""
    rs = load_readings(FAULTS)
    ids = [f"wt-fault-{n}" for n in range(1, 5)]
    for fid in ids:
        r2 = [r for r in rs[fid] if r["reader"] == "reading-2"]
        assert len(r2) == 1 and r2[0]["verdict"] in {"not-a-fault", "encoding-gap", "candidate", "unclear"}, fid
        assert any(r["reader"] == "reading-1" for r in rs[fid]), fid
        assert agreed(rs, fid) is False, fid


def test_fault_reading2_quotes_verbatim():
    """Every Slovenian passage a fault reading-2 quotes (the parts inside double quotes, after any
    site prefix such as `66(1): `) is a verbatim substring of ZDR-1 NPB 14, normalised."""
    from sltools.normalize import normalize
    from sltools.parse import load_elements, parse_act

    root = Path(__file__).resolve().parent.parent
    act = parse_act(load_elements(root / "data" / "raw" / "zdr1_npb14.json"))
    paras = [
        normalize(" ".join([p.text, *p.items, *p.trailing])) for a in act for p in a.paragraphs
    ]
    rs = load_readings(FAULTS)
    bad, checked = [], 0
    for fid in (f"wt-fault-{n}" for n in range(1, 5)):
        for r in rs[fid]:
            if r["reader"] != "reading-2":
                continue
            for q in r["quotes"]:
                for part in re.findall(r'"([^"]+)"', q):
                    checked += 1
                    if not any(normalize(part) in t for t in paras):
                        bad.append((fid, part))
    assert checked >= 20
    assert bad == []
