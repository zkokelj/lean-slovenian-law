"""LLM extraction of an employment contract into the schema of `sltools.contract`, via OpenRouter.

CLI: uv run python -m sltools.extract <contract.md|.txt|.docx> --name <name> [--out DIR]

1. Reads the contract and splits it into clauses "N(k)" (article N, paragraph k).
2. Two readings by two different models (`OPENROUTER_MODEL_1`, `OPENROUTER_MODEL_2`, defaults
   below), each asked for JSON in the closed schema, at temperature 0, every value with its clause
   id and a verbatim quote. A reading whose quotes do not occur in the named clause is sent back
   once with the errors.
3. A field goes to Lean only when both readings give the same (clause, value) statements and all
   their quotes check. Any other field is left empty (so its checks are `notStated`, never
   passed) and listed under "disputed" with both readings.
4. Writes `<out>/<name>.json`. In `data/contracts/` (the committed examples) it then writes the
   Lean module and report like `sltools.contract`; anywhere else (default `private/contracts/`,
   gitignored: real contracts hold personal data) it writes `<name>.lean` and `<name>.md` there and
   has Lean decide the checks with `lake env lean`.

Needs OPENROUTER_API_KEY in the environment or in `.env`. Requests ask OpenRouter to use only
providers that do not collect data (`data_collection: deny`). Findings are checks to review,
not legal advice.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable
from xml.etree import ElementTree

from sltools.contract import (CONTRACTS, FIELDS, GEN_DIR, RESULTS, ROOT, SchemaError, _sha, _ws, check_quotes,
                              clauses, module_name, render_lean, render_report, validate)

API = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODELS = ("anthropic/claude-sonnet-5.5", "google/gemini-3.8-flash")
PRIVATE = ROOT / "private" / "contracts"

# a function that takes the request body and returns the parsed JSON response
Transport = Callable[[dict], dict]


# --- input --------------------------------------------------------------------------------

def read_docx(path: Path) -> str:
    """Paragraph texts of a .docx (word/document.xml), one per line."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(f"{ns}p"):
        lines.append("".join((t.text or "") if t.tag == f"{ns}t" else "\t" if t.tag == f"{ns}tab" else ""
                             for t in p.iter()))
    return "\n".join(lines)


def read_text(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        return read_docx(path)
    if path.suffix.lower() in (".md", ".txt"):
        return path.read_text(encoding="utf-8")
    raise SystemExit(f"unsupported file type {path.suffix} (use .md, .txt or .docx)")


_HEAD = re.compile(r"^\s*(?:#+\s*)?(?:(\d+)\s*\.\s*člen|člen\s+(\d+)\.?)\b(.*)$", re.I)
_PAR = re.compile(r"^\s*\((\d+)\)\s*(.*)$")


def normalize(text: str) -> str:
    """The contract as markdown that `sltools.contract.clauses` reads: "## N. člen …" headings and
    paragraphs "(k) …". Article headings may be "7. člen", "7. ČLEN", "Člen 7"; in an article without
    numbered paragraphs, each non-empty line is a paragraph, numbered in order. Text before the first
    article (the parties) is kept, unnumbered."""
    out: list[str] = []
    arts: list[tuple[str, str, list[str]]] = []
    for line in text.replace(" ", " ").splitlines():
        m = _HEAD.match(line)
        if m:
            arts.append((m.group(1) or m.group(2), _ws(m.group(3)), []))
        elif arts:
            lines = arts[-1][2]
            if line.strip():
                lines.append(_ws(line))
            elif lines and lines[-1]:
                lines.append("")  # a blank line ends a paragraph
        else:
            out.append(line.rstrip())
    for num, rest, lines in arts:
        out += ["", f"## {num}. člen {rest}".rstrip(), ""]
        numbered = any(_PAR.match(x) for x in lines)
        k, open_par = 0, False
        for x in lines:
            if not x:
                open_par = False
            elif numbered:
                p = _PAR.match(x)
                if p:
                    out += [f"({p.group(1)}) {_ws(p.group(2))}", ""]
                    open_par = True
                elif open_par:
                    out[-2] += " " + x  # the next line of the same paragraph
                else:
                    out += [x, ""]
            else:
                k += 1
                out += [f"({k}) {x}", ""]
    return "\n".join(out).strip() + "\n"


# --- request ------------------------------------------------------------------------------

_VALUE = {
    "nat": {"type": "integer", "minimum": 0},
    "service": {"type": "object", "additionalProperties": False, "required": ["years", "over"],
                "properties": {"years": {"type": "integer", "minimum": 0}, "over": {"type": "boolean"}}},
    "date": {"type": "object", "additionalProperties": False, "required": ["year", "month", "day"],
             "properties": {k: {"type": "integer", "minimum": 0} for k in ("year", "month", "day")}},
}


def response_schema() -> dict:
    def stmts(kind: str) -> dict:
        return {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["clause", "quote", "value"],
            "properties": {"clause": {"type": "string"}, "quote": {"type": "string"}, "value": _VALUE[kind]}}}
    return {"type": "object", "additionalProperties": False, "required": list(FIELDS),
            "properties": {k: stmts(kind) for k, (_, kind) in FIELDS.items()}}


