"""Boundary cases on which Lean must agree with `contract_eval.py`.

Writes `SlLaw/Gen/Contract/Parity.lean`: small synthetic contracts, each with a collective-agreement
input and the outcomes Python expects, which the kernel compares with `SlLaw.Contract.outcomes`; and
the two notice functions of Art. 94 on a grid of lengths of service. A difference fails `lake build`.

CLI: uv run python -m sltools.contract_parity   (also run by sltools.contract)
"""
from sltools import contract_eval as ev
from sltools.contract import FIELDS, GEN_DIR, ROOT, lean_agreement, lean_check, lean_value

GEN_FILE = GEN_DIR / "Parity.lean"

NOT_STATED, NONE = {"state": "not_stated"}, {"state": "none"}


def _d(n: int, unit: str = "days") -> dict:
    return {"count": n, "unit": unit}


def _applies(level: str = "unknown", **terms) -> dict:
    return {"state": "applies", "level": level, "terms": terms}


def _contract(**fields) -> dict:
    out = {k: [] for k in FIELDS}
    for k, v in fields.items():
        out[k] = [{"clause": "", "quote": "", "value": x} for x in (v if isinstance(v, list) else [v])]
    return out


def cases() -> list[tuple[str, dict, dict]]:
    """(description, fields, agreement)."""
    out = []

    def add(what, agreements, **fields):
        for a in agreements:
            out.append((what, _contract(**fields), a))

    ref, other = {"by_reference": True}, {"other": True}
    basic = [NOT_STATED, NONE]
    services = [None, (0, True), (1, False), (2, False), (2, True), (3, False), (10, True), (16, True), (17, False),
                (25, False), (25, True)]
    lengths = [_d(1), _d(14), _d(15), _d(29), _d(30), _d(45), _d(46), _d(50), _d(59), _d(60), _d(61), _d(79), _d(80),
               _d(1, "months"), _d(2, "months"), _d(4, "weeks"), _d(15, "workDays"), _d(1, "years")]
    for svc in services:
        service = {} if svc is None else {"service": {"years": svc[0], "over": svc[1]}}
        for length in lengths:
            add("notice", basic if svc in (None, (10, True), (25, True)) else [NONE],
                employee_notice=length, employer_notice=length, **service)
    for v in (10, 20, 45, 60, 75):
        for level in ("sector", "other", "unknown"):
            for svc in ((4, False), (25, True)):
                for n in (9, 10, 15, 20, 34, 45, 60, 70, 76, 80):
                    add("notice under an agreement", [_applies(level, employee_notice=v, employer_notice=v)],
                        employee_notice=_d(n), employer_notice=_d(n), service={"years": svc[0], "over": svc[1]})
    add("month under an agreement", [_applies(employee_notice=30, employer_notice=30)],
        employee_notice=_d(1, "months"), employer_notice=_d(1, "months"))
    add("agreement sets nothing", [_applies(employee_notice="silent", employer_notice="silent")],
        employee_notice=_d(61), employer_notice=_d(14))
    small = [*basic, _applies(probation_notice=5, fault_notice=10), _applies(probation_notice=20, fault_notice=30)]
    for n in (4, 5, 6, 7, 10, 14, 15, 20, 30):
        add("probation and fault notice", small, probation_notice=_d(n), fault_notice=_d(n))
    for n in (3, 6, 15):
        add("notice in working days", basic, probation_notice=_d(n, "workDays"), fault_notice=_d(n, "workDays"))
    for term in ({}, {"term": "indefinite"}, {"term": "fixed"}, {"term": ["fixed", "indefinite"]}):
        for p in (_d(6, "months"), _d(7, "months"), _d(181), _d(182), _d(184), _d(185), _d(26, "weeks"), _d(1, "years")):
            add("probation", [NONE], probation=p, **term)
    for kind in ({}, {"work_type": "full"}, {"work_type": "part"}):
        for h, m in ((20, 0), (35, 59), (36, 0), (38, 0), (40, 0), (40, 1), (42, 0)):
            add("weekly hours", [NOT_STATED, _applies(weekly_minutes=2280), _applies(weekly_minutes=2159)],
                weekly_hours={"hours": h, "minutes": m}, **kind)
    add("full time under 36 hours", [_applies(weekly_minutes=2159)], work_type="full",
        weekly_hours={"hours": 35, "minutes": 59})
    ot = [*basic, _applies(overtime_week=12, overtime_month=30, overtime_year=240),
          _applies(overtime_week=6, overtime_month=15, overtime_year=100)]
    for w, m, y in ((6, 15, 100), (8, 20, 170), (9, 21, 171), (12, 30, 230), (13, 31, 231), (13, 31, 241)):
        add("overtime", ot, overtime_week=w, overtime_month=m, overtime_year=y)
    facts = [{}, {"leave_category": True}, {"children_under_15": 2}, {"leave_category": False, "children_under_15": 0},
             {"leave_category": True, "children_under_15": 2}]
    for k in (None, 5, 6):
        week = {} if k is None else {"work_days_per_week": k}
        for fact in facts:
            for n, unit in ((3, "days"), (19, "days"), (20, "workDays"), (23, "days"), (24, "days"), (25, "days"),
                            (28, "days"), (3, "weeks"), (4, "weeks"), (5, "weeks"), (1, "months")):
                add("leave", [NONE], leave={**_d(n, unit), "extras_on_top": False}, **week, **fact)
        add("leave with more days on top", [NOT_STATED, _applies(leave=25)], children_under_15=1,
            leave={**_d(20), "extras_on_top": True}, **week)
        add("leave under an agreement", [_applies(leave=18), _applies(leave=20), _applies(leave=25)],
            leave=[{**_d(20), "extras_on_top": False}], **week)
        add("leave under an agreement", [_applies(leave=20)], leave={**_d(4, "weeks"), "extras_on_top": False}, **week)
    for p in (None, _d(1, "months"), _d(28), _d(30), _d(31), _d(32), _d(4, "weeks"), _d(2, "months")):
        period = {} if p is None else {"pay_period": p}
        for day, after in ((18, 1), (19, 1), (18, None), (31, 0), (1, 2), (0, 1), (32, 1)):
            add("pay", [NONE], pay_day={"day": day, "months_after": after}, **period)
        for d in (_d(18), _d(19), _d(18, "workDays"), _d(19, "workDays"), _d(1, "months")):
            add("pay after the period", [NONE], pay_day={"after_period": d}, **period)
    for y, m, d in ((2027, 2, 28), (2027, 2, 29), (2028, 2, 29), (2100, 2, 29), (2000, 2, 29), (2027, 4, 31),
                    (2027, 12, 31), (2027, 13, 1), (2027, 0, 1), (2027, 1, 0)):
        add("start date", [NONE], start_date={"year": y, "month": m, "day": d})
    for v in (ref, other):
        add("no value", basic, **{k: v for k in FIELDS})
    add("everything stated", [NONE], **{k: True for k, (_, kind) in FIELDS.items() if kind == "stated"}, term="fixed")
    pairs = {
        "employee_notice": [_d(30), _d(1, "months"), _d(45), _d(14), _d(2, "weeks"), _d(20, "workDays"),
                            _d(21, "workDays"), _d(12, "months"), _d(1, "years"), ref, other],
        "leave": [{**_d(20), "extras_on_top": False}, {**_d(20), "extras_on_top": True},
                  {**_d(21), "extras_on_top": False}, {**_d(4, "weeks"), "extras_on_top": False}],
        "pay_day": [{"day": 18, "months_after": 1}, {"day": 18, "months_after": None}, {"day": 18, "months_after": 0},
                    {"day": 15, "months_after": 1}, {"after_period": _d(18)}, {"after_period": _d(15)}],
        "service": [{"years": 3, "over": False}, {"years": 3, "over": True}],
        "term": ["fixed", "indefinite"],
        "work_type": ["full", "part"],
        "leave_category": [True, False],
    }
    for field, values in pairs.items():
        for a in values:
            for b in values:
                add("two statements", [NONE], **{field: [a, b]})
    add("three statements", [NONE], employer_notice=[_d(30), ref, _d(14)], service={"years": 0, "over": True})
    return out


