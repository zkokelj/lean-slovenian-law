"""Generate the EU reference data, its Lean checks and the report from the pinned inputs.

    uv run python -m sltools.euref_gen

Offline and repeatable: reads the acts in `data/raw/` (ratifications of treaties left out) and the
Cellar snapshot in `data/eu/refs/`, and writes

- `SlLaw/Gen/EURefs/Acts.lean`: the snapshot, one `EuAct` per cited act that Cellar has;
- `SlLaw/Gen/EURefs/<act>.lean`: the citations of one act with certificates and theorems;
- `SlLaw/Gen/EURefs/All.lean`: imports them, with the facts about all of them together;
- `data/eu/refs/citations.csv` and `unresolved.csv`: every citation; every one not resolved;
- `results/eu_references.md`, `eu_ref_candidates.csv` and `eu_not_in_force.csv`: the report.

Run it again after a change to the parser or to the pinned texts. It stops when a text cites an act
or an article that the snapshot was never asked about; `sltools.euref_cellar` then has to be rerun.
"""
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path

from sltools.euref import _DATE, EuCitation, Unresolved, _iso, extract_eu
from sltools.gen_lean import ACTS, MANIFEST, ROOT, ActSpec, _list, lean_str
from sltools.parse import Article, Paragraph, load_elements, parse_act

DATA = ROOT / "data" / "eu" / "refs"
OUT = ROOT / "SlLaw" / "Gen" / "EURefs"
RESULTS = ROOT / "results"

_KIND = {"R": "regulation", "L": "directive", "D": "decision", "F": "frameworkDecision",
         "H": "recommendation", "E": "cfsp"}
# citations that rely on the act itself, not on its place in another act's title or history
MAIN_ROLES = ("cite", "shortDef", "transposed")


def title_date(title: str) -> str | None:
    """The date in an EU act's Slovenian title, "Direktiva Sveta … z dne 14. decembra 2022 o …"."""
    m = re.match(rf".{{0,120}}?\bz dne\s+{_DATE}", title)
    return _iso(m) if m else None


def eu_specs() -> list[ActSpec]:
    """The acts read: the corpus without the ratifications of treaties."""
    rat = {e["key"] for e in json.loads(MANIFEST.read_text(encoding="utf-8")) if e.get("ratification")}
    return [s for s in ACTS if s.prefix not in rat]


@cache
def eu_acts() -> list[tuple[str, list[Article]]]:
    return [(s.module, parse_act(load_elements(s.raw))) for s in eu_specs()]


@cache
def corpus_citations() -> tuple[list[EuCitation], list[Unresolved]]:
    found, left = [], []
    for m, act in eu_acts():
        f, u = extract_eu(m, act)
        found += f
        left += u
    return found, left


class StaleSnapshot(SystemExit):
    pass


def last_part(r: EuCitation) -> tuple[str, ...]:
    """The articles after the last "N. člen, " in the quote; all of them if there is only one "člen"."""
    tail = re.split(r"\bčlen\w*\s*(?:,|\s(?:in|ter|ali|oziroma)\s)\s*", r.quote)[-1]
    if tail == r.quote:
        return r.arts
    found, _ = extract_eu("", [Article("", "", "in_force", "", [Paragraph(None, tail)])])
    return found[0].arts if found and found[0].arts else r.arts