INSTRUCTIONS = """You read a Slovenian employment contract (pogodba o zaposlitvi) into a fixed schema.
You translate; you do not judge whether the contract is lawful.

For each field give every statement the contract makes about it, as a list of
{clause, quote, value}. If the contract says nothing about a field, give an empty list.
Never guess, never fill in a value from the law or from custom, and never compute a value the
contract does not state.

- clause: the clause id exactly as listed, e.g. "7(1)" (article 7, paragraph 1).
- quote: the shortest part of that clause that states the value, copied character for character
  (same words, spelling and punctuation; you may only cut at the start and the end).
- value: the value as the quote states it.

Fields:
- employee_notice: notice period in days when the EMPLOYEE terminates the contract regularly
  (redna odpoved s strani delavca). Only when stated in days; otherwise leave it out.
- employer_notice: notice period in days when the EMPLOYER terminates regularly for a business
  reason or for incapacity (poslovni razlog, razlog nesposobnosti). Not a period for a fault
  reason only. Only when stated in days.
- service: the length of employment with this employer (including legal predecessors) that the
  contract states: years = completed years; over = true if the stated length is more than exactly
  that many years (e.g. "10 let in 3 mesece" -> years 10, over true; "3 leta" -> years 3, over false).
- probation_months: length of the probation period (poskusno delo) in months, when stated in months.
- pay_day: the day of the month by which the salary is paid.
- start_date: the date the employee starts work (nastop dela), as year, month, day.

If two clauses give different values for the same field, list both: contradictions are checked later.
Answer with the JSON object only."""


def request_body(model: str, contract: str, errors: list[str] | None = None, previous: str | None = None) -> dict:
    listed = "\n".join(f"[{cid}] {t}" for cid, t in clauses(contract).items())
    messages = [
        {"role": "system", "content": INSTRUCTIONS},
        {"role": "user", "content": f"Clauses of the contract:\n\n{listed}"},
    ]
    if errors:
        messages += [
            {"role": "assistant", "content": previous or ""},
            {"role": "user", "content": "These quotes do not occur verbatim in the clause they name:\n- "
             + "\n- ".join(errors) + "\nCorrect them (copy the words exactly from the clause) or remove "
             "the statement if the clause does not state the value. Answer with the full JSON object."},
        ]
    return {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "employment_contract", "strict": True,
                                            "schema": response_schema()}},
        "provider": {"require_parameters": True, "data_collection": "deny"},
    }