def _fields(fields: dict) -> str:
    parts = []
    for key, stmts in fields.items():
        if stmts:
            lean, kind = FIELDS[key]
            parts.append(f"{lean} := [{', '.join(f's ({lean_value(kind, x['value'])})' for x in stmts)}]")
    return "{ " + ", ".join(parts) + " }"


def render() -> str:
    lines = [
        "-- GENERATED by tools/sltools/contract_parity.py. Do not edit.",
        "import SlLaw.Contract.Checks",
        "",
        "/-! Synthetic contracts on which the kernel must reach the outcomes `contract_eval.py` expects. Checks that",
        "are `notStated` are not listed; the number of checks is. -/",
        "",
        "namespace SlLaw.Contract.Gen.Parity",
        "",
        "open SlLaw.ZDR1.Art94",
        "",
        "private def s {α : Type} (v : Term α) : Stated (Term α) := ⟨\"\", \"\", v⟩",
        "",
        "private def agrees (c : EmploymentContract) (a : Agreement) (checks : Nat) (expected : List (Check × Outcome)) :",
        "    Bool :=",
        "  decide ((outcomes c a).length = checks ∧ (outcomes c a).filter (fun p => p.2 ≠ .notStated) = expected)",
        "",
    ]
    for what, fields, agreement in cases():
        out = ev.evaluate(fields, agreement)
        told = ", ".join(f"({lean_check(c)}, .{o})" for c, o in out.items() if o != "notStated")
        lines += [f"example : agrees {_fields(fields)}", f"    ({lean_agreement(agreement)}) {len(out)}",
                  f"    [{told}] = true := by decide  -- {what}"]
    for name, alt in (("minNotice", False), ("minNoticeAllYears", True)):
        for reason in ("byEmployee", "businessOrIncapacity"):
            grid = [ev.min_notice(reason, y, o, None, alt) for y in range(31) for o in (False, True)]
            lines += ["", f"example : (List.range 31).flatMap (fun y => [{name} .{reason} y false, {name} .{reason} y true]) =",
                      f"    {grid} := by decide"]
    lines += ["", "end SlLaw.Contract.Gen.Parity", ""]
    return "\n".join(lines)


def main() -> None:
    GEN_FILE.write_text(render(), encoding="utf-8")
    print(f"wrote {GEN_FILE.relative_to(ROOT)}: {len(cases())} cases")


if __name__ == "__main__":
    main()
