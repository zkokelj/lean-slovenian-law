"""Employment contract checker: extracted JSON → checks → Lean instance + report.

The extraction is a reading of the contract into the closed schema of
`SlLaw/Contract/Schema.lean`: for each field, a list of statements, each with the clause id
("7(1)" = Art. 7, paragraph 1), the verbatim words and the value. An empty list means the
contract does not say it. This tool

1. validates the JSON against the schema,
2. checks that each quote occurs verbatim in the clause it names, and that the value is the one the
   quote states (numbers, units, dates: `slparse.py`). A quote that cannot be read is an error, not a
   silent pass,
3. writes `SlLaw/Gen/Contract/<Name>.lean`: the contract as Lean data plus theorems stating the
   outcome of every check; the kernel evaluates `SlLaw.Contract.outcomes`, so a difference between
   Lean and `contract_eval.py` fails `lake build`,
4. writes `results/contract_<name>.md`, mapping each finding to the contract clauses, the ZDR-1
   paragraph and the assumptions it rests on.

Findings are checks to review, not legal advice. How to fill the JSON: `docs/contract-checker.md`.

CLI: uv run python -m sltools.contract
"""
import hashlib
import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from sltools import contract_eval as ev
from sltools import slparse
from sltools.lean_quotes import lean_strings, read_table

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "data" / "contracts"
GEN_DIR = ROOT / "SlLaw" / "Gen" / "Contract"
RESULTS = ROOT / "results"
RULES = ROOT / "SlLaw" / "Rules" / "ZDR1"

# field name in JSON → (Lean field, kind of value)
FIELDS = {
    "employee_notice": ("employeeNotice", "duration"),
    "employer_notice": ("employerNotice", "duration"),
    "probation_notice": ("probationNotice", "duration"),
    "fault_notice": ("faultNotice", "duration"),
    "service": ("service", "service"),
    "probation": ("probation", "duration"),
    "term": ("term", "term"),
    "work_type": ("workType", "work_type"),
    "weekly_hours": ("weeklyMinutes", "hours"),
    "work_days_per_week": ("workDaysPerWeek", "weekdays"),
    "overtime_week": ("overtimeWeek", "overtime_week"),
    "overtime_month": ("overtimeMonth", "overtime_month"),
    "overtime_year": ("overtimeYear", "overtime_year"),
    "leave": ("leave", "leave"),
    "leave_category": ("leaveCategory", "category"),
    "children_under_15": ("childrenUnder15", "children"),
    "pay_period": ("payPeriod", "duration"),
    "pay_day": ("payDay", "pay_day"),
    "start_date": ("startDate", "date"),
    "parties": ("parties", "stated"),
    "job_title": ("jobTitle", "stated"),
    "job_description": ("jobDescription", "stated"),
    "workplace": ("workplace", "stated"),
    "fixed_term_reason": ("fixedTermReason", "stated"),
    "fixed_term_leave_use": ("fixedTermLeaveUse", "stated"),
    "work_schedule": ("workSchedule", "stated"),
    "basic_pay": ("basicPay", "stated"),
    "supplements": ("supplements", "stated"),
    "pay_method": ("payMethod", "stated"),
    "training": ("training", "stated"),
    "collective_agreements": ("collectiveAgreements", "stated"),
}
# figures of the collective agreement: JSON key → Lean field
AGREEMENT_TERMS = {
    "employee_notice": "employeeNotice", "employer_notice": "employerNotice",
    "probation_notice": "probationNotice", "fault_notice": "faultNotice", "weekly_minutes": "weeklyMinutes",
    "overtime_week": "overtimeWeek", "overtime_month": "overtimeMonth", "overtime_year": "overtimeYear",
    "leave": "leave",
}
LEVELS = {"sector": "sector", "other": "otherLevel", "unknown": "unknown"}
UNITS = ("days", "workDays", "weeks", "months", "years")


class SchemaError(ValueError):
    pass


# --- schema -----------------------------------------------------------------------------------

