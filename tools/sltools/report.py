"""Build the ZDR-1 findings report (results/findings.md and results/findings.csv).

CLI: uv run python -m sltools.report

Output is deterministic (no timestamps) so tests can compare it with the committed files.
"""
import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from sltools.history import art9_par3, article_status_history, label_of, pinned_paths, pzf_note_222, render_table
from sltools.normalize import normalize
from sltools.parse import Article, load_elements, parse_act
from sltools.readings import agreed, load_readings
from sltools.refs import count_relative, extract_external, extract_refs

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
RAW = RAW_DIR / "zdr1_npb14.json"
READINGS = ROOT / "data" / "reading"
RESULTS = ROOT / "results"
MD_OUT = RESULTS / "findings.md"
CSV_OUT = RESULTS / "findings.csv"

NPB14_ID = "347057165"  # PIS id of the ZDR-1 NPB 14 text
SOURCE = (
    f"PIS NPB 14 ({NPB14_ID}) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; "
    "ZDR-1, Uradni list RS, št. 21/13 with amendments"
)
DISCLAIMER = ("Informational check, not legal advice. "
              "NPB is unofficial; only Uradni list RS is authoritative.")

# Finding id -> id of its records in data/reading/. Status is "agreed" only if agreed() holds there.
READING_IDS = {
    "refs-resolve": "refs-resolve",
    "art9-ref-222": "art9-ref-222",
    "napaka-operative-text": "napaka-operative-text",
    "pis-npb-222-lag": "pis-npb-222-lag",
    "art94-curve": "art94-encoding-v2",
    "counts": "counts",
}


@dataclass
class Finding:
    id: str
    title: str
    basis: Literal["proved", "mechanical", "reading"]
    site: str
    quote: str
    source: str
    status: Literal["candidate", "agreed"]
    basis_note: str = ""
    body: str = ""


def _by_id(act: list[Article], art_id: str) -> Article:
    return next(a for a in act if a.id == art_id)


def _cite(art_id: str, par: int | None) -> str:
    return art_id if par is None else f"{art_id}({par})"


def _reading_summary(readings: dict[str, list[dict]], rid: str) -> str:
    recs = readings.get(rid, [])
    if not recs:
        return f"Readings on record (`data/reading/`, id `{rid}`): none."
    parts = []
    for r in recs:
        verdict = r.get("verdict")
        parts.append(f"{r.get('reader')} ({verdict})" if verdict in ("agree", "disagree") else str(r.get("reader")))
    return f"Readings on record (`data/reading/`, id `{rid}`): {', '.join(parts)}."


def _history_source(paths: list[Path]) -> str:
    ids = []
    for p in paths:
        tid = NPB14_ID if p.name == "zdr1_npb14.json" else p.stem.rsplit("_", 1)[1]
        ids.append(f"{label_of(p)} ({tid})")
    return ("PIS ZDR-1 consolidated texts " + ", ".join(ids)
            + "; files in data/raw/npb/ and data/raw/zdr1_npb14.json, sha256 in data/raw/SHA256SUMS")