@dataclass
class Snapshot:
    info: dict
    acts: list[dict]  # by CELEX number
    lists: dict[str, dict]  # articles.jsonl by CELEX

    @classmethod
    def load(cls, data: Path = DATA) -> "Snapshot":
        def rows(name: str) -> list[dict]:
            return [json.loads(x) for x in (data / name).read_text(encoding="utf-8").splitlines()]
        return cls(json.loads((data / "snapshot.json").read_text(encoding="utf-8")), rows("acts.jsonl"),
                   {r["celex"]: r for r in rows("articles.jsonl")})

    def __post_init__(self) -> None:
        self.index = {a["celex"]: i for i, a in enumerate(self.acts)}
        for a in self.acts:  # the title's own date, where Cellar's date of the document is another
            d = title_date(a["title_sl"])
            if d and d not in a["dates"]:
                a["dates"].append(d)

    def get(self, celex: str) -> dict | None:
        i = self.index.get(celex)
        return None if i is None else self.acts[i]

    def missing(self, r: EuCitation) -> list[str]:
        """Cited articles that no version read of the act has."""
        held = self.lists.get(r.celex)
        return [a for a in r.arts if a not in held["articles"]] if held else []

    def date_differs(self, r: EuCitation) -> bool:
        a = self.get(r.celex)
        return bool(a and r.date and r.date not in a["dates"])

    def apply(self, found: list[EuCitation], left: list[Unresolved]) -> list[EuCitation]:
        """Citations with sector 4 numbers put right; stops if the snapshot does not cover them. In
        "(77. člen, 63.b člen Izvedbene uredbe …)" the first article may be the citing act's own: when
        the EU act lacks an article named before the last "člen", only the last part is kept and the
        list is added to `left`."""
        s4, absent = self.info["sector4"], set(self.info["not_in_cellar"])
        out = [replace(r, celex=s4.get(r.celex, r.celex)) for r in found]
        new = sorted({r.celex for r in out if r.celex not in self.index and r.celex not in absent})
        if new:
            raise StaleSnapshot(f"not in the snapshot's query: {', '.join(new)}; rerun sltools.euref_cellar status")
        for i, r in enumerate(out):
            last = last_part(r) if self.missing(r) else r.arts
            if last != r.arts and not self.missing(replace(r, arts=last)):
                out[i] = replace(r, arts=last)
                left.append(Unresolved(r.act, r.citing, r.citing_par, "list that may begin with the citing act's own "
                                       "articles (only its last part is kept)", r.quote, r.pos))
        late = sorted({f"{r.celex} Art. {a}" for r in out for a in self.missing(r)
                       if a not in self.lists[r.celex]["missing"]})
        if late:
            raise StaleSnapshot(f"not looked up in later versions: {', '.join(late)}; rerun sltools.euref_cellar articles")
        return out


# --- Lean -----------------------------------------------------------------------------------------

def _sha(*paths: Path) -> str:
    return hashlib.sha256(b"".join(p.read_bytes() for p in paths)).hexdigest()


def _strs(xs) -> str:
    return "[" + ", ".join(lean_str(x) for x in xs) + "]"


def _some(x: str | None) -> str:
    return "none" if x is None else f"some {x}"


def render_acts(snap: Snapshot, data: Path = DATA) -> str:
    def entry(a: dict) -> str:
        held = snap.lists.get(a["celex"])
        flag = None if a["in_force"] is None else str(a["in_force"]).lower()
        return (f"{{ celex := {lean_str(a['celex'])}, kind := .{_KIND[a['celex'][5]]}, title := {lean_str(a['title_sl'])}, "
                f"dates := {_strs(a['dates'])}, inForce := {_some(flag)}, repealedBy := {_strs(a['repealed_by'])}, "
                f"articles := {_some(_strs(held['articles']) if held else None)} }}")
    return ("-- GENERATED by tools/sltools/euref_gen.py from data/eu/refs/acts.jsonl and articles.jsonl "
            f"sha256 {_sha(data / 'acts.jsonl', data / 'articles.jsonl')}. Do not edit.\n"
            "import SlLaw.Kernel.EuRefs\n\n"
            "namespace SlLaw.EURefs\n\nset_option maxRecDepth 100000\n\n"
            f"/-- The cited EU acts that Cellar has, as of {snap.info['date']}, by CELEX number.\n"
            "Source: Cellar, © European Union. -/\n"
            f"def euActs : List EuAct := {_list(entry(a) for a in snap.acts)}\n\n"
            "end SlLaw.EURefs\n")


def _cert(r: EuCitation, snap: Snapshot) -> str:
    i = snap.index.get(r.celex)
    if i is None:
        return "none"
    held = snap.lists.get(r.celex)
    arts = [_some(str(held["articles"].index(a)) if a in held["articles"] else None) if held else "some 0" for a in r.arts]
    return f"some ⟨{i}, [{', '.join(arts)}], {str(not snap.date_differs(r)).lower()}⟩"


