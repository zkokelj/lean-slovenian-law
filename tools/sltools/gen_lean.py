"""Generate Lean data (articles and internal references) for each act from its pinned PIS JSON.

CLI: uv run python -m sltools.gen_lean
"""
import csv
import hashlib
import io
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from sltools.parse import Article, load_elements, parse_act
from sltools.refs import PyRef, extract_refs
from sltools.relrefs import _PAR_STATUS, RelRef, extract_relative
from sltools.xrefs import XRef, act_name, extract_xrefs

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
GEN_DIR = ROOT / "SlLaw" / "Gen" / "ZDR1"
ARTICLES_OUT = GEN_DIR / "Articles.lean"
REFS_OUT = GEN_DIR / "Refs.lean"

_STATUS = {"in_force": ".inForce", "repealed": ".repealed", "struck": ".struck", "annulled": ".annulled"}


@dataclass(frozen=True)
class ActSpec:
    """One act: its pinned input and the Lean module, namespace and names it generates."""
    raw: Path
    module: str  # folder under SlLaw/Gen/ and namespace suffix, e.g. "ZDR1"
    prefix: str  # Lean name prefix, e.g. "zdr1" gives zdr1Articles
    label: str  # e.g. "ZDR-1 (NPB 14)"
    targets: bool = False  # also write <prefix>RefTargets (for acts too large for List.contains)
    optional: bool = False  # RefTargets as List (Option Nat): none for a reference that does not resolve
    register: str = ""  # PIS register entry in data/raw/ (title, abbreviation, Uradni list citation)
    valid_until: str = ""  # PIS "velja do" for an act no longer in force but still applied

    @property
    def gen_dir(self) -> Path:
        return ROOT / "SlLaw" / "Gen" / self.module


ZDR1 = ActSpec(RAW, "ZDR1", "zdr1", "ZDR-1 (NPB 14)", register="zdr1_register.json")
ZVPOT1 = ActSpec(ROOT / "data" / "raw" / "zvpot1_npb01_662020552.json", "ZVPot1", "zvpot1", "ZVPot-1 (NPB 1)",
                 register="zvpot1_register.json")
ZGD1 = ActSpec(ROOT / "data" / "raw" / "zgd1_npb24_603422892.json", "ZGD1", "zgd1", "ZGD-1 (NPB 24)", targets=True,
               register="zgd1_register.json")
ZPP = ActSpec(ROOT / "data" / "raw" / "zpp_npb30_161587001.json", "ZPP", "zpp", "ZPP (NPB 30)", targets=True,
              register="zpp_register.json")
OZ = ActSpec(ROOT / "data" / "raw" / "oz_npb04_4903572.json", "OZ", "oz", "OZ (NPB 4)", targets=True,
             register="oz_register.json")
MANIFEST = ROOT / "data" / "acts.json"


@dataclass(frozen=True)
class CorpusAct:
    """An act from data/acts.json: generated data plus generated facts (Facts.lean)."""
    spec: ActSpec
    abbr: str


def corpus_acts() -> list[CorpusAct]:
    """Acts listed in data/acts.json, in file order."""
    if not MANIFEST.exists():
        return []
    out = []
    for e in json.loads(MANIFEST.read_text(encoding="utf-8")):
        until = e.get("valid_until", "")
        label = f"{e['abbr']} ({e['label']}" + (f", valid until {until})" if until else ")")
        spec = ActSpec(ROOT / "data" / "raw" / e["text"], e["module"], e["key"], label,
                       targets=True, optional=True, register=e["register"], valid_until=until)
        out.append(CorpusAct(spec, e["abbr"]))
    return out


ACTS = [ZDR1, ZVPOT1, ZGD1, ZPP, OZ] + [c.spec for c in corpus_acts()]


def _str_list(xs: list[str]) -> str:
    return "[" + ", ".join(lean_str(x) for x in xs) + "]"


def _pair_list(xs: list[tuple[str, str]]) -> str:
    return "[" + ", ".join(f"({lean_str(a)}, {lean_str(b)})" for a, b in xs) + "]"