def build_findings(elements: list[dict], readings: dict[str, list[dict]],
                   history_paths: list[Path] | None = None) -> list[Finding]:
    """``history_paths``: the pinned consolidated texts, Osnovni first and NPB 14 last
    (default: ``pinned_paths(data/raw)``)."""
    paths = pinned_paths(RAW_DIR) if history_paths is None else history_paths
    history = article_status_history(paths)
    act = parse_act(elements)
    refs = extract_refs(act)
    external = extract_external(act)
    relative = count_relative(act)

    def status(fid: str) -> Literal["candidate", "agreed"]:
        return "agreed" if agreed(readings, READING_IDS[fid]) else "candidate"

    def footer(fid: str) -> str:
        return "\n\n" + _reading_summary(readings, READING_IDS[fid])

    n_explicit = sum(r.kind == "explicit" for r in refs)
    n_paren = sum(r.kind == "parenthetical" for r in refs)
    repealed = [a.id for a in act if a.status == "repealed"]
    struck = [a.id for a in act if a.status == "struck"]
    lettered = [a.id for a in act if "." in a.id]
    not_in_force = set(repealed) | set(struck)
    to_not_in_force = [r for r in refs if r.cited in not_in_force]
    cites_struck = [r for r in refs if r.cited in struck]
    assert len(to_not_in_force) == 1, (
        f"expected exactly one extracted reference to an article not in force, got {len(to_not_in_force)}; "
        "update the refs-resolve and art9-ref-222 text")
    first = refs[0]

    # --- refs-resolve
    refs_resolve = Finding(
        id="refs-resolve",
        title="Every extracted internal reference cites an existing article",
        basis="proved",
        basis_note="proved in Lean over the extracted reference list; the extraction itself is mechanical",
        site=f"ZDR-1, all articles ({len(refs)} extracted references)",
        quote=first.quote,
        source=SOURCE,
        status=status("refs-resolve"),
        body=(
            f"The Python extractor (`tools/sltools/refs.py`) finds {len(refs)} internal references: "
            f"{n_explicit} explicit (`… člena tega zakona`) and {n_paren} parenthetical (`(… člen)`). "
            "The Lean kernel proves that every one of them cites an article id that exists in the act "
            "(`zdr1_refs_resolve` in `SlLaw/Audit/ZDR1.lean`), and proves both counts "
            "(`zdr1_explicit_count`, `zdr1_parenthetical_count`).\n\n"
            "What is proved is a property of the extracted list. Whether the extractor found every "
            "reference and read each one correctly is mechanical (regular expressions, spot-checked "
            "as described in `data/README.md`), not proved.\n\n"
            f"Among extracted references, exactly one cites an article that is not in force: "
            f"Art. {to_not_in_force[0].citing} → Art. {to_not_in_force[0].cited} "
            "(`zdr1_refs_to_not_in_force`); see `art9-ref-222`.\n\n"
            f"Quoted below: the first extracted reference, from Art. {_cite(first.citing, first.citing_par)}."
        ) + footer("refs-resolve"),
    )

    # --- art9-ref-222
    r9 = to_not_in_force[0]
    a9 = _by_id(act, r9.citing)
    p9 = next(p for p in a9.paragraphs if p.num == r9.citing_par)
    # the history text below says Art. 9(3) is unchanged and still lists 222 in every pinned text
    if (len({art9_par3(load_elements(p)) for p in paths}) != 1
            or not all(h["art9_lists_222"] for h in history)):
        raise ValueError("Art. 9(3) differs across the pinned texts; update the art9-ref-222 body")
    art9 = Finding(
        id="art9-ref-222",
        title=f"Art. {_cite(r9.citing, r9.citing_par)} still lists Art. {r9.cited}, which is marked repealed",
        basis="reading",
        basis_note="existence of the reference among extracted references proved in Lean; its meaning is a reading",
        site=f"ZDR-1 Art. {_cite(r9.citing, r9.citing_par)}",
        quote=p9.text,
        source=SOURCE,
        status=status("art9-ref-222"),
        body=(
            f"Among extracted references, the only one that cites an article not in force (repealed or "
            f"struck) is Art. {r9.citing} → Art. {r9.cited}. This is proved in Lean over the extracted data "
            "(`zdr1_refs_to_not_in_force`, `zdr1_refs_to_repealed`), as is the fact that "
            f"Art. {r9.cited} is marked \"(prenehal veljati)\" in NPB 14 (`zdr1_repealed_ids`). "
            f"The paragraph number ({r9.citing_par}) comes from the Python extraction, not from Lean.\n\n"
            f"Art. {_cite(r9.citing, r9.citing_par)} names the articles in whose cases a collective "
            f"agreement may also provide otherwise; the list still includes Art. {r9.cited}.\n\n"
            f"History, from the {len(history)} pinned PIS consolidated texts ({history[0]['label']} to "
            f"{history[-1]['label']}; `tools/sltools/history.py`, table under `pis-npb-222-lag`):\n\n"
            "- In the original text, Art. 222 (dodatek za delovno dobo) let workers who had the allowance "
            "when ZDR-1 took effect (\"ob uveljavitvi tega zakona\") keep a seniority allowance of at least 0.5 per cent of base pay per completed year of service, \"razen če je s "
            "kolektivno pogodbo na ravni dejavnosti določeno drugače\"; which would explain its place in the "
            f"Art. {_cite(r9.citing, r9.citing_par)} list.\n"
            "- PZ-F (Uradni list RS, št. 33/16) changed Art. 222 to \"(prenehal veljati)\".\n"
            "- ZDR-1A (Uradni list RS, št. 52/16) Art. 2 restates a seniority-allowance rule for workers "
            "who kept the allowance up to PZ-F, with the same collective-agreement exception wording "
            "(\"razen če je s kolektivno pogodbo na ravni dejavnosti določeno drugače\"), outside the "
            "text of ZDR-1.\n"
            f"- The text of Art. {_cite(r9.citing, r9.citing_par)} is identical in all {len(history)} "
            f"pinned texts, so it still lists Art. {r9.cited} through {history[-1]['label']}.\n\n"
            f"Whether this is a reference left in place when Art. {r9.cited} stopped being in force, and "
            "whether it keeps any effect (for example read together with ZDR-1A Art. 2), is a reading for "
            "a lawyer to confirm. The basis is `reading` because what the reference means is an "
            "interpretation; only its presence in the extracted data is proved.\n\n"
            "For a lawyer to confirm:\n\n"
            "- PZ-F and ZDR-1A wording against the Uradni list RS (the ZDR-1A text here comes only from "
            "the PIS NPB 12 notes).\n"
            "- Whether any Constitutional Court decision or official consolidated text treats the "
            "reference.\n"
            "- Whether the reference could be read as allowing a wider collective-agreement "
            "exception than ZDR-1A Art. 2.\n\n"
            f"Extracted reference: `{r9.quote}`."
        ) + footer("art9-ref-222"),
    )

    # --- napaka-operative-text
    napaka = [normalize(e["vsebina"]) for e in elements if e["struktura"] == "napaka"]
    trailing = [(a.id, p.num, t) for a in act for p in a.paragraphs for t in p.trailing]
    sites = list(dict.fromkeys(_cite(aid, num) for aid, num, _ in trailing))
    n_empty = sum(1 for t in napaka if not t.strip())
    assert n_empty == len(napaka) - len(trailing), (
        f"{n_empty} empty napaka elements, but {len(napaka)} napaka and {len(trailing)} trailing texts")
    cap = next(t for aid, num, t in trailing if (aid, num) == ("94", 2))
    rows = "\n".join(f"| Art. {_cite(aid, num)} | {t} |" for aid, num, t in trailing)
    mid = [aid for aid, _, t in trailing if t[:1].islower()]
    napaka_f = Finding(
        id="napaka-operative-text",
        title="Operative text of the act is carried in PIS elements typed `napaka`",
        basis="mechanical",
        basis_note="counted by the Python parser from the PIS JSON",
        site="ZDR-1 Arts. " + ", ".join(sites),
        quote=cap,
        source=SOURCE,
        status=status("napaka-operative-text"),
        body=(
            f"In the PIS JSON of NPB 14, {len(napaka)} elements have the type `napaka` (literally "
            f"\"error\"). {n_empty} are empty; the other {len(trailing)} carry "
            "operative text of the act. A consumer of the JSON that drops `napaka` elements loses these "
            "sentences, for example the 60-day cap on a longer agreed notice period in Art. 94(2) "
            "(quoted below). "
            f"{len(mid)} of them (Arts. {', '.join(mid)}) begin in lower case and appear to continue a sentence "
            "started before a list of indents.\n\n"
            "This is a finding about the PIS data format, not about the law. The parser keeps all of "
            "them as trailing text of the current paragraph.\n\n"
            "| Site | Text of the `napaka` element |\n|---|---|\n" + rows
        ) + footer("napaka-operative-text"),
    )

    # --- pis-npb-222-lag
    lag = [h["label"] for h in history if h["art222_in_body"] and h["pzf_note_on_222"]]
    fixed = next(h["label"] for h in history if not h["art222_in_body"])
    lag_paths = [p for p, h in zip(paths, history) if h["label"] in lag]
    and_text = " and text" if all(h["art222_text_original"] for h in history if h["label"] in lag) else ""
    lag223 = [h["label"] for h in history if h["art223_in_body"] and h["pzf_note_on_223"]]
    fixed223 = next(h["label"] for h in history if not h["art223_in_body"])
    pis_lag = Finding(
        id="pis-npb-222-lag",
        title=f"PIS consolidated texts {lag[0]}–{lag[-1].split()[1]} keep the original Art. 222 in the body "
              "after noting its repeal",
        basis="mechanical",
        basis_note=f"computed by `tools/sltools/history.py` from the {len(history)} pinned PIS texts",
        site=f"PIS ZDR-1 {lag[0]}–{lag[-1].split()[1]}, Art. 222",
        quote=pzf_note_222(load_elements(lag_paths[-1])),
        source=_history_source(paths),
        status=status("pis-npb-222-lag"),
        body=(
            f"In PIS consolidated texts {lag[0]} to {lag[-1]}, the body of the act still shows Art. 222 "
            f"with its original title \"(dodatek za delovno dobo)\"{and_text}, while the notes at the end of "
            "the same text record that PZ-F (Uradni list RS, št. 33/16) changed it to \"(prenehal "
            f"veljati)\" (quoted below, from {lag[-1]}). {fixed} is the first text whose body shows "
            "Art. 222 as \"(prenehal veljati)\". Art. 223, also repealed by PZ-F, shows the same pattern: "
            f"in {lag223[0]}–{lag223[-1].split()[1]} its body still shows \"(ekonomsko odvisne osebe)\" while "
            f"the notes record \"(prenehal veljati)\", and {fixed223} is the first text whose body shows it as "
            "\"(prenehal veljati)\".\n\n"
            "This is a finding about the PIS consolidated texts, not about the law. Only the Uradni list "
            "RS is authoritative.\n\n"
            "Columns: `art222_in_body`, Art. 222 header is followed by \"(dodatek za delovno dobo)\" and "
            "does not say \"prenehal veljati\"; `art222_text_original`, the Art. 222 body after its title "
            "equals the Osnovni text; `pzf_note_on_222`, some element contains \"PZ-F\" and "
            "\"spreminja 222\"; `art223_in_body`, Art. 223 header is followed by \"(ekonomsko odvisne "
            "osebe)\" and does not say \"prenehal veljati\"; `pzf_note_on_223`, that PZ-F note continues "
            "with \"spreminja 223\"; `art9_lists_222`, Art. 9(3) cites \"222. člena tega zakona\"; "
            "`art181_struck`, Art. 181 header is followed by \"(črtan)\".\n\n"
            + render_table(history)
        ) + footer("pis-npb-222-lag"),
    )

    # --- art94-curve
    a94 = _by_id(act, "94")
    p943 = next(p for p in a94.paragraphs if p.num == 3)
    curve = Finding(
        id="art94-curve",
        title="Art. 94(3) minimum notice curve, as encoded",
        basis="reading",
        basis_note="the shape of `minNotice` as encoded is proved in Lean; that the encoding matches the law is a reading",
        site="ZDR-1 Art. 94(3)",
        quote=" ".join([p943.text, *p943.items, *p943.trailing]),
        source=SOURCE,
        status=status("art94-curve"),
        body=(
            "Described from the definition of `minNotice` (`SlLaw/Rules/ZDR1/Art94.lean`) for regular "
            "termination by the employer for a business reason or incapacity. Length of service with the "
            "employer (including legal predecessors, Art. 94(5)) is given in completed years, with a flag "
            "`over` that is true when service exceeds those completed years by any amount, even a day:\n\n"
            "- under one year: 15 days;\n"
            "- from one to two years (up to and including exactly two years): 30 days;\n"
            "- over two years: 30 days plus 2 days per completed year beyond the second, capped at "
            "60 days; the cap is reached from 17 completed years;\n"
            "- over 25 years (25 years and any day more): 80 days, or the period set by a collective "
            "agreement at the level of the sector, but not less than 60 days.\n\n"
            "Proved: the Lean kernel checks the values of `minNotice` at 0, 1, 2, 3, 16, 17, 24, 25 and "
            "26 completed years, on both sides of the two-year boundary and of the 25-year boundary (with "
            "and without a sectoral period), and that without a sectoral period the result never exceeds 80 days for "
            "any number of completed years below 50, with either value of `over` (`employer_le_80`). "
            "This shows only that the encoding has this shape. That the encoding matches the law is a "
            "reading.\n\n"
            "Caveats:\n\n"
            "- An earlier encoding counted completed months and gave 60 days for 25 years and some days "
            "(300 completed months). An independent second reading disagreed, reading \"Nad 25 let\" as "
            "strictly more than 25 years, and the encoding was changed to completed years with `over` "
            "(earlier readings: id `art94-encoding-v1`).\n"
            "- The \"+2 days per completed year beyond the second\" reading should be confirmed by a "
            "lawyer. A literal alternative reading counts every completed year of service.\n"
            "- Exactly one year of service gives 30 days ('od enega leta' read as inclusive, 'do enega leta' "
            "as exclusive); to be confirmed by a lawyer.\n"
            "- A sectoral period (kolektivna pogodba na ravni dejavnosti) applies only over 25 years, with a "
            "floor of 60 days and no ceiling, as read."
        ) + footer("art94-curve"),
    )

    # --- counts
    a181 = _by_id(act, struck[0])
    counts = Finding(
        id="counts",
        title="Size and reference counts of ZDR-1 (NPB 14)",
        basis="mechanical",
        basis_note="counted by the Python tooling; article, repealed and struck counts also proved in Lean over the generated data",
        site="ZDR-1, whole act",
        quote=f"{a181.id}. člen {a181.title}",
        source=SOURCE,
        status=status("counts"),
        body=(
            f"- Articles: {len(act)} article headers (`zdr1_article_count`), "
            f"of which {len(lettered)} lettered ({', '.join(lettered)}).\n"
            f"- Repealed \"(prenehal veljati)\": {len(repealed)} (Arts. {', '.join(repealed)}; "
            "`zdr1_repealed_ids`).\n"
            f"- Struck \"(črtan)\": {len(struck)} (Art. {', '.join(struck)}; `zdr1_struck_ids`). "
            + ("No extracted reference cites it.\n" if not cites_struck
               else f"{len(cites_struck)} extracted references cite it.\n")
            + f"- Explicit internal references (`… člena tega zakona`): {n_explicit}.\n"
            f"- Parenthetical internal references (`(… člen)`): {n_paren}.\n"
            f"- References to other acts: {len(external)} "
            f"(Arts. {', '.join(c for c, _ in external)}).\n"
            f"- Relative references (`prejšnji odstavek`, `prejšnjega člena`, …): {relative}.\n\n"
            "Counting rules are in `data/README.md`. Explicit and parenthetical counts are one per cited "
            "article per occurrence, with lists and ranges expanded."
        ) + footer("counts"),
    )

    return [refs_resolve, art9, napaka_f, pis_lag, curve, counts]