def _is_nat(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _has(v, *keys) -> bool:
    return isinstance(v, dict) and set(v) == set(keys)


def _is_duration(v) -> bool:
    return _has(v, "count", "unit") and _is_nat(v["count"]) and v["unit"] in UNITS


def _well_typed(kind: str, v) -> bool:
    if v == {"by_reference": True} or v == {"other": True}:
        return True
    match kind:
        case "duration":
            return _is_duration(v)
        case "leave":
            return (_has(v, "count", "unit", "extras_on_top") and isinstance(v["extras_on_top"], bool)
                    and _is_duration({"count": v["count"], "unit": v["unit"]}))
        case "service":
            return _has(v, "years", "over") and _is_nat(v["years"]) and isinstance(v["over"], bool)
        case "term":
            return v in ("indefinite", "fixed")
        case "work_type":
            return v in ("full", "part")
        case "hours":
            return _has(v, "hours", "minutes") and _is_nat(v["hours"]) and _is_nat(v["minutes"]) and v["minutes"] < 60
        case "pay_day":
            if _has(v, "after_period"):
                return _is_duration(v["after_period"])
            return (_has(v, "day", "months_after") and _is_nat(v["day"])
                    and (v["months_after"] is None or _is_nat(v["months_after"])))
        case "date":
            return _has(v, "year", "month", "day") and all(_is_nat(x) for x in v.values())
        case "category":
            return isinstance(v, bool)
        case "stated":
            return v is True
    return _is_nat(v)


def validate(doc: dict) -> None:
    """Raise SchemaError unless `doc` has exactly the schema's fields and well-typed values."""
    for key in ("name", "contract", "agreement", "fields"):
        if key not in doc:
            raise SchemaError(f"missing {key!r}")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", doc["name"]):
        raise SchemaError(f"bad name {doc['name']!r}")
    fields = doc["fields"]
    if set(fields) != set(FIELDS):
        raise SchemaError(f"fields: missing {sorted(set(FIELDS) - set(fields))}, "
                          f"unknown {sorted(set(fields) - set(FIELDS))}")
    for name, stmts in fields.items():
        kind = FIELDS[name][1]
        if not isinstance(stmts, list):
            raise SchemaError(f"{name}: expected a list of statements")
        for s in stmts:
            if not _has(s, "clause", "quote", "value"):
                raise SchemaError(f"{name}: a statement has exactly clause, quote and value")
            if not re.fullmatch(r"uvod|\d+(\(\d+\))?", s["clause"]):
                raise SchemaError(f"{name}: bad clause id {s['clause']!r}")
            if not isinstance(s["quote"], str) or not s["quote"].strip():
                raise SchemaError(f"{name}: empty quote")
            if not _well_typed(kind, s["value"]):
                raise SchemaError(f"{name}: bad value {s['value']!r} for a {kind}")
    _validate_agreement(doc)


def _validate_agreement(doc: dict) -> None:
    """The applicable collective agreement is an input of its own. It must not contradict what the
    contract is read to say about agreements."""
    a, named = doc["agreement"], doc["fields"]["collective_agreements"]
    if not isinstance(a, dict) or a.get("state") not in ("not_stated", "none", "applies"):
        raise SchemaError("agreement: state must be not_stated, none or applies")
    allowed = {"not_stated": {"state"}, "none": {"state", "source"},
               "applies": {"state", "source", "level", "terms"}}[a["state"]]
    if not set(a) <= allowed:
        raise SchemaError(f"agreement: unknown keys {sorted(set(a) - allowed)}")
    if a["state"] == "not_stated":
        if any(s["value"] is True for s in named):
            raise SchemaError("agreement: the contract states one or says that none applies; "
                              "set the state to applies or none")
        return
    if not isinstance(a.get("source"), str) or not a["source"].strip():
        raise SchemaError("agreement: say in `source` where this comes from")
    if a["state"] == "none":
        return
    if a.get("level", "unknown") not in LEVELS:
        raise SchemaError(f"agreement: level must be one of {sorted(LEVELS)}")
    for key, v in a.get("terms", {}).items():
        if key not in AGREEMENT_TERMS or not (v in ("unknown", "silent") if isinstance(v, str) else _is_nat(v)):
            raise SchemaError(f"agreement: bad term {key}: {v!r}")


# --- quotes ------------------------------------------------------------------------------------

def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u00a0", " ")).strip()


def clauses(text: str) -> dict[str, str]:
    """Clause id → its text. "uvod" is what stands before the first article; under "## 7. člen (…)", a
    paragraph "(1) …" is "7(1)" and words outside a numbered paragraph are "7"."""
    out: dict[str, list[str]] = {}
    art, key = None, "uvod"
    for line in text.replace("**", "").splitlines():
        if line.startswith(("# ", "> ")):
            continue
        m = re.match(r"^##\s+(\d+)\.\s*člen\b", line)
        if m:
            art = key = m.group(1)
            continue
        p = re.match(r"^\((\d+)\)\s+(.*)$", line)
        if art and p:
            key, line = f"{art}({p.group(1)})", p.group(2)
        if line.strip():
            out.setdefault(key, []).append(line)
    return {k: _ws(" ".join(v)) for k, v in out.items()}


_CATEGORY = re.compile(r"starejš\w+\s+delav|invalid|telesn\w+\s+okvar|posebn\w+\s+neg", re.I)
_NEGATED = re.compile(r"(?<!\w)(?:ni|nima|ne|nista|nobe\w+)(?!\w)", re.I)
_EUROS = re.compile(r"\d[\d.,]*\s*(?:EUR|€|evr\w+)", re.I)


def read_value(kind: str, quote: str):
    """The value of a `kind` that the words state, or ParseProblem if they do not state exactly one."""
    q = _ws(quote)

    def single(found, what):
        found = list(found)
        if len(found) != 1:
            raise slparse.ParseProblem(f"found {len(found) or 'no'} {what} in the quote; quote only the words for one")
        return found[0]

    def yes(pattern):
        return re.search(pattern, q, re.I) is not None

    match kind:
        case "duration":
            if not slparse.durations(q) and yes(r"(?<!\w)(?:koledarski\s+mesec|mesečno)(?!\w)"):
                return {"count": 1, "unit": "months"}  # a pay period
            n, unit = single(slparse.durations(q), "periods")
            return {"count": n, "unit": unit}
        case "leave":
            n, unit = single(slparse.durations(q), "periods")
            return {"count": n, "unit": unit, "extras_on_top": yes(r"(?<!\w)(?:dodatn|poveča|prišteje)")}
        case "service":
            years, over = slparse.service(q)
            return {"years": years, "over": over}
        case "term":
            return single([v for v, rx in (("indefinite", r"\bnedoločen\w*\s+čas"), ("fixed", r"\bdoločen\w*\s+čas"))
                           if yes(rx)], "kinds of term")
        case "work_type":  # "krajši delovni čas od polnega" is part time
            if yes(r"\bkrajš\w+") or yes(r"\bpolovičn\w+"):
                return "part"
            return single(["full"] if yes(r"\bpoln\w+") else [], "kinds of working time")
        case "hours":
            m = single(slparse.hours(q, "week"), "numbers of hours a week")
            return {"hours": m // 60, "minutes": m % 60}
        case "overtime_week" | "overtime_month" | "overtime_year":
            period = kind.split("_")[1]
            m = single(slparse.hours(q, period), f"numbers of hours a {period}")
            if m % 60:
                raise slparse.ParseProblem("overtime is read in whole hours")
            return m // 60
        case "weekdays":
            return slparse.weekdays(q)
        case "pay_day":
            if yes(r"\b(?:po|od)\s+(?:(?:pre|po|iz)tek[ua]|konc[ua]|zaključk[ua])\b"):
                n, unit = single(slparse.durations(q), "periods")
                return {"after_period": {"count": n, "unit": unit}}
            return {"day": slparse.day_of_month(q), "months_after": slparse.months_after(q)}
        case "date":
            y, m, d = single(slparse.dates(q), "dates")
            return {"year": y, "month": m, "day": d}
        case "category":
            if not _CATEGORY.search(q):
                raise slparse.ParseProblem("no category of 159(3) in the quote")
            return not _NEGATED.search(q)
        case "children":
            if yes(r"\bnima\s+otrok"):
                return 0
            if not yes(r"\b(?:15|petnajst\w*)\.?\s+let"):
                raise slparse.ParseProblem("the quote does not say that the children are under 15")
            words = "|".join(slparse.number_words())
            hits = re.findall(rf"(?<!\w)(\d+|{words})\s+(?:\w+\s+)?otro\w+", q, re.I)
            n = single(hits, "numbers of children")
            return int(n) if n.isdigit() else slparse.number_words()[n.lower()]
    raise ValueError(kind)


def check_value(name: str, value, quote: str) -> str | None:
    """A problem with a value and its quote, or None. The presence of a content of Art. 31 (kind
    "stated") is a person's judgement, except for the amount of basic pay."""
    kind = FIELDS[name][1]
    if value == {"other": True}:
        return None  # shown in the report as not compared
    if kind == "stated":
        if value is True:
            if name == "basic_pay" and not _EUROS.search(_ws(quote)):
                return "the quote states no amount in euros"
            return None
        return None if slparse.is_reference(quote) else "the quote names no law, agreement or general act"
    try:
        read = read_value(kind, quote)
    except slparse.ParseProblem as e:
        if value == {"by_reference": True}:
            if slparse.has_duration(quote):
                return f"marked as a reference, but the quote states a figure ({e})"
            return None if slparse.is_reference(quote) else "the quote names no law, agreement or general act"
        return (f"the value cannot be read from the quote ({e}); narrow the quote, or use "
                '{"other": true} so that it is reported as not compared')
    if value == {"by_reference": True}:
        return f"marked as a reference, but the quote states {read!r}"
    return None if read == value else f"the value is {value!r}, but the quote states {read!r}"


def check_quotes(doc: dict, text: str) -> list[str]:
    """Problems with quotes: a clause that does not exist, words not in that clause, or a value that is
    not the one the words state."""
    cl = clauses(text)
    errors = []
    for name, stmts in doc["fields"].items():
        for s in stmts:
            if s["clause"] not in cl:
                errors.append(f"{name}: no clause {s['clause']}")
            elif _ws(s["quote"]) not in cl[s["clause"]]:
                errors.append(f"{name}: quote not verbatim in clause {s['clause']}: {s['quote']!r}")
            elif problem := check_value(name, s["value"], s["quote"]):
                errors.append(f"{name}, clause {s['clause']}: {problem}: {_ws(s['quote'])!r}")
    return errors


# --- the checks in words ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CheckSpec:
    id: str  # Lean constructor of SlLaw.Contract.Check
    basis: str  # where the rule comes from
    what: str
    fields: tuple[str, ...]  # JSON fields whose clauses the check rests on
    quotes: tuple[str, ...] = ()  # ids of the statute quotes


CHECKS = [
    CheckSpec("employeeNoticeFloor", "ZDR-1 94(2)", "notice by the employee is at least 15 days, the least for any "
              "length of service", ("employee_notice",), ("94(2)",)),
    CheckSpec("employeeNoticeMin", "ZDR-1 94(2)", "notice by the employee is at least the minimum for the stated "
              "service", ("employee_notice", "service"), ("94(2)",)),
    CheckSpec("employeeNoticeCap", "ZDR-1 94(2), trailing sentence", "an agreed notice by the employee is at most "
              "60 days", ("employee_notice",), ("94(2) trailing",)),
    CheckSpec("employerNoticeFloor", "ZDR-1 94(3)", "notice by the employer (business reason, incapacity) is at "
              "least 15 days, the least for any length of service", ("employer_notice",), ("94(3)",)),
    CheckSpec("employerNoticeMin", "ZDR-1 94(3)", "notice by the employer (business reason, incapacity) is at least "
              "the minimum for the stated service", ("employer_notice", "service"),
              ("94(3)", "94(3) trailing 1", "94(3) trailing 2")),
    CheckSpec("probationNoticeMin", "ZDR-1 94(1)", "notice for an unsuccessful probation is at least 7 days",
              ("probation_notice",), ("94(1)",)),
    CheckSpec("faultNoticeMin", "ZDR-1 94(4)", "notice by the employer for a fault reason is at least 15 days",
              ("fault_notice",), ("94(4)",)),
    CheckSpec("probationMax", "ZDR-1 125(2)", "probation is at most six months", ("probation", "term"),
              ("contract.125-2.max", "contract.125-2.fixedTerm")),
    CheckSpec("weeklyHoursMax", "ZDR-1 143(1)", "weekly working time is at most 40 hours", ("weekly_hours",),
              ("wt.143-1.fullTime.atMost40",)),
    CheckSpec("fullTimeHours", "ZDR-1 143(2)–(4)", "full time is 40 hours, or a shorter one set by a law or "
              "collective agreement", ("weekly_hours", "work_type"),
              ("contract.143-2.shorterFullTime", "wt.143-4.fullTime.atLeast40")),
    CheckSpec("overtimeWeekMax", "ZDR-1 144(3)", "agreed overtime is at most 8 hours a week", ("overtime_week",),
              ("wt.144-3.otWeek.atMost8",)),
    CheckSpec("overtimeMonthMax", "ZDR-1 144(3)", "agreed overtime is at most 20 hours a month", ("overtime_month",),
              ("wt.144-3.otMonth.atMost20",)),
    CheckSpec("overtimeYearMax", "ZDR-1 144(3), 144(4)", "agreed overtime is at most 170 hours a year (230 with "
              "written consent)", ("overtime_year",), ("wt.144-3.otYear.atMost170", "wt.144-4.otYear.atMost230")),
    CheckSpec("leaveMin", "ZDR-1 159(2)", "annual leave is at least four weeks", ("leave", "work_days_per_week"),
              ("leave.159-2.fourWeeks", "leave.159-2.weeksToDays", "leave.160-4.workingDays")),
    CheckSpec("leaveExtra", "ZDR-1 159(3), 159(4)", "annual leave covers the extra days for the facts stated",
              ("leave", "work_days_per_week", "leave_category", "children_under_15"),
              ("leave.159-3.category", "leave.159-3.plus3", "leave.159-4.perChild")),
    CheckSpec("payPeriodMax", "ZDR-1 134(1)", "the pay period is at most one month", ("pay_period",),
              ("contract.134-1.period",)),
    CheckSpec("payDelayMax", "ZDR-1 134(2)", "pay is due at most 18 days after the pay period",
              ("pay_day", "pay_period"), ("contract.134-2.delay",)),
    CheckSpec("payDayValid", "contract", "the pay day is a day of the month (1–31)", ("pay_day",)),
    CheckSpec("startDateValid", "contract", "the start date is a valid date", ("start_date",)),
]
_ITEM_WORDS = {
    "parties": ("the parties, with residence and seat", "contract.31-1.parties"),
    "startDate": ("the start date", "contract.31-1.startDate"),
    "jobTitle": ("the job title or type of work", "contract.31-1.job"),
    "jobDescription": ("a short description of the work", "contract.31-1.job"),
    "workplace": ("the place of work", "contract.31-1.workplace"),
    "term": ("for how long the contract is made", "contract.31-1.term"),
    "fixedTermReason": ("the reason for the fixed term", "contract.31-1.term"),
    "fixedTermLeaveUse": ("how annual leave is used in the fixed term", "contract.31-1.term"),
    "workType": ("full time or part time", "contract.31-1.workType"),
    "hours": ("daily or weekly working time", "contract.31-1.hours"),
    "workSchedule": ("the distribution of working time", "contract.31-1.hours"),
    "basicPay": ("the amount of basic pay in euros", "contract.31-1.basicPay"),
    "supplements": ("supplements and other parts of pay", "contract.31-1.payTerms"),
    "payPeriod": ("the pay period", "contract.31-1.payTerms"),
    "payDay": ("the pay day", "contract.31-1.payTerms"),
    "payMethod": ("how pay is paid out", "contract.31-1.payTerms"),
    "leave": ("annual leave, or how it is set", "contract.31-1.leave"),
    "notice": ("the length of the notice periods (employee and employer)", "contract.31-1.notice"),
    "training": ("training provided by the employer", "contract.31-1.training"),
    "collectiveAgreements": ("the collective agreements or general acts that apply", "contract.31-1.agreements"),
}
SPECS = {c.id: c for c in CHECKS}
for _item, (_words, _q) in _ITEM_WORDS.items():
    _indent, _field = ev.ITEMS[_item]
    _fields = ("employee_notice", "employer_notice") if _item == "notice" else (_field,)
    SPECS[f"contents.{_item}"] = CheckSpec(f"contents.{_item}", f"ZDR-1 31(1), indent {_indent}",
                                           f"the contract states {_words}", _fields, (_q, "contract.31-2.reference"))
for _name, (_field, _) in ev.CONSISTENCY.items():
    SPECS[f"consistent.{_name}"] = CheckSpec(f"consistent.{_name}", "contract",
                                             f"all clauses give the same {_field.replace('_', ' ')}", (_field,))


@cache
def statute_quotes() -> dict[str, tuple[str, str]]:
    """Quote id → (site, verbatim words), from the tables in the Lean rule files."""
    out = {}
    for file, table in (("ContractTerms", "contractQuotes"), ("WorkingTime", "wtQuotes"), ("Leave", "leaveQuotes")):
        out |= {i: (site, q) for i, site, q in read_table(RULES / f"{file}.lean", table)}
    src = (RULES / "Art94.lean").read_text(encoding="utf-8")
    pairs = lean_strings(src[src.index("def quote94"):src.index("example", src.index("def quote94"))])
    out |= {pairs[k]: (pairs[k], pairs[k + 1]) for k in range(0, len(pairs), 2)}
    return out


# --- Lean ---------------------------------------------------------------------------------------

def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _lean_bool(b: bool) -> str:
    return "true" if b else "false"


def _lean_duration(v: dict) -> str:
    return f"⟨{v['count']}, .{v['unit']}⟩"


def lean_value(kind: str, v) -> str:
    if ev.is_ref(v):
        return ".byReference"
    if ev.is_other(v):
        return ".other"
    match kind:
        case "duration":
            inner = _lean_duration(v)
        case "leave":
            inner = f"⟨{_lean_duration(v)}, {_lean_bool(v['extras_on_top'])}⟩"
        case "service":
            inner = f"⟨{v['years']}, {_lean_bool(v['over'])}⟩"
        case "term":
            inner = f".{v}"
        case "work_type":
            inner = {"full": ".fullTime", "part": ".partTime"}[v]
        case "hours":
            inner = str(ev.minutes(v))
        case "pay_day":
            if "after_period" in v:
                inner = f"(.afterPeriod {_lean_duration(v['after_period'])})"
            else:
                m = v["months_after"]
                inner = f"(.dayOfMonth {v['day']} {'none' if m is None else f'(some {m})'})"
        case "date":
            inner = f"⟨{v['year']}, {v['month']}, {v['day']}⟩"
        case "category":
            inner = _lean_bool(v)
        case "stated":
            inner = "()"
        case _:
            inner = str(v)
    return f".is {inner}"


def lean_agreement(a: dict) -> str:
    if a["state"] != "applies":
        return {"not_stated": ".notStated", "none": ".noneApplies"}[a["state"]]
    parts = [f"level := .{LEVELS[a.get('level', 'unknown')]}"]
    for key, lean in AGREEMENT_TERMS.items():
        v = a.get("terms", {}).get(key, "unknown")
        if v != "unknown":
            parts.append(f"{lean} := {'.silent' if v == 'silent' else f'.sets {v}'}")
    return ".applies { " + ", ".join(parts) + " }"


def lean_check(check: str) -> str:
    kind, _, arg = check.partition(".")
    return f".{kind} .{arg}" if arg else f".{kind}"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module_name(doc: dict) -> str:
    return "".join(p.capitalize() for p in doc["name"].split("_"))


def _flat_notice(doc: dict) -> dict | None:
    v = ev.agreed(doc["fields"]["employer_notice"])
    return v if v and doc["agreement"]["state"] != "applies" else None


def render_lean(doc: dict, json_path: Path) -> str:
    out = ev.evaluate(doc["fields"], doc["agreement"])
    name = doc["name"]
    lines = [
        f"-- GENERATED by tools/sltools/contract.py from {json_path.relative_to(ROOT).as_posix()} "
        f"sha256 {_sha(json_path)}",
        f"-- and {doc['contract']} sha256 {_sha(ROOT / doc['contract'])}. Do not edit.",
        "import SlLaw.Contract.Checks",
        "",
        f"/-! The contract `{doc['contract']}` as read into the schema, and the outcome of each check,",
        "evaluated by the kernel. Checks to review, not legal advice. -/",
        "",
        "namespace SlLaw.Contract.Gen",
        "",
        f"def {name} : EmploymentContract where",
    ]
    for key, (lean_field, kind) in FIELDS.items():
        stmts = doc["fields"][key]
        if not stmts:
            lines.append(f"  {lean_field} := []")
            continue
        lines.append(f"  {lean_field} := [")
        lines.append(",\n".join(
            f"    {{ clause := {lean_str(s['clause'])}, quote := {lean_str(_ws(s['quote']))},\n"
            f"      value := {lean_value(kind, s['value'])} }}" for s in stmts))
        lines.append("  ]")
    lines += [
        "",
        "/-- What is known about the applicable collective agreement. -/",
        f"def {name}_agreement : Agreement := {lean_agreement(doc['agreement'])}",
        "",
        "/-- The outcome of every check. -/",
        f"theorem {name}_outcomes : outcomes {name} {name}_agreement = [",
        ",\n".join(f"    ({lean_check(c)}, .{o})" for c, o in out.items()) + "] := by decide",
        "",
        "/-- Checks that fail. -/",
        f"theorem {name}_fails : withOutcome .fails {name} {name}_agreement = "
        f"[{', '.join(lean_check(c) for c, o in out.items() if o == 'fails')}] := by decide",
        "",
    ]
    if flat := _flat_notice(doc):
        def opt(s):
            return "none" if s is None else f"some ⟨{s['years']}, {_lean_bool(s['over'])}⟩"
        lines += [
            "/-- First length of service at which the employer's flat notice may be shorter than 94(3), under each",
            "reading of the two-day increase. -/",
            f"theorem {name}_employer_short_from :",
            f"    employerShortFrom false {_lean_duration(flat)} = {opt(ev.employer_short_from(flat))} ∧",
            f"    employerShortFrom true {_lean_duration(flat)} = {opt(ev.employer_short_from(flat, True))} := by decide",
            "",
        ]
    lines += ["end SlLaw.Contract.Gen", ""]
    return "\n".join(lines)


# --- report ---------------------------------------------------------------------------------------

_RESULT = {"pass": "passes", "fails": "**fails**", "failsUnless": "**fails, unless** (see below)",
           "depends": "**open** (see below)", "notStated": "not stated", "byReference": "by reference, no figure"}


def _service_words(s: dict) -> str:
    return f"{'just over ' if s['over'] else ''}{s['years']} completed year{'' if s['years'] == 1 else 's'}"


def _agreement_words(a: dict) -> str:
    if a["state"] == "not_stated":
        return ("**Collective agreement: not stated.** ZDR-1 9(3) lets a collective agreement set notice (94) and "
                "overtime (144) otherwise, also less favourably to the worker. A term beyond the statutory figure is "
                "therefore shown as \"fails, unless\". An agreement may also set better terms, which are not checked.")
    if a["state"] == "none":
        return f"**Collective agreement: none applies** ({a['source']}). The statutory figures are used."
    known = [f"{k.replace('_', ' ')}: {'sets nothing' if v == 'silent' else v}"
             for k, v in a.get("terms", {}).items() if v != "unknown"]
    return (f"**Collective agreement: one applies** ({a['source']}; level: {a.get('level', 'unknown')}). "
            f"Figures given: {'; '.join(known) or 'none'}. Every other figure of the agreement is unknown.")


def _assumptions(doc: dict) -> list[str]:
    f = doc["fields"]
    lines = [
        _agreement_words(doc["agreement"]),
        "**The two-day increase in 94(3) awaits a lawyer.** The text can be read as adding two days for each completed "
        "year after the second (10 years: 46 days) or for every completed year (10 years: 50 days). A notice between "
        "the two figures is shown as open.",
        "**A month is 28 to 31 days.** ZDR-1 has no rule on this; OZ 62(2) applies through ZDR-1 13(1). A period in "
        "months is never turned into 30 days; if the date decides, the result is open.",
        "**The worker is an ordinary employee.** Contracts with managers and procurators (73, 157), senior staff and "
        "some home workers (157), and the bans on overtime in 146(2), are not modelled.",
        "**Overtime:** no other law is assumed to set an averaging period (144(3)).",
        "**The rules are a reading** of ZDR-1 in the consolidated text PIS NPB 14, which is informational; only the "
        "Uradni list RS is authoritative. No lawyer has reviewed them.",
    ]
    if f["service"]:
        lines.insert(1, "**Service** is what the contract states for the day of signing. The minimum in 94(3) grows "
                        "with service, so a notice that passes now may fall short later.")
    else:
        lines.insert(1, "**Service: not stated.** Notice is checked against the least period for any length of "
                        "service; the part that grows with service cannot be checked.")
    if f["pay_day"] and not f["pay_period"]:
        lines.append("**Pay period: not stated.** A pay day given as a day of the month is read as following a calendar "
                     "month.")
    if f["probation"] and not f["term"]:
        lines.append("**Term: not stated.** The contract is taken to be for an indefinite time (12(2)).")
    if f["leave"]:
        lines.append("**Leave** is read as the entitlement for a full calendar year, not a proportional part (161).")
    return lines


def _reason(check: str, outcome: str, doc: dict) -> list[str]:
    """Why the outcome is what it is, with the figures."""
    f, a = doc["fields"], doc["agreement"]
    svc, per_week = ev.agreed(f["service"]), ev.agreed(f["work_days_per_week"])
    out = []
    if check == "employerNoticeMin" and svc:
        low, high = (ev.min_notice("businessOrIncapacity", svc["years"], svc["over"], None, alt) for alt in (False, True))
        out.append(f"Statutory minimum for {_service_words(svc)}: {low} days"
                   + (f" (or {high} under the other reading of the two-day increase)." if low != high else "."))
    if check == "employeeNoticeMin" and svc:
        out.append(f"Statutory minimum for {_service_words(svc)}: "
                   f"{ev.min_notice('byEmployee', svc['years'], svc['over'])} days.")
    if check == "leaveExtra" and per_week:
        cat, ch = ev.agreed(f["leave_category"]), ev.agreed(f["children_under_15"])
        out.append(f"Minimum on the facts stated: {ev.min_leave(per_week, bool(cat), ch or 0)} working days.")
    if check == "leaveMin" and per_week:
        out.append(f"Minimum for {per_week} working days a week: {4 * per_week} working days.")
    values = [s["value"] for fld in SPECS[check].fields[:1] for s in f[fld]]
    if any(ev.is_other(v) for v in values):
        out.append("The words cannot be put into the schema, so nothing was compared. Read the clause.")
        return out
    key = {"employeeNoticeFloor": "employee_notice", "employeeNoticeMin": "employee_notice",
           "employeeNoticeCap": "employee_notice", "employerNoticeFloor": "employer_notice",
           "employerNoticeMin": "employer_notice", "probationNoticeMin": "probation_notice",
           "faultNoticeMin": "fault_notice", "overtimeWeekMax": "overtime_week",
           "overtimeMonthMax": "overtime_month", "overtimeYearMax": "overtime_year"}.get(check)
    ca = ev.agreement_term(a, key) if key else "silent"
    if outcome == "failsUnless":
        if ca == "unknown":
            out.append("It could be lawful if a collective agreement that applies sets this figure (9(3)); "
                       "find out which agreement applies and what it says.")
        if check == "employeeNoticeCap":
            out.append("94(2) sets the 60 days for collective agreements too; whether 9(3) lifts that limit is open.")
        if check in ("employeeNoticeFloor", "employeeNoticeMin"):
            out.append("It is open whether a contract may set a shorter notice for the worker's own "
                       "termination because that favours the worker (9(2)). The two readings of the statute differ here.")
    if outcome == "depends":
        if isinstance(ca, int):
            out.append(f"The collective agreement sets {ca}, and the term does not clearly meet both that figure and "
                       "the statute. Whether 9(3) reaches this case is open.")
        if key and "notice" in key and any(isinstance(v, dict) and v.get("unit") in ("months", "years", "workDays")
                                           for v in values):
            out.append("The length in calendar days depends on the date, and some dates give too few or too many days.")
        elif check == "employerNoticeMin" and svc:
            out.append("The notice meets one reading of the two-day increase and not the other.")
        if check == "overtimeYearMax":
            out.append("Between 170 and 230 hours a year, the worker's written consent is needed each time (144(4)).")
        if check == "probationMax":
            fixed = ev.agreed(f["term"]) == "fixed"
            out.append("In a fixed-term contract, probation must be proportionate to its length and the nature of the "
                       "work. That is an open standard outside this model." if fixed
                       else "Whether this is more than six months depends on the date.")
        if check == "fullTimeHours":
            out.append("Full time under 40 hours needs a law or collective agreement that sets it. If none does, 40 "
                       "hours count as full time (143(4)).")
        if check == "leaveMin":
            out.append("The leave meets the statute; compare it with the collective agreement or read the unit.")
        if check == "payDelayMax":
            out.append("The clause does not say which month the pay is for, or the pay period is not a calendar month.")
        if check == "payPeriodMax":
            out.append("Whether this is more than one month depends on the date.")
        if check.startswith("contents."):
            out.append("The contract only refers to another act here. 31(2) lists the points where that is allowed, "
                       "and this is not one of them.")
        if check.startswith("consistent."):
            out.append("Two clauses put this differently, and whether they agree depends on a date, a schedule or "
                       "another act.")
    return out


def _culprits(check: str, doc: dict) -> list[tuple[str, dict]]:
    """The statements a finding rests on: in the checked field, those that alone give a finding."""
    spec, f = SPECS[check], doc["fields"]
    first = spec.fields[0]
    keep = f[first]
    if not check.startswith(("consistent.", "contents.")):
        def alone(s):
            return ev.evaluate({**f, first: [s]}, doc["agreement"]).get(check)
        bad = [s for s in f[first] if alone(s) in ("fails", "failsUnless", "depends")]
        keep = bad or keep
    return [(first, s) for s in keep] + [(k, s) for k in spec.fields[1:] for s in f[k]]


def _finding(check: str, outcome: str, doc: dict) -> list[str]:
    spec = SPECS[check]
    lines = [f"### `{check}`: {spec.what}", "", f"Basis: {spec.basis}."]
    lines += _reason(check, outcome, doc) + [""]
    lines += [f"- clause {s['clause']} ({k}): »{_ws(s['quote'])}«" for k, s in _culprits(check, doc)]
    quotes = [statute_quotes()[i] for i in spec.quotes]
    lines += [f"- {'' if site.startswith('OZ') else 'ZDR-1 '}{site}: »{q}«" for site, q in quotes]
    return lines + [""]


def render_report(doc: dict) -> str:
    out = ev.evaluate(doc["fields"], doc["agreement"])
    f = doc["fields"]
    by = {o: [c for c in out if out[c] == o] for o in ev.SEVERITY}
    lines = [
        f"# Contract check: {doc['name']}",
        "",
        f"Contract: `{doc['contract']}`. Extraction: `data/contracts/{doc['name']}.json` "
        f"({doc.get('extracted_by', 'reading')}). Lean: `SlLaw/Gen/Contract/{module_name(doc)}.lean`.",
        "",
        f"{len(by['fails'])} fail, {len(by['failsUnless'])} fail unless a condition holds, {len(by['depends'])} open, "
        f"{len(by['notStated'])} not stated, {len(by['byReference'])} by reference, {len(by['pass'])} pass. "
        "These are checks to review, not legal advice. A term below a statutory minimum does not by itself make the "
        "contract invalid (ZDR-1 32).",
        "",
        "## What the results rest on",
        "",
    ]
    lines += [f"- {a}" for a in _assumptions(doc)]
    for title, key in (("Fails", "fails"), ("Fails, unless", "failsUnless"), ("Open", "depends")):
        lines += ["", f"## {title}", ""]
        if not by[key]:
            lines.append("None.")
        for c in by[key]:
            lines += _finding(c, key, doc)
        while lines[-1] == "":
            lines.pop()
    contents = [c for c in by["notStated"] if c.startswith("contents.")]
    lines += ["", "## Contents required by Art. 31 and not found", ""]
    lines += [f"- {_ITEM_WORDS[c.split('.')[1]][0]} ({SPECS[c].basis})" for c in contents] or ["None."]
    if "contents.workplace" in contents:
        lines += ["", "If no exact place of work is stated, the employer's seat counts (31(1), indent 4)."]
    if flat := _flat_notice(doc):
        short, alt = ev.employer_short_from(flat), ev.employer_short_from(flat, True)
        if short:
            lines += ["", "## A flat notice by the employer", "",
                      f"The contract gives one period for every length of service. It may be shorter than 94(3) from "
                      f"{_service_words(short)} of service"
                      + (f", or from {_service_words(alt)} under the other reading of the two-day increase"
                         if alt != short else "") + "."]
    unread = [(k, s) for k, ss in f.items() for s in ss if ev.is_other(s["value"])]
    judged = [(k, s) for k, ss in f.items() for s in ss if FIELDS[k][1] == "stated" and k != "basic_pay"
              and s["value"] is True]
    lines += ["", "## What was not compared with its quote", ""]
    lines += [f"- clause {s['clause']} ({k}), words the schema cannot hold: »{_ws(s['quote'])}«" for k, s in unread]
    if judged:
        lines.append("- that these clauses state the point is a person's reading: "
                     + ", ".join(f"{k} ({s['clause']})" for k, s in judged))
    if not unread and not judged:
        lines.append("Nothing.")
    lines += ["", "Every other value was read again from its quote by a script and is the same.",
              "", "## All checks", "", "| Check | Basis | Result |", "|---|---|---|"]
    lines += [f"| {SPECS[c].what} (`{c}`) | {SPECS[c].basis} | {_RESULT[o]} |" for c, o in out.items()]
    return "\n".join(lines).rstrip() + "\n"


def load(path: Path) -> tuple[dict, str]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    validate(doc)
    text = (ROOT / doc["contract"]).read_text(encoding="utf-8")
    errors = check_quotes(doc, text)
    if errors:
        raise SchemaError("; ".join(errors))
    return doc, text


def main() -> None:
    from sltools import contract_parity
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(CONTRACTS.glob("*.json")):
        doc, _ = load(path)
        lean = GEN_DIR / f"{module_name(doc)}.lean"
        lean.write_text(render_lean(doc, path), encoding="utf-8")
        report = RESULTS / f"contract_{doc['name']}.md"
        report.write_text(render_report(doc), encoding="utf-8")
        print(f"wrote {lean.relative_to(ROOT)} and {report.relative_to(ROOT)}")
    contract_parity.main()


if __name__ == "__main__":
    main()
