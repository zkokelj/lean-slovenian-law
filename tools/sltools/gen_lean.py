"""Generate Lean data (articles and internal references) for each act from its pinned PIS JSON.

CLI: uv run python -m sltools.gen_lean
"""
import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from sltools.parse import Article, load_elements, parse_act
from sltools.refs import PyRef, extract_refs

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

    @property
    def gen_dir(self) -> Path:
        return ROOT / "SlLaw" / "Gen" / self.module


ZDR1 = ActSpec(RAW, "ZDR1", "zdr1", "ZDR-1 (NPB 14)")
ZVPOT1 = ActSpec(ROOT / "data" / "raw" / "zvpot1_npb01_662020552.json", "ZVPot1", "zvpot1", "ZVPot-1 (NPB 1)")
ZGD1 = ActSpec(ROOT / "data" / "raw" / "zgd1_npb24_603422892.json", "ZGD1", "zgd1", "ZGD-1 (NPB 24)", targets=True)
ZPP = ActSpec(ROOT / "data" / "raw" / "zpp_npb30_161587001.json", "ZPP", "zpp", "ZPP (NPB 30)", targets=True)
OZ = ActSpec(ROOT / "data" / "raw" / "oz_npb04_4903572.json", "OZ", "oz", "OZ (NPB 4)", targets=True)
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
        spec = ActSpec(ROOT / "data" / "raw" / e["text"], e["module"], e["key"],
                       f"{e['abbr']} ({e['label']})", targets=True, optional=True)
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


def render_corpus(corpus: list[CorpusAct]) -> str:
    sha = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
    return (f"-- GENERATED by tools/sltools/gen_lean.py from data/acts.json sha256 {sha}. Do not edit.\n"
            + "".join(f"import SlLaw.Gen.{c.spec.module}.Facts\n" for c in corpus))


def main() -> None:
    for spec in ACTS:
        act = parse_act(load_elements(spec.raw))
        refs = extract_refs(act)
        spec.gen_dir.mkdir(parents=True, exist_ok=True)
        arts_out, refs_out = spec.gen_dir / "Articles.lean", spec.gen_dir / "Refs.lean"
        arts_out.write_text(render_articles(act, spec.raw, spec), encoding="utf-8")
        order = [a.id for a in act] if spec.targets else None
        refs_out.write_text(render_refs(refs, spec.raw, spec, order), encoding="utf-8")
        print(f"wrote {arts_out.relative_to(ROOT)} ({len(act)} articles)")
        print(f"wrote {refs_out.relative_to(ROOT)} ({len(refs)} refs)")
    for c in corpus_acts():
        act = parse_act(load_elements(c.spec.raw))
        out = c.spec.gen_dir / "Facts.lean"
        out.write_text(render_facts(act, extract_refs(act), c.spec.raw, c.spec), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}")
    corpus = corpus_acts()
    if corpus:
        out = ROOT / "SlLaw" / "Gen" / "Corpus.lean"
        out.write_text(render_corpus(corpus), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({len(corpus)} acts)")


if __name__ == "__main__":
    main()