def render_facts(act: list[Article], refs: list[PyRef], src: Path, spec: ActSpec) -> str:
    """Theorems whose values come from the Python extractor and are checked by the kernel.

    The values are not independent of the extractor (they are what it found); the kernel
    checks that the generated Lean data has them. `<prefix>_refs_resolve` is the real check.
    """
    n, x = spec.module, spec.prefix
    nif = [a.id for a in act if a.status != "in_force"]
    nif_set = set(nif)
    dead = [(r.citing, r.cited) for r in refs if r.cited in nif_set]
    ids = {a.id for a in act}
    unresolved = [(r.citing, r.cited) for r in refs if r.cited not in ids]
    return (
        header(src)
        + f"import SlLaw.Gen.{n}.Articles\nimport SlLaw.Gen.{n}.Refs\nimport SlLaw.Kernel.Refs\n\n"
        + f"/-! Generated facts about {spec.label}: values found by the Python extractor, checked\n"
        + "by the Lean kernel (`decide +kernel`, no compiled code). -/\n\n"
        + f"namespace SlLaw.{n}\n\n"
        + "set_option maxRecDepth 100000\n\n"
        + f"theorem {x}_article_count : {x}Articles.length = {len(act)} := by decide +kernel\n\n"
        + f"theorem {x}_not_in_force_ids :\n    {x}NotInForceIds = {_str_list(nif)} := by decide +kernel\n\n"
        + f"theorem {x}_ref_count : {x}Refs.length = {len(refs)} := by decide +kernel\n\n"
        + f"theorem {x}_ref_targets_ok : targetsOkOpt {x}ArticleIds {x}Refs {x}RefTargets = true := by\n  decide +kernel\n\n"
        + "/-- Internal references whose cited article does not exist in the act, as (citing, cited). -/\n"
        + f"theorem {x}_refs_unresolved :\n    ({x}Refs.filter (fun r => !{x}ArticleIds.contains r.cited)).map\n"
        + f"      (fun r => (r.citing, r.cited)) = {_pair_list(unresolved)} := by\n"
        + f"  rw [unresolved_of_targetsOpt _ _ _ {x}_ref_targets_ok]; decide +kernel\n\n"
        + "/-- Internal references to an article not in force, as (citing, cited). -/\n"
        + f"theorem {x}_refs_to_not_in_force :\n    ({x}Refs.filter (fun r => {x}NotInForceIds.contains r.cited)).map\n"
        + f"      (fun r => (r.citing, r.cited)) = {_pair_list(dead)} := by decide +kernel\n\n"
        + f"end SlLaw.{n}\n"
    )
_KIND = {"explicit": ".explicit", "parenthetical": ".parenthetical"}


def lean_str(s: str) -> str:
    """A Lean string literal for s."""
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return f'"{out}"'


def header(src: Path = RAW) -> str:
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    rel = src.relative_to(ROOT).as_posix()
    return f"-- GENERATED by tools/sltools/gen_lean.py from {rel} sha256 {sha}. Do not edit.\n"


def _list(items: Iterable[str]) -> str:
    lines = list(items)
    if not lines:
        return "[]"
    return "[\n" + ",\n".join(f"  {x}" for x in lines) + "\n]"


def render_articles(act: list[Article], src: Path = RAW, spec: ActSpec = ZDR1) -> str:
    n, x = spec.module, spec.prefix
    kinds = ["repealed", "struck (\"(črtan)\")"]
    if any(a.status == "annulled" for a in act):
        kinds.append("annulled (\"(razveljavljen)\")")
    not_in_force_doc = f"/-- Articles not in force: {', '.join(kinds[:-1])} or {kinds[-1]}. -/\n"
    entries = (
        f"{{ id := {lean_str(a.id)}, title := {lean_str(a.title)}, status := {_STATUS[a.status]} }}"
        for a in act
    )
    return (
        header(src)
        + "import SlLaw.Kernel.Basic\n\n"
        + f"namespace SlLaw.{n}\n\n"
        + f"/-- Articles of {spec.label} in document order. -/\n"
        + f"def {x}Articles : List Article := {_list(entries)}\n\n"
        + f"def {x}ArticleIds : List ArtId := {x}Articles.map (·.id)\n\n"
        + "/-- Articles marked \"(prenehal veljati)\". -/\n"
        + f"def {x}RepealedIds : List ArtId :=\n"
        + f"  ({x}Articles.filter (·.status == .repealed)).map (·.id)\n\n"
        + not_in_force_doc
        + f"def {x}NotInForceIds : List ArtId :=\n"
        + f"  ({x}Articles.filter (·.status != .inForce)).map (·.id)\n\n"
        + f"end SlLaw.{n}\n"
    )