def _tuples(xs: list[tuple]) -> str:
    return _list("(" + ", ".join(x if x.startswith("[") else lean_str(x) for x in t) + ")" for t in xs) if xs else "[]"


def _act_lists(rs: list[EuCitation], snap: Snapshot) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """The exceptions of one act: unknown acts, missing articles, other dates."""
    return ([(r.citing, r.celex) for r in rs if r.celex not in snap.index],
            [(r.citing, r.celex, _strs(snap.missing(r))) for r in rs if snap.missing(r)],
            [(r.citing, r.celex, r.date) for r in rs if snap.date_differs(r)])


UNKNOWN = "(fun r => !euKnown euActs r)).map\n      (fun r => (r.citing, r.celex))"
MISSING = ("(fun r => euKnown euActs r && !(euMissingArts euActs r).isEmpty)).map\n"
           "      (fun r => (r.citing, r.celex, euMissingArts euActs r))")
UNDATED = ("(fun r => euKnown euActs r && !euDated euActs r)).map\n"
           "      (fun r => (r.citing, r.celex, r.date.getD \"\"))")


def render_act(spec: ActSpec, rs: list[EuCitation], snap: Snapshot) -> str:
    x = spec.prefix
    entries = (f"{{ citing := {lean_str(r.citing)}, citingPar := {r.citing_par}, celex := {lean_str(r.celex)}, "
               f"arts := {_strs(r.arts)}, role := .{r.role}, "
               f"date := {_some(lean_str(r.date) if r.date else None)}, quote := {lean_str(r.quote)} }}" for r in rs)
    unknown, missing, undated = _act_lists(rs, snap)
    return (f"-- GENERATED by tools/sltools/euref_gen.py from {spec.raw.relative_to(ROOT).as_posix()} "
            f"sha256 {_sha(spec.raw)}. Do not edit.\n"
            "import SlLaw.Gen.EURefs.Acts\n\n"
            "namespace SlLaw.EURefs\n\nset_option maxRecDepth 100000\n\n"
            f"/-- Citations of EU acts in {spec.label.split(' (')[0]}, in text order. -/\n"
            f"def {x}EuRefs : List EuRef := {_list(entries)}\n\n"
            "/-- For each citation, the index of its act and of its articles in `euActs`. -/\n"
            f"def {x}EuCerts : List (Option EuCert) := {_list(_cert(r, snap) for r in rs)}\n\n"
            f"theorem {x}_eu_certs_ok : euCertsOk euActs {x}EuRefs {x}EuCerts = true := by decide +kernel\n\n"
            "/-- Citations of an act that is not in the snapshot, as (citing article, CELEX). -/\n"
            f"theorem {x}_eu_unknown :\n    ({x}EuRefs.filter {UNKNOWN} = {_tuples(unknown)} := by\n"
            f"  rw [euUnknown_of_certs _ _ _ {x}_eu_certs_ok]; decide +kernel\n\n"
            "/-- Citations of an article the act does not have, as (citing article, CELEX, articles). -/\n"
            f"theorem {x}_eu_missing :\n    ({x}EuRefs.filter {MISSING} = {_tuples(missing)} := by\n"
            f"  rw [euMissing_of_certs' _ _ _ {x}_eu_certs_ok]; decide +kernel\n\n"
            "/-- Citations with a date other than the act's, as (citing article, CELEX, date written). -/\n"
            f"theorem {x}_eu_undated :\n    ({x}EuRefs.filter {UNDATED} = {_tuples(undated)} := by\n"
            f"  rw [euUndated_of_certs' _ _ _ {x}_eu_certs_ok]; decide +kernel\n\n"
            "end SlLaw.EURefs\n")