def load_env(path: Path = ROOT / ".env") -> None:
    """Set variables from a .env file (KEY=value lines) that are not already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
        if m and not line.lstrip().startswith("#"):
            os.environ.setdefault(m.group(1), m.group(2).strip("'\""))


def openrouter(body: dict) -> dict:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is not set (put it in .env)")
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"OpenRouter {e.code}: {e.read().decode(errors='replace')[:500]}") from None


# --- readings -----------------------------------------------------------------------------

def _content(resp: dict) -> str:
    try:
        return resp["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        raise SchemaError(f"unexpected response: {str(resp)[:300]}") from None


def _parse(content: str) -> dict:
    m = re.search(r"\{.*\}", content, re.S)
    if not m:
        raise SchemaError("no JSON object in the answer")
    return json.loads(m.group(0))


def field_errors(fields: dict, contract: str) -> dict[str, list[str]]:
    """Per field, what is wrong with a reading: schema errors and quotes that do not check."""
    errs: dict[str, list[str]] = {}
    for name in FIELDS:
        doc = {"name": "x", "contract": "", "fields": {k: (fields.get(name, []) if k == name else [])
                                                         for k in FIELDS}}
        try:
            validate(doc)
            problems = check_quotes(doc, contract)
        except SchemaError as e:
            problems = [str(e)]
        if problems:
            errs[name] = problems
    return errs


def read_once(model: str, contract: str, transport: Transport) -> dict:
    """One reading by `model`: {"model", "fields", "errors"}, with one retry for bad quotes."""
    body = request_body(model, contract)
    content = _content(transport(body))
    try:
        fields = _parse(content)
    except (SchemaError, json.JSONDecodeError) as e:
        return {"model": model, "fields": {}, "errors": {k: [f"unreadable answer: {e}"] for k in FIELDS}}
    errs = field_errors(fields, contract)
    if errs:
        content = _content(transport(request_body(model, contract, sum(errs.values(), []), content)))
        try:
            fields = _parse(content)
        except (SchemaError, json.JSONDecodeError) as e:
            return {"model": model, "fields": {}, "errors": {k: [f"unreadable answer: {e}"] for k in FIELDS}}
        errs = field_errors(fields, contract)
    return {"model": model, "fields": {k: fields.get(k, []) for k in FIELDS}, "errors": errs}


def _key(stmts: list) -> list:
    return sorted((s["clause"], json.dumps(s["value"], sort_keys=True)) for s in stmts)


def combine(name: str, contract_path: str, r1: dict, r2: dict) -> dict:
    """The extraction document: agreed fields; the rest empty and listed as disputed."""
    fields, disputed = {}, {}
    for k in FIELDS:
        a, b = r1["fields"].get(k, []), r2["fields"].get(k, [])
        ok = k not in r1["errors"] and k not in r2["errors"] and _key(a) == _key(b)
        fields[k] = a if ok else []
        if not ok:
            disputed[k] = {
                "reading_1": {"model": r1["model"], "statements": a, "errors": r1["errors"].get(k, [])},
                "reading_2": {"model": r2["model"], "statements": b, "errors": r2["errors"].get(k, [])},
            }
    return {
        "name": name,
        "contract": contract_path,
        "extracted_by": f"two readings via OpenRouter ({r1['model']}; {r2['model']}), "
                        f"{dt.date.today().isoformat()}; a field is kept only when both agree",
        "fields": fields,
        "disputed": disputed,
    }


def extract(name: str, contract_path: Path, models: tuple[str, str], transport: Transport) -> dict:
    contract = contract_path.read_text(encoding="utf-8")
    if not clauses(contract):
        raise SystemExit(f"no clauses found in {contract_path}")
    r1 = read_once(models[0], contract, transport)
    r2 = read_once(models[1], contract, transport)
    doc = combine(name, contract_path.relative_to(ROOT).as_posix(), r1, r2)
    validate(doc)
    if check_quotes(doc, contract):
        raise SchemaError("; ".join(check_quotes(doc, contract)))
    return doc


# --- CLI ----------------------------------------------------------------------------------

def prepare(src: Path, name: str, out: Path) -> Path:
    """The contract text the readings quote from: the source itself if it is markdown the clause
    reader understands, else a normalized copy `<out>/<name>.contract.md`."""
    if src.suffix.lower() == ".md" and src.resolve().is_relative_to(ROOT) and clauses(src.read_text(encoding="utf-8")):
        return src.resolve()
    dst = out / f"{name}.contract.md"
    dst.write_text(normalize(read_text(src)), encoding="utf-8")
    return dst


def write_outputs(doc: dict, json_path: Path) -> list[Path]:
    """Lean module and report. Committed examples: SlLaw/Gen/Contract + results/. Otherwise next to
    the JSON, with Lean run on the module."""
    lean_src = render_lean(doc, json_path)
    report = render_report(doc)
    if json_path.parent.resolve() == CONTRACTS.resolve():
        paths = [GEN_DIR / f"{module_name(doc)}.lean", RESULTS / f"contract_{doc['name']}.md"]
    else:
        paths = [json_path.with_suffix(".lean"), json_path.with_suffix(".md")]
    paths[0].write_text(lean_src, encoding="utf-8")
    paths[1].write_text(report, encoding="utf-8")
    return paths


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("contract", type=Path)
    ap.add_argument("--name", required=True, help="lowercase identifier, e.g. acme_2027")
    ap.add_argument("--out", type=Path, default=PRIVATE)
    args = ap.parse_args(argv)
    load_env()
    models = (os.environ.get("OPENROUTER_MODEL_1", DEFAULT_MODELS[0]),
              os.environ.get("OPENROUTER_MODEL_2", DEFAULT_MODELS[1]))
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    contract_path = prepare(args.contract, args.name, out)
    doc = extract(args.name, contract_path, models, openrouter)
    json_path = out / f"{args.name}.json"
    json_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lean, report = write_outputs(doc, json_path)
    print(f"wrote {json_path}, {lean}, {report}")
    if doc["disputed"]:
        print(f"disputed (treated as not stated): {', '.join(doc['disputed'])}")
    if json_path.parent == CONTRACTS.resolve():
        print("now run: lake build")
        return
    r = subprocess.run(["lake", "env", "lean", str(lean)], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"Lean rejected {lean}:\n{r.stdout}{r.stderr}")
    print(f"Lean checked {lean}; sha256 of contract {_sha(contract_path)}")


if __name__ == "__main__":
    main()