def _opt_nat(n: int | None) -> str:
    return "none" if n is None else f"some {n}"


def _nat_list(xs: list[int], per_line: int = 20) -> str:
    if not xs:
        return "[]"
    rows = [", ".join(str(v) for v in xs[i:i + per_line]) for i in range(0, len(xs), per_line)]
    return "[\n" + ",\n".join(f"  {r}" for r in rows) + "\n]"


def render_refs(refs: list[PyRef], src: Path = RAW, spec: ActSpec = ZDR1,
                order: list[str] | None = None) -> str:
    """With `order` (the act's article ids), also write `<prefix>RefTargets`: for each
    reference the index of its cited article, a certificate for `targetsOk`."""
    n, x = spec.module, spec.prefix
    targets = ""
    if order is not None:
        idx = {a: i for i, a in reversed(list(enumerate(order)))}  # first occurrence
        if spec.optional:
            opt = [f"some {idx[r.cited]}" if r.cited in idx else "none" for r in refs]
            body = "[]" if not opt else "[\n" + ",\n".join(
                "  " + ", ".join(opt[i:i + 12]) for i in range(0, len(opt), 12)) + "\n]"
            targets = ("/-- For each reference, the index of its cited article in the article list, or\n"
                       "`none` if no article has the cited id. -/\n"
                       f"def {x}RefTargets : List (Option Nat) := {body}\n\n")
        else:
            ts = [idx[r.cited] for r in refs]
            targets = ("/-- For each reference, the index of its cited article in the article list. -/\n"
                       f"def {x}RefTargets : List Nat := {_nat_list(ts)}\n\n")
    entries = (
        f"{{ citing := {lean_str(r.citing)}, cited := {lean_str(r.cited)}, "
        f"citedPar := {_opt_nat(r.cited_par)}, kind := {_KIND[r.kind]} }}"
        for r in refs
    )
    return (
        header(src)
        + "import SlLaw.Kernel.Basic\n\n"
        + f"namespace SlLaw.{n}\n\n"
        + f"/-- Internal references of {spec.label.split(' (')[0]} (explicit and parenthetical), in extraction order. -/\n"
        + f"def {x}Refs : List Ref := {_list(entries)}\n\n"
        + targets
        + f"end SlLaw.{n}\n"
    )


CROSSREFS_OUT = ROOT / "SlLaw" / "Gen" / "CrossRefs.lean"
CROSSREFS_CSV = ROOT / "results" / "crossrefs.csv"


def _inputs_sha(specs: list[ActSpec]) -> str:
    """One sha256 over the inputs of several acts: of the lines "<sha256>  <file>"."""
    lines = []
    for s in specs:
        for f in (s.raw, ROOT / "data" / "raw" / s.register):
            lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n")
    return hashlib.sha256("".join(sorted(lines)).encode()).hexdigest()


def cross_refs(specs: list[ActSpec], elements: dict[str, list[dict]],
               acts: dict[str, list[Article]]) -> tuple[list[XRef], list[XRef]]:
    names = [act_name(s.module, ROOT / "data" / "raw" / s.register, elements[s.module]) for s in specs]
    orders = {m: [a.id for a in act] for m, act in acts.items()}
    found: list[XRef] = []
    other: list[XRef] = []
    for s in specs:
        f, o = extract_xrefs(s.module, acts[s.module], names, orders)
        found += f
        other += o
    return found, other


def _triples(xs: list[XRef]) -> str:
    return "[" + ", ".join(f"({lean_str(r.citing_act)}, {lean_str(r.citing)}, {lean_str(r.cited)})"
                           for r in xs) + "]"


