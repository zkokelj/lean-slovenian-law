import copy
import json

import pytest

from sltools.contract import (CONTRACTS, FIELDS, GEN_DIR, RESULTS, ROOT, SPECS, SchemaError, check_quotes, check_value,
                              clauses, load, module_name, render_lean, render_report, statute_quotes, validate)
from sltools.contract_eval import evaluate, min_notice


@pytest.fixture(scope="module")
def docs():
    return {p.stem: (p, *load(p)) for p in sorted(CONTRACTS.glob("*.json"))}


def outcome(doc):
    return evaluate(doc["fields"], doc["agreement"])


def having(doc, o):
    return {c for c, x in outcome(doc).items() if x == o}


# ---- the three examples -----------------------------------------------------------------------

def test_clean_passes_everything(docs):
    _, doc, _ = docs["clean"]
    assert set(outcome(doc).values()) == {"pass"}


def test_planted_finds_exactly_the_planted_faults(docs):
    _, doc, _ = docs["planted"]
    assert having(doc, "fails") == {
        "employeeNoticeCap", "employerNoticeFloor", "employerNoticeMin", "probationNoticeMin", "faultNoticeMin",
        "probationMax", "weeklyHoursMax", "fullTimeHours", "overtimeWeekMax", "overtimeMonthMax", "overtimeYearMax",
        "leaveMin", "leaveExtra", "payPeriodMax", "payDelayMax", "consistent.employeeNotice",
        "consistent.employerNotice"}
    assert having(doc, "failsUnless") == {"employeeNoticeFloor", "employeeNoticeMin"}
    assert having(doc, "depends") == {"contents.basicPay"}
    assert having(doc, "notStated") == {"contents.payMethod", "contents.training"}


def test_every_statute_check_has_a_planted_fault(docs):
    _, doc, _ = docs["planted"]
    found = having(doc, "fails") | having(doc, "failsUnless")
    statute = {c for c, s in SPECS.items() if s.basis != "contract" and not c.startswith("contents.")}
    assert statute <= found


def test_new_hire_without_service(docs):
    _, doc, _ = docs["new_hire"]
    out = outcome(doc)
    assert doc["fields"]["service"] == []
    assert not having(doc, "fails") | having(doc, "failsUnless") | having(doc, "depends")
    assert out["employeeNoticeFloor"] == "pass" and out["employeeNoticeMin"] == "notStated"
    assert out["employerNoticeFloor"] == "byReference"
    assert {c for c in having(doc, "notStated") if c.startswith("contents.")} == {
        "contents.payPeriod", "contents.training"}
    assert "Service: not stated" in render_report(doc)


def test_one_day_notice_for_a_new_hire_is_found(docs):
    """The gap this check closes: with no stated service, a one-day notice failed nothing."""
    _, doc, _ = docs["new_hire"]
    d = copy.deepcopy(doc)
    for k in ("employee_notice", "employer_notice"):
        d["fields"][k][0]["value"] = {"count": 1, "unit": "days"}
    assert having(d, "failsUnless") == {"employeeNoticeFloor", "employerNoticeFloor"}
    d["agreement"] = {"state": "none", "source": "test"}
    assert having(d, "fails") == {"employerNoticeFloor"}


def test_min_notice_matches_art94_examples():
    # the same values as the `example`s in SlLaw/Rules/ZDR1/Art94.lean
    assert min_notice("byEmployee", 0, True) == 15 and min_notice("byEmployee", 1, False) == 30
    assert [min_notice("businessOrIncapacity", y, o) for y, o in
            [(0, True), (1, False), (2, False), (2, True), (3, False), (16, False), (17, False),
             (25, False), (25, True), (26, False)]] == [15, 30, 30, 30, 32, 58, 60, 60, 80, 80]
    assert min_notice("businessOrIncapacity", 25, True, 70) == 70
    assert min_notice("businessOrIncapacity", 26, False, 50) == 60
    assert [min_notice("businessOrIncapacity", y, o, None, True) for y, o in
            [(2, False), (2, True), (10, True), (15, False), (25, True)]] == [30, 34, 50, 60, 80]


# ---- schema -----------------------------------------------------------------------------------

@pytest.mark.parametrize("field, value", [
    ("employee_notice", 30), ("employee_notice", {"count": "30", "unit": "days"}),
    ("employee_notice", {"count": 30, "unit": "fortnights"}), ("service", {"years": 3}), ("probation", True),
    ("pay_day", 18), ("term", "permanent"), ("weekly_hours", {"hours": 37, "minutes": 60}), ("training", False),
    ("leave", {"count": 20, "unit": "days"}), ("overtime_week", True), ("start_date", {"by_reference": False}),
])
def test_validator_rejects_bad_values(docs, field, value):
    bad = copy.deepcopy(docs["clean"][1])
    bad["fields"][field][0]["value"] = value
    with pytest.raises(SchemaError):
        validate(bad)