def render_md(findings: list[Finding]) -> str:
    out = [
        "# ZDR-1 audit: findings (NPB 14)",
        "",
        DISCLAIMER,
        "",
        "An automated check of the unofficial consolidated text of the Employment Relationships Act "
        "(Zakon o delovnih razmerjih, ZDR-1). The text was parsed from the PIS JSON, internal references "
        "were extracted with Python, and facts about the extracted data were checked in Lean 4.",
        "",
        f"Source: {SOURCE}.",
        "",
        "Basis of each finding:",
        "",
        "- `proved`: checked by the Lean kernel (`decide`) over data generated from the source; "
        "no `sorry`, no `native_decide`, no custom axioms (some theorems use Lean core's standard "
        "axioms `propext`, `Classical.choice`, `Quot.sound`). A proof is about the extracted data or "
        "the encoding, not about the law itself.",
        "- `mechanical`: computed by the Python tooling (parser, regular expressions); tested and "
        "spot-checked, not proved.",
        "- `reading`: an interpretation of the text. A finding that combines a proved fact with a "
        "reading is labelled `reading`.",
        "",
        "Every finding, including `agreed` ones, is pending owner sign-off and a check against the "
        "Uradni list RS before publication. Status `agreed` means two independent automated readings "
        "of the text, recorded in `data/reading/`, reached the same result; `candidate` means no such "
        "agreement is recorded. Neither reading is a legal review, and no finding has been reviewed by "
        "a lawyer.",
        "",
        "| Finding | Basis | Citation | Status |",
        "|---|---|---|---|",
    ]
    for f in findings:
        out.append(f"| `{f.id}`: {f.title} | {f.basis} | {f.site} | {f.status} |")
    for f in findings:
        out += [
            "",
            f"## `{f.id}`: {f.title}",
            "",
            f"- Basis: {f.basis} ({f.basis_note})",
            f"- Citation: {f.site}",
            f"- Status: {f.status}",
            "",
            f.body,
            "",
            "Quote:",
            "",
            f"> {f.quote}",
            "",
            f"Source: {f.source}.",
        ]
    out += [
        "",
        "## Before publishing",
        "",
        "- [ ] Owner sign-off on each finding.",
        "- [ ] Check every quote and citation against the Uradni list RS: ZDR-1 (Uradni list RS, "
        "št. 21/13 with amendments), PZ-F (Uradni list RS, št. 33/16) and ZDR-1A (Uradni list RS, "
        "št. 52/16).",
        "- [ ] Lawyer review of every finding whose basis is `reading` or that relies on a reading.",
    ]
    return "\n".join(out) + "\n"


def render_csv(findings: list[Finding]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "title", "basis", "basis_note", "citation", "status", "quote", "source"])
    for f in findings:
        w.writerow([f.id, f.title, f.basis, f.basis_note, f.site, f.status, f.quote, f.source])
    return buf.getvalue()


def main() -> None:
    findings = build_findings(load_elements(RAW), load_readings(READINGS))
    RESULTS.mkdir(exist_ok=True)
    MD_OUT.write_text(render_md(findings), encoding="utf-8")
    CSV_OUT.write_text(render_csv(findings), encoding="utf-8")


if __name__ == "__main__":
    main()