def render_crossrefs(found: list[XRef], specs: list[ActSpec], acts: dict[str, list[Article]]) -> str:
    """References between acts, grouped by cited act, with the facts the kernel checks."""
    by_module = {s.module: s for s in specs}
    cited = [s.module for s in specs if any(r.cited_act == s.module for r in found)]
    out = [f"-- GENERATED by tools/sltools/gen_lean.py from the {len(specs)} acts' pinned texts and register "
           f"entries (sha256 of their checksums {_inputs_sha(specs)}). Do not edit.\n"]
    out += [f"import SlLaw.Gen.{m}.Articles\n" for m in cited]
    out.append("import SlLaw.Kernel.XRefs\n\n"
               "/-! References from one act of the corpus to an article of another, found by\n"
               "`tools/sltools/xrefs.py`; per cited act, the kernel checks which cite a missing article\n"
               "and which an article not in force (`decide +kernel`). -/\n\n"
               "namespace SlLaw.CrossRefs\n\nset_option maxRecDepth 100000\n\n")
    for m in cited:
        spec = by_module[m]
        x, n = spec.prefix, f"to{m}"
        rs = [r for r in found if r.cited_act == m]
        ids = [a.id for a in acts[m]]
        idx = {a: i for i, a in reversed(list(enumerate(ids)))}
        nif = {a.id for a in acts[m] if a.status != "in_force"}
        entries = (f"{{ citingAct := {lean_str(r.citing_act)}, citing := {lean_str(r.citing)}, "
                   f"citedAct := {lean_str(m)}, cited := {lean_str(r.cited)}, citedPar := {_opt_nat(r.cited_par)} }}"
                   for r in rs)
        opt = [f"some {idx[r.cited]}" if r.cited in idx else "none" for r in rs]
        targets = "[\n" + ",\n".join("  " + ", ".join(opt[i:i + 12]) for i in range(0, len(opt), 12)) + "\n]"
        ids_name, nif_name = f"SlLaw.{m}.{x}ArticleIds", f"SlLaw.{m}.{x}NotInForceIds"
        out.append(
            f"/-- References from other acts to {spec.label.split(' (')[0]}. -/\n"
            f"def {n} : List XRef := {_list(entries)}\n\n"
            f"def {n}Targets : List (Option Nat) := {targets}\n\n"
            f"theorem {n}_targets_ok : xtargetsOk {ids_name} {n} {n}Targets = true := by decide +kernel\n\n"
            f"/-- References to an article that does not exist, as (citing act, citing, cited). -/\n"
            f"theorem {n}_unresolved :\n    ({n}.filter (fun r => !{ids_name}.contains r.cited)).map\n"
            f"      (fun r => (r.citingAct, r.citing, r.cited)) = {_triples([r for r in rs if r.cited not in idx])} := by\n"
            f"  rw [xunresolved_of_targets _ _ _ {n}_targets_ok]; decide +kernel\n\n"
            f"/-- References to an article not in force, as (citing act, citing, cited). -/\n"
            f"theorem {n}_to_not_in_force :\n    ({n}.filter (fun r => {nif_name}.contains r.cited)).map\n"
            f"      (fun r => (r.citingAct, r.citing, r.cited)) = {_triples([r for r in rs if r.cited in nif])} := by\n"
            f"  decide +kernel\n\n")
    total = " + ".join(f"to{m}.length" for m in cited) or "0"
    out.append(f"theorem crossref_count : {total} = {len(found)} := by decide +kernel\n\n"
               "end SlLaw.CrossRefs\n")
    return "".join(out)


def render_crossrefs_csv(found: list[XRef], other: list[XRef], acts: dict[str, list[Article]]) -> str:
    """All matches for review, with what became of each."""
    ids = {m: {a.id: a.status for a in act} for m, act in acts.items()}
    until = {s.module: s.valid_until for s in ACTS}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["citing_act", "citing", "cited_act", "cited", "cited_par", "result", "quote"])
    for r in found:
        st = ids[r.cited_act].get(r.cited)
        res = "missing" if st is None else ("resolved" if st == "in_force" else f"not in force ({st})")
        if until.get(r.cited_act):
            res += f"; act valid until {until[r.cited_act]}"
        w.writerow([r.citing_act, r.citing, r.cited_act, r.cited, r.cited_par or "", res, r.quote])
    for r in other:
        w.writerow([r.citing_act, r.citing, r.cited_act, r.cited, r.cited_par or "",
                    r.why or "other act with the same title (Uradni list citation)", r.quote])
    return buf.getvalue()


PARAGRAPHS_ALL = ROOT / "SlLaw" / "Gen" / "Paragraphs.lean"
_PAR_KIND = {"prenehal": ".repealed", "črtan": ".struck", "razveljavljen": ".annulled"}


def par_status(text: str) -> str:
    """Lean status of a paragraph from its text: "(črtan)" and the like, else in force."""
    m = _PAR_STATUS.match(text.strip())
    if not m:
        return ".inForce"
    return next(v for k, v in _PAR_KIND.items() if m.group(1).startswith(k))