def render_all(by_act: list[tuple[ActSpec, list[EuCitation]]], snap: Snapshot) -> str:
    def total(name: str, doc: str, pred: str, k: int) -> str:
        rows = [(s.module, *t) for s, rs in by_act for t in _act_lists(rs, snap)[k]]
        return (f"/-- {doc} -/\ntheorem {name} :\n"
                f"    euCorpus.flatMap (fun p => ((p.2.filter {pred}).map (p.1, ·)) =\n    {_tuples(rows)} := by\n"
                f"  simp only [euCorpus, List.flatMap_cons, List.flatMap_nil,\n    "
                + ", ".join(f"{s.prefix}_{name}" for s, _ in by_act) + "]\n  rfl\n\n")
    n = sum(len(rs) for _, rs in by_act)
    return ("-- GENERATED by tools/sltools/euref_gen.py from the pinned texts and data/eu/refs. Do not edit.\n"
            + "".join(f"import SlLaw.Gen.EURefs.{s.module}\n" for s, _ in by_act)
            + "\nnamespace SlLaw.EURefs\n\nset_option maxRecDepth 100000\n\n"
            "/-- The citations of EU acts by citing act. -/\n"
            f"def euCorpus : List (String × List EuRef) := {_list(f'({lean_str(s.module)}, {s.prefix}EuRefs)' for s, _ in by_act)}\n\n"
            f"theorem eu_ref_count : (euCorpus.map (·.2.length)).sum = {n} := by decide +kernel\n\n"
            + total("eu_unknown", "Every cited EU act is in the snapshot, except these: (citing act, article, CELEX).", UNKNOWN, 0)
            + total("eu_missing", "Every cited article is in the article list of its act, where one is held, except these:\n"
                    "(citing act, article, CELEX, articles). Acts not in the snapshot are left out.", MISSING, 1)
            + total("eu_undated", "Every date written after a number is the act's date, except these:\n"
                    "(citing act, article, CELEX, date written). Acts not in the snapshot are left out.", UNDATED, 2)
            + "end SlLaw.EURefs\n")


# --- report ---------------------------------------------------------------------------------------

def _year_number(celex: str) -> str:
    return f"{celex[1:5]}/{int(celex[6:10])}"


