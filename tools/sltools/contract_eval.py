"""The checks of `SlLaw/Contract/Checks.lean`, evaluated in Python.

Lean decides. This copy exists to write down the expected outcomes: every generated contract module
states them as a theorem the kernel evaluates, and `SlLaw/Gen/Contract/Parity.lean` does the same for
a grid of boundary cases, so a difference between the two fails `lake build`.

A statement's value is a plain JSON value, `{"by_reference": true}` or `{"other": true}`.
"""
from itertools import product

SEVERITY = ["pass", "byReference", "notStated", "depends", "failsUnless", "fails"]

FAULT_MIN, PROBATION_MIN, NOTICE_FLOOR, EMPLOYEE_CAP = 15, 7, 15, 60
FULL_TIME = 40 * 60
MIN_AGREED_FULL_TIME = 36 * 60
REFERENCE_INDENTS = {7, 9, 10, 11, 12}

# item → (indent of 31(1), the field that states it)
ITEMS = {
    "parties": (1, "parties"), "startDate": (2, "start_date"), "jobTitle": (3, "job_title"),
    "jobDescription": (3, "job_description"), "workplace": (4, "workplace"), "term": (5, "term"),
    "fixedTermReason": (5, "fixed_term_reason"), "fixedTermLeaveUse": (5, "fixed_term_leave_use"),
    "workType": (6, "work_type"), "hours": (7, "weekly_hours"), "workSchedule": (7, "work_schedule"),
    "basicPay": (8, "basic_pay"), "supplements": (9, "supplements"), "payPeriod": (9, "pay_period"),
    "payDay": (9, "pay_day"), "payMethod": (9, "pay_method"), "leave": (10, "leave"),
    "notice": (11, "employee_notice"), "training": (12, "training"),
    "collectiveAgreements": (13, "collective_agreements"),
}


def min_notice(reason: str, years: int, over: bool, sectoral: int | None = None, all_years: bool = False) -> int:
    """ZDR-1 Art. 94, as `Art94.minNotice`, or `Art94.minNoticeAllYears` with `all_years`
    (reasons byEmployee and businessOrIncapacity)."""
    if reason == "byEmployee":
        return 15 if years == 0 else 30
    if years == 0:
        return 15
    if years == 1 or (years == 2 and not over):
        return 30
    if over_25(years, over):
        return 80 if sectoral is None else max(60, sectoral)
    return min(60, 30 + 2 * (years if all_years else years - 2))


def over_25(years: int, over: bool) -> bool:
    return years > 25 or (years == 25 and over)


# --- durations -----------------------------------------------------------------------------------

def _month(leap: bool, m: int) -> int:
    return [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m % 12]