def paragraph_facts(act: list[Article], refs: list[PyRef], rel: list[RelRef]) -> dict:
    """What the Lean functions in SlLaw.Kernel.Paragraphs compute, done in Python: the values
    the generated theorems state."""
    pos = {a.id: i for i, a in reversed(list(enumerate(act)))}
    pars = [[par_status(p.text) for p in a.paragraphs] for a in act]
    targets = [pos.get(r.cited) for r in refs]
    missing, dead = [], []
    for r, t in zip(refs, targets):
        if t is None or r.cited_par is None or act[t].status != "in_force":
            continue
        n = r.cited_par
        if len(pars[t]) < n:
            missing.append((r.citing, r.cited, n))
        elif n >= 1 and pars[t][n - 1] != ".inForce":
            dead.append((r.citing, r.cited, n))
    rel_refs, certs = [], []
    for r in rel:
        if r.unit != "paragraph":
            continue
        if not r.targets:
            if r.citing_par == 0:
                rel_refs.append((r.citing, 1, None))
                certs.append(pos[r.citing])
            continue
        for c in r.targets:
            rel_refs.append((r.citing, r.citing_par + 1, c + 1))
            certs.append(pos[r.citing])
    none_before = [(a, k) for a, k, c in rel_refs if c is None]
    rel_dead = [(a, k, c) for (a, k, c), t in zip(rel_refs, certs)
                if c is not None and pars[t][c - 1] != ".inForce"]
    return {"pars": pars, "targets": targets, "missing": missing, "dead": dead, "rel": rel_refs,
            "certs": certs, "none_before": none_before, "rel_dead": rel_dead}


def _rows(items: list[str], per_line: int) -> str:
    if not items:
        return "[]"
    return "[\n" + ",\n".join("  " + ", ".join(items[i:i + per_line]) for i in range(0, len(items), per_line)) + "\n]"


def _triple_list(xs: list[tuple]) -> str:
    return "[" + ", ".join(f"({lean_str(a)}, {lean_str(b)}, {c})" if isinstance(b, str)
                           else f"({lean_str(a)}, {b}, {c})" for a, b, c in xs) + "]"


def render_paragraphs(act: list[Article], refs: list[PyRef], rel: list[RelRef], src: Path, spec: ActSpec) -> str:
    n, x = spec.module, spec.prefix
    f = paragraph_facts(act, refs, rel)
    pars = [("[" + ", ".join(ps) + "]") for ps in f["pars"]]
    targets = [("none" if t is None else f"some {t}") for t in f["targets"]]
    rel_entries = [f"{{ art := {lean_str(a)}, citing := {k}, cited := {_opt_nat(c)} }}" for a, k, c in f["rel"]]
    pair_list = "[" + ", ".join(f"({lean_str(a)}, {k})" for a, k in f["none_before"]) + "]"
    return (
        header(src)
        + f"import SlLaw.Gen.{n}.Articles\nimport SlLaw.Gen.{n}.Refs\nimport SlLaw.Kernel.Refs\n"
        + "import SlLaw.Kernel.Paragraphs\n\n"
        + f"/-! Paragraphs of {spec.label}: the status of each paragraph of each article, and the checks of\n"
        + "references to paragraphs (`SlLaw.Kernel.Paragraphs`). Values found by the Python extractor,\n"
        + "checked by the kernel (`decide +kernel`). -/\n\n"
        + f"namespace SlLaw.{n}\n\nset_option maxRecDepth 100000\n\n"
        + f"/-- Status of each paragraph of each article, in the order of `{x}Articles`. -/\n"
        + f"def {x}Paragraphs : List (List Status) := {_rows(pars, 4)}\n\n"
        + f"theorem {x}_paragraphs_aligned : {x}Paragraphs.length = {x}Articles.length := by decide +kernel\n\n"
        + f"/-- For each internal reference, the index of its cited article (`none`: no such article). -/\n"
        + f"def {x}ParTargets : List (Option Nat) := {_rows(targets, 12)}\n\n"
        + f"theorem {x}_par_targets_ok : targetsOkOpt {x}ArticleIds {x}Refs {x}ParTargets = true := by\n  decide +kernel\n\n"
        + "/-- References to a paragraph the cited article (in force) does not have, as (citing, cited, paragraph). -/\n"
        + f"theorem {x}_refs_par_missing :\n    (({x}Refs.zip {x}ParTargets).filter (citesMissingPar {x}Articles {x}Paragraphs)).map\n"
        + f"      (fun p => (p.1.citing, p.1.cited, p.1.citedPar.getD 0)) = {_triple_list(f['missing'])} := by\n  decide +kernel\n\n"
        + "/-- References to a paragraph not in force, as (citing, cited, paragraph). -/\n"
        + f"theorem {x}_refs_par_not_in_force :\n    (({x}Refs.zip {x}ParTargets).filter (citesParNotInForce {x}Articles {x}Paragraphs)).map\n"
        + f"      (fun p => (p.1.citing, p.1.cited, p.1.citedPar.getD 0)) = {_triple_list(f['dead'])} := by\n  decide +kernel\n\n"
        + "/-- Relative references to paragraphs (\"prejšnjega odstavka\"), one per cited paragraph. -/\n"
        + f"def {x}RelParRefs : List RelParRef := {_list(rel_entries)}\n\n"
        + f"def {x}RelParCerts : List Nat := {_nat_list(f['certs'])}\n\n"
        + f"theorem {x}_rel_par_ok : relParOk {x}Articles {x}Paragraphs {x}RelParRefs {x}RelParCerts = true := by\n  decide +kernel\n\n"
        + "/-- \"prejšnji odstavek\" in a first paragraph, as (article, paragraph). -/\n"
        + f"theorem {x}_rel_par_none_before :\n    ({x}RelParRefs.filter (·.cited.isNone)).map (fun r => (r.art, r.citing)) = {pair_list} := by\n  decide +kernel\n\n"
        + "/-- Relative references to a paragraph not in force, as (article, paragraph, cited paragraph). -/\n"
        + f"theorem {x}_rel_par_not_in_force :\n    (({x}RelParRefs.zip {x}RelParCerts).filter (relParNotInForce {x}Paragraphs)).map\n"
        + f"      (fun p => (p.1.art, p.1.citing, p.1.cited.getD 0)) = {_triple_list(f['rel_dead'])} := by\n  decide +kernel\n\n"
        + f"end SlLaw.{n}\n"
    )