def test_validator_rejects_bad_documents(docs):
    def broken(change):
        d = copy.deepcopy(docs["clean"][1])
        change(d)
        with pytest.raises(SchemaError):
            validate(d)
    broken(lambda d: d["fields"].update(bonus=[]))
    broken(lambda d: d["fields"].pop("training"))  # a missing field must be an explicit []
    broken(lambda d: d["fields"]["pay_day"][0].update(clause="5.1"))
    broken(lambda d: d.pop("agreement"))
    broken(lambda d: d.update(agreement={"state": "none"}))  # no source
    broken(lambda d: d.update(agreement={"state": "applies", "source": "x", "terms": {"bonus": 3}}))
    broken(lambda d: d.update(agreement={"state": "applies", "source": "x", "level": "firm"}))
    broken(lambda d: d.update(agreement={"state": "not_stated"}))  # the contract does state it


# ---- quotes and values --------------------------------------------------------------------------

def test_quotes_must_be_verbatim_in_their_clause(docs):
    _, doc, text = docs["planted"]
    assert check_quotes(doc, text) == []
    assert clauses(text)["8(1)"].startswith("Če delavec pogodbo")
    d = copy.deepcopy(doc)
    d["fields"]["employee_notice"][0]["quote"] = "odpovedni rok 60 dni"
    d["fields"]["pay_day"][0]["clause"] = "7(2)"
    d["fields"]["probation"][0]["clause"] = "12(1)"
    errs = check_quotes(d, text)
    assert len(errs) == 3 and any("no clause 12(1)" in e for e in errs)


def test_value_must_match_its_quote(docs, tmp_path):
    """The gap this check closes: 45 with the quote "90 dni" passed."""
    _, doc, text = docs["planted"]
    d = copy.deepcopy(doc)
    d["fields"]["employee_notice"][0]["value"] = {"count": 45, "unit": "days"}
    errs = check_quotes(d, text)
    assert len(errs) == 1 and "7(1)" in errs[0] and "90" in errs[0]
    path = tmp_path / "x.json"
    path.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(SchemaError):
        load(path)