def months_lo(n: int) -> int:
    return 365 * (n // 12) + min(sum(_month(False, m + k) for k in range(n % 12)) for m in range(12))


def months_hi(n: int) -> int:
    return 366 * (n // 12) + max(sum(_month(True, m + k) for k in range(n % 12)) for m in range(12))


def in_months(d: dict) -> int | None:
    return {"months": d["count"], "years": 12 * d["count"]}.get(d["unit"])


def lo(d: dict) -> int:
    m = in_months(d)
    return months_lo(m) if m is not None else d["count"] * (7 if d["unit"] == "weeks" else 1)


def hi(d: dict) -> int | None:
    m = in_months(d)
    if m is not None:
        return months_hi(m)
    return None if d["unit"] == "workDays" else lo(d)


def yes_no(b: bool) -> str:
    return "yes" if b else "no"


def at_least(d: dict, n: int) -> str:
    if n <= lo(d):
        return "yes"
    return "no" if hi(d) is not None and hi(d) < n else "maybe"


def at_most(d: dict, n: int) -> str:
    if n < lo(d):
        return "no"
    return "yes" if hi(d) is not None and hi(d) <= n else "maybe"


def at_most_months(d: dict, n: int) -> str:
    m = in_months(d)
    if m is not None:
        return yes_no(m <= n)
    if months_hi(n) < lo(d):
        return "no"
    return "yes" if hi(d) is not None and hi(d) <= months_lo(n) else "maybe"


def same_duration(d: dict, e: dict) -> str:
    if d == e:
        return "yes"
    a, b = in_months(d), in_months(e)
    if a is not None and b is not None:
        return yes_no(a == b)
    h, k = hi(d), hi(e)
    if h is None and k is None:
        return "no" if d["unit"] == e["unit"] else "maybe"
    if (h is not None and h < lo(e)) or (k is not None and k < lo(d)):
        return "no"
    return "yes" if h is not None and h == k == lo(d) == lo(e) else "maybe"


# --- helpers --------------------------------------------------------------------------------------

def is_ref(v) -> bool:
    return isinstance(v, dict) and "by_reference" in v


def is_other(v) -> bool:
    return isinstance(v, dict) and "other" in v


def of_tri(t: str) -> str:
    return {"yes": "pass", "no": "fails", "maybe": "depends"}[t]


def worse(a: str, b: str) -> str:
    return max(a, b, key=SEVERITY.index)


def judge(stmts: list, p) -> str:
    if not stmts:
        return "notStated"
    return max((outcome_of(s["value"], p) for s in stmts), key=SEVERITY.index)


def outcome_of(v, p) -> str:
    return "byReference" if is_ref(v) else "depends" if is_other(v) else p(v)


def agreed(stmts: list):
    """The value, if there is one and every statement gives the same."""
    if not stmts or is_ref(stmts[0]["value"]) or is_other(stmts[0]["value"]):
        return None
    first = stmts[0]["value"]
    return first if all(s["value"] == first for s in stmts) else None


def agreement_term(agreement: dict, key: str):
    """"unknown", "silent" or the figure the agreement sets."""
    if agreement["state"] == "not_stated":
        return "unknown"
    if agreement["state"] == "none":
        return "silent"
    return agreement.get("terms", {}).get(key, "unknown")


def _by_agreement(ca, stat: str) -> str | None:
    """The outcome when the agreement sets no figure that is known."""
    if ca == "silent":
        return of_tri(stat)
    if ca == "unknown":
        return {"yes": "pass", "no": "failsUnless", "maybe": "depends"}[stat]
    return None


def minimum(ca, stat: str, d: dict) -> str:
    known = _by_agreement(ca, stat)
    if known:
        return known
    meets = at_least(d, ca)
    return "pass" if meets == "yes" else "fails" if meets == stat == "no" else "depends"


# --- the checks -----------------------------------------------------------------------------------

def open_for_employee(o: str) -> str:
    return "failsUnless" if o == "fails" else o


def employee_cap(ca, d: dict) -> str:
    t = at_most(d, EMPLOYEE_CAP)
    if t != "no" or ca in ("silent", "unknown"):
        return {"yes": "pass", "maybe": "depends", "no": "failsUnless" if ca == "unknown" else "fails"}[t]
    return "fails" if at_most(d, ca) == "no" else "depends"


def meets_94_3(s: dict, sectoral: int | None, d: dict) -> str:
    main, other = (at_least(d, min_notice("businessOrIncapacity", s["years"], s["over"], sectoral, alt))
                   for alt in (False, True))
    return "yes" if main == other == "yes" else "no" if main == "no" else "maybe"


def employer_min(ca, level: str, s: dict, d: dict) -> str:
    if isinstance(ca, int) and over_25(s["years"], s["over"]):
        if level == "sector":
            return of_tri(meets_94_3(s, ca, d))
        pair = (at_least(d, ca), meets_94_3(s, None, d))
        return {("yes", "yes"): "pass", ("no", "no"): "fails"}.get(pair, "depends")
    return minimum(ca, meets_94_3(s, None, d), d)


def employer_short_from(d: dict, all_years: bool = False) -> dict | None:
    for y, over in product(range(27), (False, True)):
        if lo(d) < min_notice("businessOrIncapacity", y, over, None, all_years):
            return {"years": y, "over": over}
    return None


def minutes(v: dict) -> int:
    return 60 * v["hours"] + v["minutes"]


def full_time_hours(ca, m: int) -> str:
    if m > FULL_TIME:
        return "fails"
    if isinstance(ca, int):
        return "pass" if m == ca and ca >= MIN_AGREED_FULL_TIME else "depends"
    return "pass" if m == FULL_TIME else "depends"


def overtime_max(ca, stat: str, h: int) -> str:
    known = _by_agreement(ca, stat)
    if known:
        return known
    return {(True, "yes"): "pass", (False, "no"): "fails"}.get((h <= ca, stat), "depends")


def yearly_overtime(h: int) -> str:
    return "yes" if h <= 170 else "maybe" if h <= 230 else "no"


def min_leave(per_week: int, category: bool, children: int) -> int:
    return 4 * per_week + (3 if category else 0) + children


def leave_days(per_week: int | None, v: dict) -> int | None:
    if v["unit"] in ("days", "workDays"):
        return v["count"]
    return v["count"] * per_week if v["unit"] == "weeks" and per_week is not None else None


def leave_min(ca, per_week: int | None, v: dict) -> str:
    n = v["count"]
    if v["unit"] == "weeks":
        stat = of_tri(yes_no(n >= 4))
    elif v["unit"] not in ("days", "workDays"):
        stat = "depends"
    elif per_week is not None:
        stat = of_tri(yes_no(n >= 4 * per_week))
    else:
        stat = "pass" if n >= 28 else "fails" if n < 4 else "notStated"
    if stat == "pass" and isinstance(ca, int):
        days = leave_days(per_week, v)
        return "pass" if days is not None and days >= ca else "depends"
    return stat


def leave_extra(per_week, category, children, v: dict) -> str:
    if v["extras_on_top"]:
        return "byReference"
    if (category is None and children is None) or per_week is None:
        return "notStated"
    days = leave_days(per_week, v)
    if days is None:
        return "depends"
    if days < min_leave(per_week, bool(category), children or 0):
        return "fails"
    return "pass" if category is not None and children is not None else "notStated"


def pay_delay(period: dict | None, v: dict) -> str:
    if "after_period" in v:
        return of_tri(at_most(v["after_period"], 18))
    if v["months_after"] is None or (period is not None and in_months(period) != 1):
        return "depends"
    if v["months_after"] == 0:
        return "pass"
    return of_tri(yes_no(v["day"] <= 18)) if v["months_after"] == 1 else "fails"


def date_valid(d: dict) -> bool:
    y = d["year"]
    leap = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    return 1 <= d["month"] <= 12 and 1 <= d["day"] <= _month(leap, d["month"] - 1)


def presence(item: str, stmts: list) -> str:
    if not stmts:
        return "notStated"
    if any(not is_ref(s["value"]) for s in stmts):
        return "pass"
    return "byReference" if ITEMS[item][0] in REFERENCE_INDENTS else "depends"


def same_leave(a: dict, b: dict) -> str:
    if a == b:
        return "yes"
    return "no" if a["extras_on_top"] == b["extras_on_top"] and a["unit"] == b["unit"] else "maybe"


def same_pay_day(a: dict, b: dict) -> str:
    if a == b:
        return "yes"
    if "after_period" in a and "after_period" in b:
        return same_duration(a["after_period"], b["after_period"])
    if "after_period" in a or "after_period" in b:
        return "maybe"
    if a["day"] != b["day"]:
        return "no"
    return "maybe" if None in (a["months_after"], b["months_after"]) else "no"


def _equal(a, b) -> str:
    return yes_no(a == b)


# Lean field → (JSON field, comparison), in the order of `outcomes`
CONSISTENCY = {
    "employeeNotice": ("employee_notice", same_duration), "employerNotice": ("employer_notice", same_duration),
    "probationNotice": ("probation_notice", same_duration), "faultNotice": ("fault_notice", same_duration),
    "service": ("service", _equal), "probation": ("probation", same_duration), "term": ("term", _equal),
    "workType": ("work_type", _equal), "weeklyMinutes": ("weekly_hours", _equal),
    "workDaysPerWeek": ("work_days_per_week", _equal), "overtimeWeek": ("overtime_week", _equal),
    "overtimeMonth": ("overtime_month", _equal), "overtimeYear": ("overtime_year", _equal),
    "leave": ("leave", same_leave), "leaveCategory": ("leave_category", _equal),
    "childrenUnder15": ("children_under_15", _equal), "payPeriod": ("pay_period", same_duration),
    "payDay": ("pay_day", same_pay_day), "startDate": ("start_date", _equal),
}


def consistent(stmts: list, eq) -> str:
    def same(a, b):
        if is_ref(a) and is_ref(b):
            return "yes"
        if is_ref(a) or is_ref(b) or is_other(a) or is_other(b):
            return "maybe"
        return eq(a, b)
    results = {same(s["value"], t["value"]) for s in stmts for t in stmts}
    return "fails" if "no" in results else "depends" if "maybe" in results else "pass"


def evaluate(fields: dict, agreement: dict) -> dict[str, str]:
    """Check id → outcome, in the order of `SlLaw.Contract.outcomes`."""
    f = fields
    def ca(key): return agreement_term(agreement, key)  # noqa: E704
    level = agreement.get("level", "unknown")
    svc, term = agreed(f["service"]), agreed(f["term"])
    per_week, period = agreed(f["work_days_per_week"]), agreed(f["pay_period"])

    def with_service(stmts, p):
        return "notStated" if svc is None else judge(stmts, p)

    def probation(d):
        t = at_most_months(d, 6)
        return "depends" if t == "yes" and term == "fixed" else of_tri(t)

    def overtime(key, stat):
        return judge(f[key], lambda h: overtime_max(ca(key), stat(h), h))

    out = {
        "employeeNoticeFloor": judge(f["employee_notice"], lambda d: open_for_employee(
            minimum(ca("employee_notice"), at_least(d, NOTICE_FLOOR), d))),
        "employeeNoticeMin": with_service(f["employee_notice"], lambda d: open_for_employee(minimum(
            ca("employee_notice"), at_least(d, min_notice("byEmployee", svc["years"], svc["over"])), d))),
        "employeeNoticeCap": judge(f["employee_notice"], lambda d: employee_cap(ca("employee_notice"), d)),
        "employerNoticeFloor": judge(f["employer_notice"], lambda d: minimum(
            ca("employer_notice"), at_least(d, NOTICE_FLOOR), d)),
        "employerNoticeMin": with_service(f["employer_notice"], lambda d: employer_min(
            ca("employer_notice"), level, svc, d)),
        "probationNoticeMin": judge(f["probation_notice"], lambda d: minimum(
            ca("probation_notice"), at_least(d, PROBATION_MIN), d)),
        "faultNoticeMin": judge(f["fault_notice"], lambda d: minimum(
            ca("fault_notice"), at_least(d, FAULT_MIN), d)),
        "probationMax": judge(f["probation"], probation),
        "weeklyHoursMax": judge(f["weekly_hours"], lambda v: of_tri(yes_no(minutes(v) <= FULL_TIME))),
    }
    if agreed(f["work_type"]) == "full":
        out["fullTimeHours"] = judge(f["weekly_hours"], lambda v: full_time_hours(ca("weekly_minutes"), minutes(v)))
    out |= {
        "overtimeWeekMax": overtime("overtime_week", lambda h: yes_no(h <= 8)),
        "overtimeMonthMax": overtime("overtime_month", lambda h: yes_no(h <= 20)),
        "overtimeYearMax": overtime("overtime_year", yearly_overtime),
        "leaveMin": judge(f["leave"], lambda v: leave_min(ca("leave"), per_week, v)),
        "leaveExtra": judge(f["leave"], lambda v: leave_extra(
            per_week, agreed(f["leave_category"]), agreed(f["children_under_15"]), v)),
        "payPeriodMax": judge(f["pay_period"], lambda d: of_tri(at_most_months(d, 1))),
        "payDelayMax": judge(f["pay_day"], lambda v: pay_delay(period, v)),
        "payDayValid": judge(f["pay_day"], lambda v: of_tri(yes_no("after_period" in v or 1 <= v["day"] <= 31))),
        "startDateValid": judge(f["start_date"], lambda d: of_tri(yes_no(date_valid(d)))),
    }
    for item, (_, field) in ITEMS.items():
        if item.startswith("fixedTerm") and term != "fixed":
            continue
        out[f"contents.{item}"] = presence(item, f[field])
        if item == "notice":
            out[f"contents.{item}"] = worse(out[f"contents.{item}"], presence(item, f["employer_notice"]))
    for name, (field, eq) in CONSISTENCY.items():
        if len(f[field]) >= 2:
            out[f"consistent.{name}"] = consistent(f[field], eq)
    return out