def render_paragraphs_all(specs: list[ActSpec]) -> str:
    return (f"-- GENERATED by tools/sltools/gen_lean.py for {len(specs)} acts. Do not edit.\n"
            + "".join(f"import SlLaw.Gen.{s.module}.Paragraphs\n" for s in specs))


RELATIVE_OUT = ROOT / "SlLaw" / "Gen" / "Relative.lean"
RELATIVE_CSV = ROOT / "results" / "relative.csv"


def render_relative(rel: dict[str, list[RelRef]], specs: list[ActSpec], acts: dict[str, list[Article]]) -> str:
    """Relative references to articles ("prejšnji člen"), per act, with the kernel's checks:
    each cited article stands right before the citing one, and which are not in force."""
    mods = [s for s in specs if any(r.unit == "article" for r in rel[s.module])]
    out = [f"-- GENERATED by tools/sltools/gen_lean.py from the {len(specs)} acts' pinned texts "
           f"(sha256 of their checksums {_inputs_sha(specs)}). Do not edit.\n"]
    out += [f"import SlLaw.Gen.{s.module}.Articles\n" for s in mods]
    out.append("import SlLaw.Kernel.Relative\n\n"
               "/-! Relative references to articles (\"prejšnji člen\", \"prejšnjih dveh členov\"), found by\n"
               "`tools/sltools/relrefs.py`, as (citing, cited). The kernel checks that each cited article\n"
               "stands before the citing one (`prevOk`) and which cited articles are not in force. -/\n\n"
               "namespace SlLaw.Relative\n\nset_option maxRecDepth 100000\n\n")
    for s in mods:
        x, m = s.prefix, s.module
        ids = [a.id for a in acts[m]]
        pos = {a: i for i, a in enumerate(ids)}
        nif = {a.id for a in acts[m] if a.status != "in_force"}
        pairs, certs = [], []
        for r in rel[m]:
            if r.unit != "article":
                continue
            for c in r.targets:
                pairs.append((r.citing, c))
                certs.append((pos[r.citing], pos[r.citing] - pos[c]))
        body = "[\n" + ",\n".join("  " + ", ".join(f"({t}, {k})" for t, k in certs[i:i + 10])
                                   for i in range(0, len(certs), 10)) + "\n]"
        ids_name, nif_name = f"SlLaw.{m}.{x}ArticleIds", f"SlLaw.{m}.{x}NotInForceIds"
        dead = [p for p in pairs if p[1] in nif]
        out.append(
            f"/-- \"prejšnji člen\" and the like in {s.label.split(' (')[0]}, as (citing, cited). -/\n"
            f"def {x}RelRefs : List (ArtId × ArtId) := {_pair_list(pairs)}\n\n"
            f"def {x}RelCerts : List (Nat × Nat) := {body}\n\n"
            f"theorem {x}_rel_cited_before : prevOk {ids_name} {x}RelRefs {x}RelCerts = true := by decide +kernel\n\n"
            f"/-- Relative references to an article not in force, as (citing, cited). -/\n"
            f"theorem {x}_rel_to_not_in_force :\n    {x}RelRefs.filter (fun p => {nif_name}.contains p.2) = "
            f"{_pair_list(dead)} := by\n  decide +kernel\n\n")
    out.append("end SlLaw.Relative\n")
    return "".join(out)