def one_edit(a: str, b: str) -> bool:
    """One character changed, added or dropped, or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[k + 1:] == b[k + 1:] or a[k:] == b[k + 1:] or a[k + 1:] == b[k:] or (
        a[k:k + 2] == b[k:k + 2][::-1] and a[k + 2:] == b[k + 2:])


def suggestions(r: EuCitation, snap: Snapshot, own: set[str]) -> list[tuple[str, str]]:
    """Acts of the snapshot the citation may have meant, with the reasons: the best ones by the
    number, the date and what else the citing act cites. Inferred, not read from the text."""
    year, num = r.celex[1:5], int(r.celex[6:10])
    scored = []
    for a in snap.acts:
        c = a["celex"]
        if c == r.celex:
            continue
        y, n, kind = c[1:5], int(c[6:10]), c[5] == r.celex[5]
        same_date = r.date in a["dates"]
        reasons = {"same date": 3 * same_date,
                   "one character off": 2 * one_edit(f"{y}/{n}", f"{year}/{num}"),
                   "year and number swapped": 2 * (num in (int(y), int(y) % 100) and n in (int(year), int(year) % 100)),
                   "same number, other year": kind and n == num and y != year,
                   "same number, other kind of act": 2 * (y == year and n == num)}
        by_number = sum(reasons.values()) - reasons["same date"]
        if not by_number or by_number == 1 and not (same_date or c in own):
            continue
        reasons["cited elsewhere in this act"] = c in own
        scored.append((sum(reasons.values()) + kind, c, ", ".join(k for k, v in reasons.items() if v)))
    best = max((s for s, *_ in scored), default=0)
    return [(c, why) for s, c, why in scored if s == best]


def candidates(found: list[EuCitation], snap: Snapshot) -> list[dict]:
    own = defaultdict(set)
    for r in found:
        own[r.act].add(r.celex)
    rows = []
    for r in found:
        base = {"act": r.act, "article": r.citing, "par": r.citing_par, "celex": r.celex, "role": r.role,
                "note": r.note, "quote": r.quote}
        a = snap.get(r.celex)
        if a is None:
            sug = suggestions(r, snap, own[r.act])
            rows.append({"check": "no such act", **base, "detail": f"date written: {r.date}" if r.date else "",
                         "suggestion": "; ".join(f"{c} ({w})" for c, w in sug)})
            continue
        if miss := snap.missing(r):
            src = snap.lists[r.celex]
            detail = f"no Art. {', '.join(miss)}; versions read: {', '.join(s['celex'] for s in src['sources'])}"
            if src["versions_without_formex"]:
                detail += f"; {len(src['versions_without_formex'])} versions could not be read"
            rows.append({"check": "no such article", **base, "detail": detail, "suggestion": "; ".join(
                f"{c} ({w})" for c, w in suggestions(r, snap, own[r.act])
                if c in snap.lists and not snap.missing(replace(r, celex=c)))})
        if snap.date_differs(r):
            sug = [(c, w) for c, w in suggestions(r, snap, own[r.act]) if "same date" in w]
            rows.append({"check": "other date", **base, "detail": f"written {r.date}, act dated {' or '.join(a['dates'])}",
                         "suggestion": "; ".join(f"{c} ({w})" for c, w in sug)})
    order = {"no such act": 0, "no such article": 1, "other date": 2}
    return sorted(rows, key=lambda x: order[x["check"]])


def not_in_force(found: list[EuCitation], snap: Snapshot) -> list[dict]:
    """One row per citing act and EU act not in force, citations in a main role only."""
    groups: dict[tuple[str, str], list[EuCitation]] = defaultdict(list)
    for r in found:
        a = snap.get(r.celex)
        if a and a["in_force"] is False and r.role in MAIN_ROLES and not r.note:
            groups[r.act, r.celex].append(r)
    out = []
    for (m, c), rs in groups.items():
        a = snap.get(c)
        out.append({"act": m, "celex": c, "citations": len(rs), "articles": " ".join(dict.fromkeys(r.citing for r in rs)),
                    "repealed_by": " ".join(a["repealed_by"]), "title_sl": a["title_sl"], "quote": rs[0].quote})
    return out


def _csv(rows: list[dict], fields: list[str]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def _cell(s: str, limit: int = 260) -> str:
    s = s.replace("|", "\\|")
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + " …"


def _where(x: dict) -> str:
    par = f"({x['par']})" if x["par"] else ""
    return f"{x['act']} {x['article']}{par}"


def render_report(found: list[EuCitation], left: list[Unresolved], snap: Snapshot,
                  cands: list[dict], nif: list[dict]) -> str:
    by = Counter(c["check"] for c in cands)
    cited = {r.celex for r in found}
    arts = sum(1 for r in found if r.arts)
    checked = sum(1 for r in found if r.arts and r.celex in snap.lists)
    reasons = Counter(u.reason for u in left)
    out = [f"""# References to EU law: report

GENERATED by `tools/sltools/euref_gen.py`. Informational check, not legal advice.

**These are candidates, not confirmed errors.** They were found in the unofficial consolidated texts of PIS and have not been checked against the Uradni list RS, which alone is authoritative: a slip may exist only in the PIS text. "No such act" means that Cellar, the EU Publications Office's database, had no act with that number on {snap.info['date']}. Suggested acts are inferred from the number and the date, not read from the text.

{len(found):,} citations in {len({r.act for r in found})} acts (ratifications of treaties not read), to {len(cited):,} EU acts. {arts:,} cite an article, and an article list is held for {checked:,} of those. {sum(1 for r in found if r.date):,} give a date. {len(left)} more could not be resolved and are listed in `data/eu/refs/unresolved.csv`. Module names stand for the acts (`data/acts.json`).

| Check | Citations |
|---|---|
| no such act | {by['no such act']} |
| no such article | {by['no such article']} |
| other date than the act's | {by['other date']} |
| acts not in force (pairs of Slovenian and EU act; not an error) | {len(nif)} |

