"""Employment contract checker (milestone M3): extracted JSON → checks → Lean instance + report.

The extraction is a reading of the contract into the closed schema of
`SlLaw/Contract/Schema.lean`: for each field, a list of statements, each with the clause id
("7(1)" = Art. 7, paragraph 1), the verbatim words and the value. An empty list means the
contract does not say it. This tool

1. validates the JSON against the schema,
2. checks that each quote occurs verbatim in the clause it names,
3. evaluates the checks and writes `SlLaw/Gen/Contract/<Name>.lean`: the contract as Lean data
   plus theorems stating which checks fail and which cannot be decided; the kernel re-evaluates
   them with `SlLaw.Contract.outcomes` (which uses `SlLaw.ZDR1.Art94.minNotice`), so a
   difference between this file's evaluation and Lean's fails `lake build`,
4. writes `results/contract_<name>.md`, mapping each failed check to the contract clauses and
   the ZDR-1 paragraph.

Findings are checks to review, not legal advice.

CLI: uv run python -m sltools.contract
"""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "data" / "contracts"
GEN_DIR = ROOT / "SlLaw" / "Gen" / "Contract"
RESULTS = ROOT / "results"

# field name in JSON → (Lean field, kind of value)
FIELDS = {
    "employee_notice": ("employeeNotice", "nat"),
    "employer_notice": ("employerNotice", "nat"),
    "service": ("service", "service"),
    "probation_months": ("probationMonths", "nat"),
    "pay_day": ("payDay", "nat"),
    "start_date": ("startDate", "date"),
}


@dataclass(frozen=True)
class CheckSpec:
    id: str  # Lean constructor of SlLaw.Contract.Check
    basis: str  # where the rule comes from
    what: str
    fields: tuple[str, ...]  # JSON fields whose clauses the check rests on


CHECKS = [
    CheckSpec("employeeNoticeMin", "ZDR-1 94(2)",
              "notice by the employee is at least the statutory minimum for the years of service",
              ("employee_notice", "service")),
    CheckSpec("employeeNoticeCap", "ZDR-1 94(2), trailing sentence",
              "an agreed notice by the employee is at most 60 days", ("employee_notice",)),
    CheckSpec("employerNoticeMin", "ZDR-1 94(3)",
              "notice by the employer for a business reason or incapacity is at least the "
              "statutory minimum for the years of service", ("employer_notice", "service")),
    CheckSpec("payDayValid", "contract", "the pay day is a day of the month (1–31)", ("pay_day",)),
    CheckSpec("startDateValid", "contract", "the start date is a valid date", ("start_date",)),
    CheckSpec("consistentEmployeeNotice", "contract", "all clauses give the same notice by the employee",
              ("employee_notice",)),
    CheckSpec("consistentEmployerNotice", "contract", "all clauses give the same notice by the employer",
              ("employer_notice",)),
    CheckSpec("consistentService", "contract", "all clauses give the same years of service", ("service",)),
    CheckSpec("consistentProbation", "contract", "all clauses give the same probation", ("probation_months",)),
    CheckSpec("consistentPayDay", "contract", "all clauses give the same pay day", ("pay_day",)),
    CheckSpec("consistentStartDate", "contract", "all clauses give the same start date", ("start_date",)),
]


class SchemaError(ValueError):
    pass