def render_relative_csv(rel: dict[str, list[RelRef]]) -> str:
    """Relative references with something to look at: nothing before, or not in force."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["act", "citing", "citing_paragraph", "unit", "targets", "problem", "quote"])
    for m, rs in rel.items():
        for r in rs:
            if r.problem:
                tg = " ".join(str(t + 1) if isinstance(t, int) else t for t in r.targets)
                w.writerow([m, r.citing, r.citing_par + 1, r.unit, tg, r.problem, r.quote])
    return buf.getvalue()


def render_corpus(corpus: list[CorpusAct]) -> str:
    sha = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
    return (f"-- GENERATED by tools/sltools/gen_lean.py from data/acts.json sha256 {sha}. Do not edit.\n"
            + "".join(f"import SlLaw.Gen.{c.spec.module}.Facts\n" for c in corpus))


def main() -> None:
    elements: dict[str, list[dict]] = {}
    acts: dict[str, list[Article]] = {}
    for spec in ACTS:
        elements[spec.module] = load_elements(spec.raw)
        act = acts[spec.module] = parse_act(elements[spec.module])
        refs = extract_refs(act)
        spec.gen_dir.mkdir(parents=True, exist_ok=True)
        arts_out, refs_out = spec.gen_dir / "Articles.lean", spec.gen_dir / "Refs.lean"
        arts_out.write_text(render_articles(act, spec.raw, spec), encoding="utf-8")
        order = [a.id for a in act] if spec.targets else None
        refs_out.write_text(render_refs(refs, spec.raw, spec, order), encoding="utf-8")
        print(f"wrote {arts_out.relative_to(ROOT)} ({len(act)} articles)")
        print(f"wrote {refs_out.relative_to(ROOT)} ({len(refs)} refs)")
    for c in corpus_acts():
        act = acts[c.spec.module]
        out = c.spec.gen_dir / "Facts.lean"
        out.write_text(render_facts(act, extract_refs(act), c.spec.raw, c.spec), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}")
    corpus = corpus_acts()
    if corpus:
        out = ROOT / "SlLaw" / "Gen" / "Corpus.lean"
        out.write_text(render_corpus(corpus), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({len(corpus)} acts)")
    found, other = cross_refs(ACTS, elements, acts)
    CROSSREFS_OUT.write_text(render_crossrefs(found, ACTS, acts), encoding="utf-8")
    CROSSREFS_CSV.write_text(render_crossrefs_csv(found, other, acts), encoding="utf-8")
    print(f"wrote {CROSSREFS_OUT.relative_to(ROOT)} ({len(found)} refs between acts; {len(other)} to other acts)")
    rel = {m: extract_relative(act) for m, act in acts.items()}
    for spec in ACTS:
        out = spec.gen_dir / "Paragraphs.lean"
        act = acts[spec.module]
        out.write_text(render_paragraphs(act, extract_refs(act), rel[spec.module], spec.raw, spec), encoding="utf-8")
    PARAGRAPHS_ALL.write_text(render_paragraphs_all(ACTS), encoding="utf-8")
    print(f"wrote {PARAGRAPHS_ALL.relative_to(ROOT)} and Paragraphs.lean for {len(ACTS)} acts")
    RELATIVE_OUT.write_text(render_relative(rel, ACTS, acts), encoding="utf-8")
    RELATIVE_CSV.write_text(render_relative_csv(rel), encoding="utf-8")
    print(f"wrote {RELATIVE_OUT.relative_to(ROOT)} ({sum(len(v) for v in rel.values())} relative refs)")


if __name__ == "__main__":
    main()
