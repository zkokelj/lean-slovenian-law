"""Python's copy of the contract checks. The kernel compares it with Lean in
`SlLaw/Gen/Contract/Parity.lean`; here are the calendar facts and the cases behind the design."""
import calendar
import datetime

import pytest

from sltools import contract_eval as ev
from sltools.contract import FIELDS
from sltools.contract_parity import GEN_FILE, cases, render

NOT_STATED, NONE = {"state": "not_stated"}, {"state": "none"}


def days(n):
    return {"count": n, "unit": "days"}


def contract(**fields):
    out = {k: [] for k in FIELDS}
    for k, v in fields.items():
        out[k] = [{"clause": "1(1)", "quote": "x", "value": x} for x in (v if isinstance(v, list) else [v])]
    return out


def test_month_lengths_match_the_calendar():
    """OZ 62(2): same day number, or the last day of the month."""
    seen = {n: set() for n in range(1, 13)}
    day = datetime.date(2023, 1, 1)
    while day < datetime.date(2029, 1, 1):
        for n in seen:
            y, m = divmod(day.year * 12 + day.month - 1 + n, 12)
            last = calendar.monthrange(y, m + 1)[1]
            seen[n].add((datetime.date(y, m + 1, min(day.day, last)) - day).days)
        day += datetime.timedelta(days=1)
    for n, lengths in seen.items():
        assert (ev.months_lo(n), ev.months_hi(n)) == (min(lengths), max(lengths)), n


def test_one_day_notice_fails_without_stated_service():
    f = contract(employee_notice=days(1), employer_notice=days(1))
    out = ev.evaluate(f, NOT_STATED)
    assert out["employeeNoticeFloor"] == out["employerNoticeFloor"] == "failsUnless"
    assert out["employeeNoticeMin"] == out["employerNoticeMin"] == "notStated"
    out = ev.evaluate(f, NONE)
    assert out["employerNoticeFloor"] == "fails"
    assert out["employeeNoticeFloor"] == "failsUnless"  # open reading of 9(2)


def test_month_is_not_thirty_days():
    f = contract(employer_notice={"count": 1, "unit": "months"}, service={"years": 1, "over": False})
    assert ev.evaluate(f, NONE)["employerNoticeMin"] == "depends"
    f = contract(employer_notice={"count": 1, "unit": "months"}, service={"years": 0, "over": True})
    assert ev.evaluate(f, NONE)["employerNoticeMin"] == "pass"


def test_reference_is_not_a_pass():
    out = ev.evaluate(contract(employee_notice={"by_reference": True}, employer_notice={"by_reference": True},
                               basic_pay={"by_reference": True}), NOT_STATED)
    assert out["employeeNoticeFloor"] == out["contents.notice"] == "byReference"
    assert out["contents.basicPay"] == "depends"  # 31(2) does not list the eighth indent


def test_agreement_changes_notice_but_not_probation_or_leave():
    f = contract(employer_notice=days(10), probation={"count": 7, "unit": "months"}, work_days_per_week=5,
                 leave={"count": 18, "unit": "workDays", "extras_on_top": False})
    sets = {"state": "applies", "terms": {"employer_notice": 10, "leave": 18}}
    for agreement, floor in ((NOT_STATED, "failsUnless"), (NONE, "fails"), (sets, "pass")):
        out = ev.evaluate(f, agreement)
        assert out["employerNoticeFloor"] == floor
        assert out["probationMax"] == out["leaveMin"] == "fails"


@pytest.mark.parametrize("notice, expected", [(45, "fails"), (46, "depends"), (49, "depends"), (50, "pass")])
def test_two_readings_of_the_increase(notice, expected):
    f = contract(employer_notice=days(notice), service={"years": 10, "over": True})
    assert ev.evaluate(f, NONE)["employerNoticeMin"] == expected


def test_other_is_never_compared():
    out = ev.evaluate(contract(probation={"other": True}, pay_day={"other": True}), NONE)
    assert out["probationMax"] == out["payDelayMax"] == "depends"


def test_contradictions():
    out = ev.evaluate(contract(employee_notice=[days(30), {"count": 1, "unit": "months"}],
                               pay_day=[{"day": 5, "months_after": 1}, {"day": 6, "months_after": 1}],
                               term="fixed"), NONE)
    assert out["consistent.employeeNotice"] == "depends" and out["consistent.payDay"] == "fails"
    assert "consistent.term" not in out  # one statement cannot contradict itself
    assert out["contents.fixedTermReason"] == "notStated"


def test_parity_file_up_to_date():
    assert GEN_FILE.read_text(encoding="utf-8") == render()


def test_parity_cases_reach_every_outcome():
    """Each numeric check has cases on both sides of its boundary."""
    seen: dict[str, set[str]] = {}
    for _, fields, agreement in cases():
        for check, outcome in ev.evaluate(fields, agreement).items():
            seen.setdefault(check, set()).add(outcome)
    for check in ("employeeNoticeCap", "employerNoticeFloor", "employerNoticeMin", "probationNoticeMin",
                  "faultNoticeMin", "overtimeWeekMax", "overtimeMonthMax", "overtimeYearMax"):
        assert {"pass", "failsUnless", "fails", "depends", "notStated"} <= seen[check], check
    for check in ("probationMax", "leaveMin", "payPeriodMax", "payDelayMax", "fullTimeHours"):
        assert {"pass", "fails", "depends"} <= seen[check], check
    assert {"pass", "fails", "byReference", "notStated"} <= seen["leaveExtra"]
