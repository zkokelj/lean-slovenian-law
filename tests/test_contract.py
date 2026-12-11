import copy
import json

import pytest

from sltools.contract import (CHECKS, CONTRACTS, GEN_DIR, RESULTS, ROOT, SchemaError, check_quotes, clauses,
                              evaluate, load, min_notice, module_name, render_lean, render_report, validate)


@pytest.fixture(scope="module")
def docs():
    return {p.stem: (p, *load(p)) for p in sorted(CONTRACTS.glob("*.json"))}


def failed(doc):
    out = evaluate(doc)
    return [c.id for c in CHECKS if out[c.id] == "fail"]


def test_clean_passes_everything(docs):
    _, doc, _ = docs["clean"]
    assert set(evaluate(doc).values()) == {"pass"}


def test_planted_fails_exactly_the_planted_checks(docs):
    _, doc, _ = docs["planted"]
    assert failed(doc) == ["employeeNoticeCap", "employerNoticeMin", "consistentEmployeeNotice"]


def test_missing_field_is_not_stated(docs):
    _, doc, _ = docs["clean"]
    d = copy.deepcopy(doc)
    d["fields"]["service"] = []
    d["fields"]["pay_day"] = []
    out = evaluate(d)
    assert out["employeeNoticeMin"] == out["employerNoticeMin"] == "notStated"
    assert out["payDayValid"] == out["consistentPayDay"] == "notStated"
    assert out["employeeNoticeCap"] == "pass"  # needs no years of service


def test_min_notice_matches_art94_examples():
    # the same values as the `example`s in SlLaw/Rules/ZDR1/Art94.lean
    assert min_notice("byEmployee", 0, True) == 15 and min_notice("byEmployee", 1, False) == 30
    assert [min_notice("businessOrIncapacity", y, o) for y, o in
            [(0, True), (1, False), (2, False), (2, True), (3, False), (16, False), (17, False),
             (25, False), (25, True), (26, False)]] == [15, 30, 30, 30, 32, 58, 60, 60, 80, 80]
    assert min_notice("businessOrIncapacity", 25, True, 70) == 70
    assert min_notice("businessOrIncapacity", 26, False, 50) == 60


def test_validator_rejects_bad_documents(docs):
    _, doc, _ = docs["clean"]
    bad = copy.deepcopy(doc)
    bad["fields"]["bonus"] = []
    with pytest.raises(SchemaError):
        validate(bad)
    bad = copy.deepcopy(doc)
    bad["fields"]["employee_notice"][0]["value"] = "30"
    with pytest.raises(SchemaError):
        validate(bad)
    bad = copy.deepcopy(doc)
    bad["fields"]["service"][0]["value"] = {"years": 3}
    with pytest.raises(SchemaError):
        validate(bad)
    bad = copy.deepcopy(doc)
    bad["fields"]["pay_day"][0]["clause"] = "5.1"
    with pytest.raises(SchemaError):
        validate(bad)


def test_quotes_must_be_verbatim_in_their_clause(docs):
    _, doc, text = docs["planted"]
    assert check_quotes(doc, text) == []
    assert clauses(text)["8(1)"].startswith("Če delavec pogodbo")
    d = copy.deepcopy(doc)
    d["fields"]["employee_notice"][0]["quote"] = "odpovedni rok 60 dni"
    d["fields"]["pay_day"][0]["clause"] = "7(2)"
    d["fields"]["probation_months"][0]["clause"] = "12(1)"
    errs = check_quotes(d, text)
    assert len(errs) == 3 and any("no clause 12(1)" in e for e in errs)


def test_generated_files_up_to_date(docs):
    for path, doc, _ in docs.values():
        assert (GEN_DIR / f"{module_name(doc)}.lean").read_text(encoding="utf-8") == render_lean(doc, path)
        assert (RESULTS / f"contract_{doc['name']}.md").read_text(encoding="utf-8") == render_report(doc)


def test_report_maps_failures_to_clauses_and_law(docs):
    _, doc, _ = docs["planted"]
    rep = render_report(doc)
    cap = rep.split("### `employeeNoticeCap`")[1].split("###")[0]
    assert "94(2), trailing sentence" in cap and "clause 7(1)" in cap and "clause 8(1)" not in cap
    emp = rep.split("### `employerNoticeMin`")[1].split("###")[0]
    assert "ZDR-1 94(3)" in emp and "46 days" in emp and "clause 7(2)" in emp and "clause 6(1)" in emp
    assert "not legal advice" in rep


def test_contracts_are_labelled_examples(docs):
    for path, doc, text in docs.values():
        assert "EXAMPLE ONLY" in text and "PRIMER" in text
        assert json.loads(path.read_text())["contract"].startswith("docs/examples/")
    assert (ROOT / "SlLaw" / "Contract" / "Schema.lean").exists()