def _is_nat(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def validate(doc: dict) -> None:
    """Raise SchemaError unless `doc` has exactly the schema's fields and well-typed values."""
    for key in ("name", "contract", "fields"):
        if key not in doc:
            raise SchemaError(f"missing {key!r}")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", doc["name"]):
        raise SchemaError(f"bad name {doc['name']!r}")
    fields = doc["fields"]
    if set(fields) != set(FIELDS):
        raise SchemaError(f"fields must be exactly {sorted(FIELDS)}, got {sorted(fields)}")
    for name, stmts in fields.items():
        kind = FIELDS[name][1]
        if not isinstance(stmts, list):
            raise SchemaError(f"{name}: expected a list of statements")
        for s in stmts:
            if set(s) != {"clause", "quote", "value"}:
                raise SchemaError(f"{name}: a statement has exactly clause, quote and value")
            if not re.fullmatch(r"\d+\(\d+\)", s["clause"]):
                raise SchemaError(f"{name}: bad clause id {s['clause']!r}")
            if not isinstance(s["quote"], str) or not s["quote"].strip():
                raise SchemaError(f"{name}: empty quote")
            v = s["value"]
            ok = (_is_nat(v) if kind == "nat"
                  else isinstance(v, dict) and set(v) == {"years", "over"} and _is_nat(v["years"])
                  and isinstance(v["over"], bool) if kind == "service"
                  else isinstance(v, dict) and set(v) == {"year", "month", "day"}
                  and all(_is_nat(v[k]) for k in v))
            if not ok:
                raise SchemaError(f"{name}: bad value {v!r} for a {kind}")


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def clauses(text: str) -> dict[str, str]:
    """Clause id → its text: "## 7. člen (…)" then paragraphs "(1) …"."""
    out: dict[str, str] = {}
    art = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(\d+)\.\s*člen\b", line)
        if m:
            art = m.group(1)
            continue
        p = re.match(r"^\((\d+)\)\s+(.*)$", line)
        if art and p:
            out[f"{art}({p.group(1)})"] = _ws(p.group(2))
    return out


def check_quotes(doc: dict, text: str) -> list[str]:
    """Problems with quotes: a clause that does not exist, or words not in that clause."""
    cl = clauses(text)
    errors = []
    for name, stmts in doc["fields"].items():
        for s in stmts:
            if s["clause"] not in cl:
                errors.append(f"{name}: no clause {s['clause']}")
            elif _ws(s["quote"]) not in cl[s["clause"]]:
                errors.append(f"{name}: quote not verbatim in clause {s['clause']}: {s['quote']!r}")
    return errors


# --- evaluation (mirrors SlLaw.Contract.outcomes; the kernel re-checks the result) -----------

def min_notice(reason: str, years: int, over: bool, sectoral: int | None = None) -> int:
    """ZDR-1 Art. 94 minimum, as `SlLaw.ZDR1.Art94.minNotice` (byEmployee, businessOrIncapacity)."""
    if reason == "byEmployee":
        return 15 if years == 0 else 30
    if years == 0:
        return 15
    if years == 1 or (years == 2 and not over):
        return 30
    if years > 25 or (years == 25 and over):
        return 80 if sectoral is None else max(60, sectoral)
    return min(60, 30 + 2 * (years - 2))


def _days_in_month(y: int, m: int) -> int:
    leap = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    return 29 if m == 2 and leap else 28 if m == 2 else 30 if m in (4, 6, 9, 11) else 31


def _date_valid(d: dict) -> bool:
    return 1 <= d["month"] <= 12 and 1 <= d["day"] <= _days_in_month(d["year"], d["month"])


def _all_of(stmts: list, p) -> str:
    if not stmts:
        return "notStated"
    return "pass" if all(p(s["value"]) for s in stmts) else "fail"


def _consistent(stmts: list) -> str:
    if not stmts:
        return "notStated"
    return "pass" if all(s["value"] == stmts[0]["value"] for s in stmts) else "fail"


def evaluate(doc: dict, sectoral: int | None = None) -> dict[str, str]:
    f = doc["fields"]
    svc = f["service"]
    service = svc[0]["value"] if svc and all(s["value"] == svc[0]["value"] for s in svc) else None

    def with_service(stmts, p):
        return "notStated" if service is None else _all_of(stmts, lambda v: p(service, v))

    return {
        "employeeNoticeMin": with_service(
            f["employee_notice"], lambda s, v: min_notice("byEmployee", s["years"], s["over"]) <= v),
        "employeeNoticeCap": _all_of(f["employee_notice"], lambda v: v <= 60),
        "employerNoticeMin": with_service(
            f["employer_notice"],
            lambda s, v: min_notice("businessOrIncapacity", s["years"], s["over"], sectoral) <= v),
        "payDayValid": _all_of(f["pay_day"], lambda d: 1 <= d <= 31),
        "startDateValid": _all_of(f["start_date"], _date_valid),
        "consistentEmployeeNotice": _consistent(f["employee_notice"]),
        "consistentEmployerNotice": _consistent(f["employer_notice"]),
        "consistentService": _consistent(f["service"]),
        "consistentProbation": _consistent(f["probation_months"]),
        "consistentPayDay": _consistent(f["pay_day"]),
        "consistentStartDate": _consistent(f["start_date"]),
    }


# --- Lean ---------------------------------------------------------------------------------

def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _lean_value(kind: str, v) -> str:
    if kind == "nat":
        return str(v)
    if kind == "service":
        return f"{{ years := {v['years']}, over := {'true' if v['over'] else 'false'} }}"
    return f"{{ year := {v['year']}, month := {v['month']}, day := {v['day']} }}"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module_name(doc: dict) -> str:
    return "".join(p.capitalize() for p in doc["name"].split("_"))


def render_lean(doc: dict, json_path: Path) -> str:
    out = evaluate(doc)
    failed = [c.id for c in CHECKS if out[c.id] == "fail"]
    unknown = [c.id for c in CHECKS if out[c.id] == "notStated"]
    contract = ROOT / doc["contract"]
    lines = [
        f"-- GENERATED by tools/sltools/contract.py from {json_path.relative_to(ROOT).as_posix()} "
        f"sha256 {_sha(json_path)}",
        f"-- and {doc['contract']} sha256 {_sha(contract)}. Do not edit.",
        "import SlLaw.Contract.Schema",
        "",
        f"/-! The contract `{doc['contract']}` as read into the schema, and the checks the kernel",
        "decides on it (no sectoral collective agreement assumed). Checks to review, not legal advice. -/",
        "",
        "namespace SlLaw.Contract.Gen",
        "",
        f"def {doc['name']} : EmploymentContract where",
    ]
    for key, (lean_field, kind) in FIELDS.items():
        stmts = doc["fields"][key]
        if not stmts:
            lines.append(f"  {lean_field} := []")
            continue
        lines.append(f"  {lean_field} := [")
        lines.append(",\n".join(
            f"    {{ clause := {lean_str(s['clause'])}, quote := {lean_str(_ws(s['quote']))},\n"
            f"      value := {_lean_value(kind, s['value'])} }}" for s in stmts))
        lines.append("  ]")
    ids = lambda xs: "[" + ", ".join(f".{x}" for x in xs) + "]"  # noqa: E731
    lines += [
        "",
        f"/-- Checks that fail on `{doc['name']}`. -/",
        f"theorem {doc['name']}_failed : failed {doc['name']} = {ids(failed)} := by decide",
        "",
        "/-- Checks that cannot be decided because the contract does not state what they need. -/",
        f"theorem {doc['name']}_not_stated : notStated {doc['name']} = {ids(unknown)} := by decide",
        "",
        "end SlLaw.Contract.Gen",
        "",
    ]
    return "\n".join(lines)


# --- report -------------------------------------------------------------------------------

def _violates(check: str, v, svc: dict | None) -> bool:
    """Whether one statement fails `check` on its own (consistency checks: every statement counts)."""
    if check == "employeeNoticeCap":
        return v > 60
    if check == "employeeNoticeMin" and svc:
        return v < min_notice("byEmployee", svc["years"], svc["over"])
    if check == "employerNoticeMin" and svc:
        return v < min_notice("businessOrIncapacity", svc["years"], svc["over"])
    if check == "payDayValid":
        return not 1 <= v <= 31
    if check == "startDateValid":
        return not _date_valid(v)
    return True


_RESULT = {"pass": "passes", "fail": "**fails**", "notStated": "not stated (cannot be checked)"}


def render_report(doc: dict) -> str:
    out = evaluate(doc)
    f = doc["fields"]
    svc = f["service"][0]["value"] if f["service"] else None
    lines = [
        f"# Contract check: {doc['name']}",
        "",
        f"Contract: `{doc['contract']}`. Extraction: `data/contracts/{doc['name']}.json` "
        f"({doc.get('extracted_by', 'reading')}). Lean: `SlLaw/Gen/Contract/{module_name(doc)}.lean`.",
        "",
        "These are checks to review, not legal advice. Years of service are those the contract states "
        "for the day of signing; the Art. 94 minimum grows with service, so a notice that passes now may "
        "fall short later. No sectoral collective agreement is assumed (94(3), last sentence).",
        "",
        "| Check | Basis | Result |",
        "|---|---|---|",
    ]
    lines += [f"| {c.what} (`{c.id}`) | {c.basis} | {_RESULT[out[c.id]]} |" for c in CHECKS]
    failed = [c for c in CHECKS if out[c.id] == "fail"]
    lines += ["", "## Failed checks", ""]
    if not failed:
        lines.append("None.")
    for c in failed:
        lines += [f"### `{c.id}`: {c.what}", "", f"Basis: {c.basis}."]
        if c.id == "employeeNoticeMin" and svc:
            m = min_notice("byEmployee", svc["years"], svc["over"])
            lines.append(f"Minimum for {svc['years']} completed years{' and more' if svc['over'] else ''}: {m} days.")
        if c.id == "employerNoticeMin" and svc:
            m = min_notice("businessOrIncapacity", svc["years"], svc["over"])
            lines.append(f"Minimum for {svc['years']} completed years{' and more' if svc['over'] else ''}: {m} days.")
        if c.id == "employeeNoticeCap":
            lines.append("Cap on an agreed notice by the employee: 60 days.")
        lines.append("")
        for key in c.fields:
            for s in f[key]:
                if key == c.fields[0] and not _violates(c.id, s["value"], svc):
                    continue  # a statement that satisfies the check (another one fails it)
                lines.append(f"- clause {s['clause']} ({key}): »{_ws(s['quote'])}«")
        lines.append("")
    disputed = doc.get("disputed") or {}
    if disputed:
        lines += ["## Disputed fields", "",
                  "The two readings differ here, or a quote did not check, so these fields are treated as not "
                  "stated. Read the clauses yourself.", ""]
        for key, d in disputed.items():
            lines.append(f"### {key}")
            for r in ("reading_1", "reading_2"):
                got = "; ".join(f"clause {s['clause']}: {json.dumps(s['value'], ensure_ascii=False)} "
                                f"(»{_ws(s['quote'])}«)" for s in d[r]["statements"]) or "nothing stated"
                errs = f" Problems: {'; '.join(d[r]['errors'])}." if d[r]["errors"] else ""
                lines.append(f"- {r.replace('_', ' ')} ({d[r]['model']}): {got}.{errs}")
            lines.append("")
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
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(CONTRACTS.glob("*.json")):
        doc, _ = load(path)
        lean = GEN_DIR / f"{module_name(doc)}.lean"
        lean.write_text(render_lean(doc, path), encoding="utf-8")
        report = RESULTS / f"contract_{doc['name']}.md"
        report.write_text(render_report(doc), encoding="utf-8")
        print(f"wrote {lean.relative_to(ROOT)} and {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