The first three lists are the exceptions in the theorems `eu_unknown`, `eu_missing` and `eu_undated` (`SlLaw/Gen/EURefs/All.lean`). The kernel proves that they are complete for the extracted citations and this snapshot; the extraction itself is mechanical.
"""]
    heads = {"no such act": ("No such act", "Suggested act (inferred)"), "no such article": ("No such article", "Act that has it (inferred)"),
             "other date": ("Date differs from the act's", "Other act with that date (inferred)")}
    for check, (title, sug) in heads.items():
        rows = [c for c in cands if c["check"] == check]
        out.append(f"\n## {title}\n\n| Where | Cited | Words | Detail | {sug} |\n|---|---|---|---|---|\n")
        for c in rows:
            role = "" if c["role"] in MAIN_ROLES else f" ({c['role']})"
            out.append(f"| {_where(c)} | {c['celex']}{role} | »{_cell(c['quote'])}« | {c['detail']} | {c['suggestion']} |\n")
    top = defaultdict(list)
    for x in nif:
        top[x["celex"]].append(x)
    out.append(f"\n## Acts not in force\n\nNot errors, and by Cellar's in-force flag only; an act with no repealing act given may have expired, as the state aid regulations do. An act that repeals another usually says that references to the old act "
               "count as references to the new one, often with a table of corresponding articles. Citations inside titles and "
               f"amendment histories are left out. {len(nif)} pairs, {len(top)} EU acts; all are in `eu_not_in_force.csv`. "
               "The 40 cited by the most Slovenian acts:\n\n| EU act | Title | Repealed by | Cited by |\n|---|---|---|---|\n")
    for c, xs in sorted(top.items(), key=lambda t: (-len(t[1]), t[0]))[:40]:
        names = ", ".join(x["act"] for x in xs[:8]) + (f" and {len(xs) - 8} more" if len(xs) > 8 else "")
        out.append(f"| {c} | {_cell(xs[0]['title_sl'], 140)} | {xs[0]['repealed_by'] or 'none given'} | {names} |\n")
    out.append("\n## Not resolved\n\n| Reason | Count |\n|---|---|\n"
               + "".join(f"| {k} | {n} |\n" for k, n in sorted(reasons.items(), key=lambda t: (-t[1], t[0]))))
    out.append("\nSource of the EU data: Cellar, © European Union, reused under Commission Decision 2011/833/EU.\n")
    return "".join(out)


def outputs() -> dict[Path, str]:
    snap = Snapshot.load()
    raw, left = corpus_citations()
    left = list(left)
    found = snap.apply(raw, left)
    groups = defaultdict(list)
    for r in found:
        groups[r.act].append(r)
    by_act = [(s, groups[s.module]) for s in eu_specs() if s.module in groups]
    cands, nif = candidates(found, snap), not_in_force(found, snap)
    files = {OUT / "Acts.lean": render_acts(snap), OUT / "All.lean": render_all(by_act, snap)}
    files |= {OUT / f"{s.module}.lean": render_act(s, rs, snap) for s, rs in by_act}
    files[DATA / "citations.csv"] = _csv(
        [{"act": r.act, "article": r.citing, "par": r.citing_par, "celex": r.celex, "eu_articles": " ".join(r.arts),
          "role": r.role, "date": r.date or "", "via": r.via, "note": "yes" if r.note else ""} for r in found],
        ["act", "article", "par", "celex", "eu_articles", "role", "date", "via", "note"])
    files[DATA / "unresolved.csv"] = _csv(
        [{"act": u.act, "article": u.citing, "par": u.citing_par, "reason": u.reason, "quote": u.quote} for u in left],
        ["act", "article", "par", "reason", "quote"])
    files[RESULTS / "eu_references.md"] = render_report(found, left, snap, cands, nif)
    files[RESULTS / "eu_ref_candidates.csv"] = _csv(
        [{**c, "note": "yes" if c["note"] else ""} for c in cands],
        ["check", "act", "article", "par", "celex", "role", "note", "detail", "suggestion", "quote"])
    files[RESULTS / "eu_not_in_force.csv"] = _csv(
        nif, ["act", "celex", "citations", "articles", "repealed_by", "title_sl", "quote"])
    return files


def main() -> None:
    files = outputs()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in set(OUT.glob("*.lean")) - set(files):
        old.unlink()
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
    print(f"wrote {len(files)} files: SlLaw/Gen/EURefs/, data/eu/refs/ and results/")


if __name__ == "__main__":
    main()