def _wrong(value):
    """Another well-typed value."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 1
    if isinstance(value, str):
        return {"indefinite": "fixed", "fixed": "indefinite", "full": "part", "part": "full"}[value]
    if "after_period" in value:
        return {"after_period": _wrong(value["after_period"])}
    key = next(iter(value))
    return {**value, key: value[key] + 1}


def test_every_changed_value_is_caught(docs):
    """No typed value in any example can be changed without an error."""
    changed = 0
    for _, doc, _ in docs.values():
        for name, stmts in doc["fields"].items():
            for s in stmts:
                if FIELDS[name][1] == "stated" or s["value"] == {"by_reference": True}:
                    continue
                assert check_value(name, s["value"], s["quote"]) is None
                assert check_value(name, _wrong(s["value"]), s["quote"]), (name, s)
                assert check_value(name, {"by_reference": True}, s["quote"]), (name, s)
                changed += 1
    assert changed > 35


@pytest.mark.parametrize("name, value, quote", [
    ("employee_notice", {"count": 30, "unit": "days"}, "odpovedni rok je en mesec"),  # a month is not 30 days
    ("employee_notice", {"count": 30, "unit": "days"}, "odpovedni rok 30 delovnih dni"),
    ("employee_notice", {"count": 30, "unit": "days"}, "v skladu z ZDR-1"),
    ("employee_notice", {"count": 60, "unit": "days"}, "odpovedni rok od 30 do 60 dni"),
    ("employee_notice", {"count": 1, "unit": "months"}, "odpovedni rok mesec in pol"),
    ("employee_notice", {"by_reference": True}, "odpovedni rok 10 dni v skladu z ZDR-1"),
    ("employee_notice", {"by_reference": True}, "odpovedni rok mesec in pol po ZDR-1"),
    ("employee_notice", {"by_reference": True}, "odpovedni rok po dogovoru"),
    ("service", {"years": 10, "over": True}, "več kot 10 let"),
    ("leave", {"count": 20, "unit": "days", "extras_on_top": False}, "20 dni, povečan za dodatne dni"),
    ("leave_category", False, "Delavec je invalid."),
    ("children_under_15", 2, "Delavec ima dva otroka."),
    ("basic_pay", True, "Osnovna plača se določi v skladu s splošnim aktom delodajalca."),
    ("work_type", "full", "krajši delovni čas od polnega"),
    ("term", "indefinite", "za določen čas"),
    ("overtime_week", 20, "8 ur na teden in 20 ur na mesec"),
])
def test_mismatch_or_unreadable_is_reported(name, value, quote):
    assert check_value(name, value, quote)


@pytest.mark.parametrize("name, value, quote", [
    ("employee_notice", {"by_reference": True}, "odpovedni rok v skladu z ZDR-1"),
    ("employee_notice", {"other": True}, "15 dni do enega leta, nato 30 dni"),
    ("employee_notice", {"count": 1, "unit": "months"}, "odpovedni rok je mesec dni"),
    ("pay_period", {"count": 1, "unit": "months"}, "Plača se izplačuje mesečno."),
    ("work_type", "part", "krajši delovni čas od polnega"),
    ("leave", {"count": 4, "unit": "weeks", "extras_on_top": False}, "letni dopust štirih tednov"),
    ("weekly_hours", {"hours": 37, "minutes": 30}, "37,5 ur na teden"),
    ("children_under_15", 2, "Delavec ima dva otroka, mlajša od 15 let."),
])
def test_readable_values(name, value, quote):
    assert check_value(name, value, quote) is None


def test_clause_ids():
    cl = clauses("# Naslov\n\n> opomba\n\n**Delodajalec:** A\n\n## 1. člen (x)\n\nBesedilo brez\nštevilke.\n\n"
                 "## 2. člen\n\n(1) Prvi:\n- alineja.\n\n(2) Drugi.\n")
    assert cl == {"uvod": "Delodajalec: A", "1": "Besedilo brez številke.", "2(1)": "Prvi: - alineja.",
                  "2(2)": "Drugi."}


# ---- outputs --------------------------------------------------------------------------------------

def test_generated_files_up_to_date(docs):
    for path, doc, _ in docs.values():
        assert (GEN_DIR / f"{module_name(doc)}.lean").read_text(encoding="utf-8") == render_lean(doc, path)
        assert (RESULTS / f"contract_{doc['name']}.md").read_text(encoding="utf-8") == render_report(doc)
        assert f"import SlLaw.Gen.Contract.{module_name(doc)}\n" in (ROOT / "SlLaw.lean").read_text(encoding="utf-8")


def test_report_maps_failures_to_clauses_and_law(docs):
    _, doc, _ = docs["planted"]
    rep = render_report(doc)
    cap = rep.split("### `employeeNoticeCap`")[1].split("###")[0]
    assert "94(2), trailing sentence" in cap and "clause 7(1)" in cap and "clause 8(1)" not in cap
    emp = rep.split("### `employerNoticeMin`")[1].split("###")[0]
    assert "46 days (or 50" in emp and "clause 7(2)" in emp and "clause 6(1)" in emp and "za dva dni" in emp


def test_every_report_shows_its_assumptions(docs):
    _, doc, _ = docs["clean"]
    states = [{"state": "not_stated"}, {"state": "none", "source": "x"},
              {"state": "applies", "source": "x", "level": "sector", "terms": {"employer_notice": 45, "leave": "silent"}}]
    for agreement in states:
        rep = render_report({**doc, "agreement": agreement})
        assert "Collective agreement" in rep and "awaits a lawyer" in rep and "28 to 31 days" in rep
        assert "not legal advice" in rep and "Uradni list" in rep
    assert "employer notice: 45; leave: sets nothing" in rep


def test_words_the_schema_cannot_hold_are_reported(docs):
    d = copy.deepcopy(docs["clean"][1])
    d["fields"]["employer_notice"][0]["value"] = {"other": True}
    assert outcome(d)["employerNoticeMin"] == "depends"
    rep = render_report(d)
    assert "words the schema cannot hold" in rep and "nothing was compared" in rep


def test_every_check_has_words_and_quotes(docs):
    for _, doc, _ in docs.values():
        for c in outcome(doc):
            spec = SPECS[c]
            assert set(spec.fields) <= set(FIELDS)
            assert all(q in statute_quotes() for q in spec.quotes)
            assert spec.quotes or spec.basis == "contract"


def test_weekly_rest_is_not_checked():
    """Art. 156 stays out: the encoding is a strict floor per week, 156(3) takes a 14-day average."""
    assert not [c for c, s in SPECS.items() if "156" in s.basis or "rest" in c.lower()]


def test_contracts_are_labelled_examples(docs):
    assert set(docs) == {"clean", "planted", "new_hire"}
    for path, doc, text in docs.values():
        assert "EXAMPLE ONLY" in text and "PRIMER" in text and "invented" in text
        assert json.loads(path.read_text())["contract"].startswith("docs/examples/")
