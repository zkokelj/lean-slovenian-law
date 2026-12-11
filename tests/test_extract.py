"""LLM extraction, with a fake transport (no network)."""
import copy
import json
import zipfile

import pytest

from sltools.contract import CHECKS, CONTRACTS, ROOT, clauses, evaluate, render_report, validate
from sltools.extract import (FIELDS, combine, extract, normalize, read_docx, read_once, request_body,
                             response_schema)

PLANTED = json.loads((CONTRACTS / "planted.json").read_text(encoding="utf-8"))
PLANTED_MD = ROOT / PLANTED["contract"]


def answer(fields: dict) -> dict:
    return {"choices": [{"message": {"content": json.dumps(fields, ensure_ascii=False)}}]}


def fake(*answers):
    """A transport that returns the given field dicts in turn and records the request bodies."""
    queue = list(answers)
    seen = []

    def transport(body):
        seen.append(body)
        return answer(queue.pop(0))
    transport.seen = seen
    return transport


def failed(doc):
    out = evaluate(doc)
    return [c.id for c in CHECKS if out[c.id] == "fail"]


def test_request_asks_for_strict_schema_and_no_data_collection():
    body = request_body("m", PLANTED_MD.read_text(encoding="utf-8"))
    assert body["temperature"] == 0
    assert body["provider"] == {"require_parameters": True, "data_collection": "deny"}
    rf = body["response_format"]["json_schema"]
    assert rf["strict"] and rf["schema"] == response_schema()
    assert set(response_schema()["properties"]) == set(FIELDS)
    assert "[7(1)] V primeru redne odpovedi" in body["messages"][1]["content"]


def test_two_agreeing_readings_reproduce_the_hand_extraction():
    t = fake(PLANTED["fields"], PLANTED["fields"])
    doc = extract("planted", PLANTED_MD, ("a/one", "b/two"), t)
    assert doc["fields"] == PLANTED["fields"] and doc["disputed"] == {}
    assert failed(doc) == ["employeeNoticeCap", "employerNoticeMin", "consistentEmployeeNotice"]
    assert [b["model"] for b in t.seen] == ["a/one", "b/two"]


def test_disagreement_leaves_field_empty_and_reports_both():
    other = copy.deepcopy(PLANTED["fields"])
    other["employer_notice"][0]["value"] = 60
    doc = extract("planted", PLANTED_MD, ("a", "b"), fake(PLANTED["fields"], other))
    assert doc["fields"]["employer_notice"] == [] and set(doc["disputed"]) == {"employer_notice"}
    out = evaluate(doc)
    assert out["employerNoticeMin"] == "notStated"
    report = render_report(doc)
    assert "## Disputed fields" in report and "reading 2 (b): clause 7(2): 60" in report


def test_quote_differences_alone_are_not_a_dispute():
    other = copy.deepcopy(PLANTED["fields"])
    other["pay_day"][0]["quote"] = "do 18. dne v mesecu"
    doc = extract("planted", PLANTED_MD, ("a", "b"), fake(PLANTED["fields"], other))
    assert doc["disputed"] == {} and doc["fields"]["pay_day"] == PLANTED["fields"]["pay_day"]


def test_bad_quote_is_sent_back_once_then_field_is_disputed():
    bad = copy.deepcopy(PLANTED["fields"])
    bad["probation_months"][0]["quote"] = "Poskusno delo traja šest mesecev."
    t = fake(bad, bad, PLANTED["fields"])
    doc = extract("planted", PLANTED_MD, ("a", "b"), t)
    assert len(t.seen) == 3  # reading 1, its retry, reading 2
    assert "do not occur verbatim" in t.seen[1]["messages"][-1]["content"]
    assert doc["fields"]["probation_months"] == []
    assert doc["disputed"]["probation_months"]["reading_1"]["errors"]


def test_retry_that_fixes_the_quote_is_accepted():
    bad = copy.deepcopy(PLANTED["fields"])
    bad["probation_months"][0]["quote"] = "traja šest mesecev"
    doc = extract("planted", PLANTED_MD, ("a", "b"), fake(bad, PLANTED["fields"], PLANTED["fields"]))
    assert doc["disputed"] == {}


def test_unreadable_answer_disputes_everything():
    def transport(body):
        return {"choices": [{"message": {"content": "Sorry, I cannot help."}}]}
    r = read_once("a", PLANTED_MD.read_text(encoding="utf-8"), transport)
    assert set(r["errors"]) == set(FIELDS)


def test_missing_field_in_answer_is_empty_not_guessed():
    partial = {k: v for k, v in PLANTED["fields"].items() if k != "pay_day"}
    doc = extract("planted", PLANTED_MD, ("a", "b"), fake(partial, partial))
    assert doc["fields"]["pay_day"] == [] and "pay_day" not in doc["disputed"]
    validate(doc)


def test_combine_records_models():
    r = {"model": "x", "fields": {k: [] for k in FIELDS}, "errors": {}}
    doc = combine("n", "c.md", r, dict(r, model="y"))
    assert "(x; y)" in doc["extracted_by"]


def test_normalize_plain_text_contract():
    text = ("POGODBA O ZAPOSLITVI\n\n1. ČLEN\nDelavec nastopi delo dne 1. 3. 2027.\n\n"
            "Člen 2\n(1) Poskusno delo traja 3 mesece.\nnadaljevanje odstavka.\n(2) Drugi odstavek.\n\n"
            "3. člen (plača)\nPlača se izplača do 15. dne.\nDrugi stavek v novi vrstici.\n")
    cl = clauses(normalize(text))
    assert cl == {"1(1)": "Delavec nastopi delo dne 1. 3. 2027.",
                  "2(1)": "Poskusno delo traja 3 mesece. nadaljevanje odstavka.",
                  "2(2)": "Drugi odstavek.",
                  "3(1)": "Plača se izplača do 15. dne.",
                  "3(2)": "Drugi stavek v novi vrstici."}


def test_normalize_keeps_markdown_contract_clauses():
    md = PLANTED_MD.read_text(encoding="utf-8")
    assert clauses(normalize(md)) == clauses(md)


def test_read_docx(tmp_path):
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    xml = (f'<w:document xmlns:w="{w}"><w:body>'
           '<w:p><w:r><w:t>7. člen</w:t></w:r></w:p>'
           '<w:p><w:r><w:t xml:space="preserve">(1) Odpovedni rok je </w:t></w:r><w:r><w:t>30 dni.</w:t></w:r></w:p>'
           '</w:body></w:document>')
    p = tmp_path / "c.docx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", xml)
    assert read_docx(p) == "7. člen\n(1) Odpovedni rok je 30 dni."
    assert clauses(normalize(read_docx(p))) == {"7(1)": "Odpovedni rok je 30 dni."}


def test_existing_reports_unchanged_without_disputes():
    for name in ("clean", "planted"):
        doc = json.loads((CONTRACTS / f"{name}.json").read_text(encoding="utf-8"))
        assert "## Disputed" not in render_report(doc)


@pytest.mark.parametrize("ext", [".pdf", ".rtf"])
def test_unsupported_types_are_refused(tmp_path, ext):
    from sltools.extract import read_text
    with pytest.raises(SystemExit):
        read_text(tmp_path / f"c{ext}")
