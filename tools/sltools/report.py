"""Build the ZDR-1 findings report (results/findings.md and results/findings.csv).

CLI: uv run python -m sltools.report

Output is deterministic (no timestamps) so tests can compare it with the committed files.
"""
import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from sltools.normalize import normalize
from sltools.parse import Article, load_elements, parse_act
from sltools.readings import agreed, load_readings
from sltools.refs import count_relative, extract_external, extract_refs

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
READINGS = ROOT / "data" / "reading"
RESULTS = ROOT / "results"
MD_OUT = RESULTS / "findings.md"
CSV_OUT = RESULTS / "findings.csv"

SOURCE = (
    "PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; "
    "ZDR-1, Uradni list RS, št. 21/13 with amendments"
)
DISCLAIMER = ("Informational check, not legal advice. "
              "NPB is unofficial; only Uradni list RS is authoritative.")

# Finding id -> id of its records in data/reading/. Status is "agreed" only if agreed() holds there.
READING_IDS = {
    "refs-resolve": "refs-resolve",
    "art9-ref-222": "art9-ref-222",
    "napaka-operative-text": "napaka-operative-text",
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


def build_findings(elements: list[dict], readings: dict[str, list[dict]]) -> list[Finding]:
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
            f"agreement may also provide otherwise; the list still includes Art. {r9.cited}. Why, and "
            f"whether this is a reference left in place when Art. {r9.cited} stopped being in force, "
            "is under review: the amending act has not yet been pinned as a source. The basis is `reading` because what the "
            "reference means is an interpretation; only its presence in the extracted data is proved.\n\n"
            f"Extracted reference: `{r9.quote}`."
        ) + footer("art9-ref-222"),
    )

    # --- napaka-operative-text
    napaka = [normalize(e["vsebina"]) for e in elements if e["struktura"] == "napaka"]
    trailing = [(a.id, p.num, t) for a in act for p in a.paragraphs for t in p.trailing]
    sites = [_cite(aid, num) for aid, num, _ in trailing]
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
            f"\"error\"). {len(napaka) - len(trailing)} are empty; the other {len(trailing)} carry "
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
            "26 completed years, on both sides of the two-year and 25-year boundaries (with and without a "
            "sectoral period), and that without a sectoral period the result never exceeds 80 days for "
            "any number of completed years below 50, with either value of `over` (`employer_le_80`). "
            "This shows only that the encoding has this shape. That the encoding matches the law is a "
            "reading.\n\n"
            "Caveats:\n\n"
            "- An earlier encoding counted completed months and gave 60 days for 25 years and some days "
            "(300 completed months). An independent second reading disagreed, reading \"Nad 25 let\" as "
            "strictly more than 25 years, and the encoding was changed to completed years with `over` "
            "(earlier readings: id `art94-encoding-v1`).\n"
            "- The \"+2 days per completed year beyond the second\" reading should be confirmed by a "
            "lawyer. A literal alternative reading counts every completed year of service."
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

    return [refs_resolve, art9, napaka_f, curve, counts]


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
        "Status `candidate` means the finding is pending owner sign-off. A `proved` or `mechanical` "
        "finding becomes final on owner sign-off; a `reading` finding also needs two independent "
        "readings recorded in `data/reading/` that agree. Status `agreed` means two such readings "
        "agree. No finding has been reviewed by a lawyer.",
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
