"""Build the ZDR-1 findings report (results/findings.md and results/findings.csv).

CLI: uv run python -m sltools.report

Output is deterministic (no timestamps) so tests can compare it with the committed files.
"""
import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from sltools.history import art9_par3, article_status_history, label_of, pinned_paths, pzf_note_222, render_table
from sltools.inventory import load_inventory
from sltools.lean_quotes import read_table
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
WT_READINGS = READINGS / "working-time"
WT_INVENTORY = WT_READINGS / "inventory.jsonl"
WT_LEAN = ROOT / "SlLaw" / "Rules" / "ZDR1" / "WorkingTime.lean"
LEAVE_LEAN = ROOT / "SlLaw" / "Rules" / "ZDR1" / "Leave.lean"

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
                   history_paths: list[Path] | None = None,
                   wt_readings: dict[str, list[dict]] | None = None) -> list[Finding]:
    """``history_paths``: the pinned consolidated texts, Osnovni first and NPB 14 last
    (default: ``pinned_paths(data/raw)``). ``wt_readings``: the working-time reading records
    (default: ``load_readings(data/reading/working-time)``)."""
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

    wt = build_wt_findings(act, load_readings(WT_READINGS) if wt_readings is None else wt_readings)
    return [refs_resolve, art9, napaka_f, pis_lag, curve, counts, *wt]


# --- working-time pilot (ZDR-1 Arts. 142-165) ------------------------------------------------

WT_BASIS_NOTE = "proved over the encoding; the encoding is a reading"
WT_INVENTORY_BASIS_NOTE = "a reading of the text, the reconciled inventory; nothing in it is proved"
WT_FAULT_BASIS_NOTE = ("the figures are encoded and their interaction is shown by a Lean example; "
                       "whether it is a real conflict is a reading")
WEEKLY_REST = "wt.156-1.weeklyRest.atLeast1440.perWeek"

# Leave ids each leave finding rests on (rows of `leaveQuotes`).
_LEAVE_FLOOR_IDS = ["leave.159-2.fourWeeks", "leave.159-2.weeksToDays", "leave.160-4.workingDays",
                    "leave.160-5.dayCounts", "leave.159-3.category", "leave.159-3.plus3",
                    "leave.159-4.perChild", "leave.162-1.longestPart"]
_FAULT3_IDS = ["leave.165.maxPaidAbsence", "leave.165.eachEvent", "leave.165.perEvent", "wt-fault-3"]
_FAULT4_IDS = ["leave.159-2.weeksToDays", "leave.161-1.proRata", "leave.161-3.rounding",
               "leave.162-1.longestPart", "leave.162-3.usedByYearEnd", "wt-fault-4"]


def _wt_ids() -> list[str]:
    return [r[0] for r in read_table(WT_LEAN, "wtQuotes")]


def _leave_ids() -> list[str]:
    return [r[0] for r in read_table(LEAVE_LEAN, "leaveQuotes")]


def wt_rest_on() -> dict[str, list[str]]:
    """Reading-record ids each working-time finding rests on. Status is `agreed` only if `agreed()`
    holds for every one of them. Rule ids are the CURRENT rows of `wtQuotes` / `leaveQuotes`, read
    from the Lean source, so records of retired ids still in rules.jsonl never count."""
    wt, leave = _wt_ids(), set(_leave_ids())
    for i in _LEAVE_FLOOR_IDS + _FAULT3_IDS + _FAULT4_IDS:
        if not (i in leave or i.startswith("wt-fault-")):
            raise ValueError(f"{i} is not a row of leaveQuotes; update the rest-on lists")
    return {
        "wt-consistent": wt,
        "wt-coherent": wt,
        "wt-out-of-model": ["wt-inventory"],
        "wt-unlimited": wt + ["wt-fault-1", "wt-fault-2"],
        "wt-leave-floor": list(_LEAVE_FLOOR_IDS),
        "wt-fault-3": list(_FAULT3_IDS),
        "wt-fault-4": list(_FAULT4_IDS),
    }


def _para_text(act: list[Article], art_id: str, num: int | None) -> str:
    p = next(p for p in _by_id(act, art_id).paragraphs if p.num == num)
    return " ".join([p.text, *p.items, *p.trailing])


def _r2(recs: list[dict]) -> list[dict]:
    return [r for r in recs if r.get("reader") == "reading-2" and "verdict" in r]


def _wt_reading_summary(wt_readings: dict[str, list[dict]], ids: list[str], what: str) -> str:
    """Footer: which records the finding rests on, which are not agreed, and which ids have a later
    reading-2 record from the delta re-read."""
    ok = [i for i in ids if agreed(wt_readings, i)]
    bad = [i for i in ids if i not in ok]
    n = len(ids)
    out = [f"Readings on record (`data/reading/working-time/`): this finding rests on {what} "
           f"({n} {'id' if n == 1 else 'ids'}); {len(ok)} of them {'has' if len(ok) == 1 else 'have'} a "
           "reading-1 and only agreeing reading-2 verdicts."]
    if bad:
        parts = []
        for i in bad:
            v = [r["verdict"] for r in _r2(wt_readings.get(i, []))]
            parts.append(f"`{i}` (reading-2: {', '.join(v) if v else 'none'})")
        out.append("Not agreed: " + "; ".join(parts) + ".")
    later = [i for i in ids if len(_r2(wt_readings.get(i, []))) > 1]
    if later:
        verdicts = ", ".join(f"`{i}` {_r2(wt_readings[i])[-1]['verdict']}" for i in later)
        out.append("For " + ", ".join(f"`{i}`" for i in later) + " the encoding changed after the first "
                   "reading-2 (the rest deviation was split into a daily and a weekly flag); the later "
                   "reading-2 record, from the re-read of the changed rows "
                   "(`data/reading/questions/wt-rules-delta.md`), is the one that judged the current "
                   f"encoding: {verdicts}.")
    return "\n\n" + " ".join(out)


_PROV = re.compile(r"provenance: reading-1 (\S+) / reading-2 (\S+)")


def _figures(notes: str) -> str:
    segs = []
    for seg in (x.strip() for x in notes.split(";")):
        if not seg or seg.startswith("provenance"):
            continue
        low = seg.lower()
        if low.startswith(("figure:", "figures:")):
            seg = seg.split(":", 1)[1].strip()
        elif "<=" not in seg and ">=" not in seg:
            continue
        seg = re.sub(r"\s*\(reading-2 [^)]*\)", "", seg).replace("<=", "≤").replace(">=", "≥")
        if seg not in segs:
            segs.append(seg)
    return "; ".join(segs)


def _reason(r: str) -> str:
    return f"other ({r[6:]})" if r.startswith("other:") else r


def _cell(t: str) -> str:
    return t.replace("|", "\\|")


WEEKLY_REST_SPLIT = (
    f"One rule this finding rests on, `{WEEKLY_REST}` (156(1), 24 hours of weekly rest), has two "
    "reading-2 records that disagree. Art. 156(3) says the minimum length of the weekly rest \"se "
    "upošteva kot povprečje v obdobju 14 zaporednih dni\" (is taken as an average over 14 consecutive "
    "days), so a single 7-day period may have less than 24 hours if the 14-day average reaches it. The "
    "encoding keeps a floor of 24 hours in every 7-day period, a stricter reading kept for this pilot "
    "by an owner ruling; it is open for the owner to revisit after the two disagreeing second readings "
    "(see Before publishing). Until then the two readings stand as an interpretive split, so this "
    "finding is `candidate`.")

WT_DOMAIN = (
    "The domain of the working-time theorems is \"well-formed and no deviation flag set\" (`dom`). "
    "Well-formed excludes only a worker under the sixth case of 146(2) (shorter working time under "
    "pension, disability, health insurance or other regulations) who works full time. A deviation flag "
    "marks a case where a law, collective agreement or contract uses a deviation the text allows "
    "(143(2)–(3) full time; 144(3) averaging; 158(2)–(3) averaging of daily or weekly rest; 157 "
    "contract). The rule it displaces is then out of force and what replaces it is out of model, so "
    "nothing is claimed for those situations.")


def _wt_caveats() -> str:
    return (
        "Caveats (from the second readings; not in the encoding):\n\n"
        "- Art. 145: work in natural or other disasters \"lahko traja, dokler je nujno\" and, as read, is "
        "not bound by the 144(3) limits. The model has no disaster situation; every result assumes there is none.\n"
        "- 147(1): complementary work for another employer is allowed only \"izjemoma\", with the prior "
        "consent of the employers and for the listed occupations. As read, when those conditions are not met "
        "it is not allowed at all; the encoding only caps it at 8 hours a week for a full-time worker.\n"
        "- 146(2): `overtimeBan` is a fact of the case: the worker is in one of the first five cases and "
        "the conditions under which the cited article (for example 185 or 199) bars overtime are met. "
        "Those conditions are not modelled.\n"
        "- 158(1) may allow the 8-hour daily limit of 152(2) for a night worker on a post with higher "
        "risks to be taken as an average over a longer period. There is no deviation flag for it, so "
        "152(2) is encoded as a limit on every day.\n"
        "- 154(2): the proportional break of a part-time worker is out of model (the text gives no base "
        "for the proportion; the first reading took the 30 minutes of 154(1), the second found no formula).\n"
        "- The weekly couplings count six daily rests beside the weekly rest. The second reading agreed "
        "that this is a valid lower bound on the rest a 7-day period must hold. Because it is a lower "
        "bound, a coupling can be met where the full rest pattern of a real week would not fit.\n"
        f"- {WT_DOMAIN}")


def build_wt_findings(act: list[Article], wt_readings: dict[str, list[dict]]) -> list[Finding]:
    rest = wt_rest_on()
    wt_rows = {r[0]: r for r in read_table(WT_LEAN, "wtQuotes")}
    leave_rows = {r[0]: r for r in read_table(LEAVE_LEAN, "leaveQuotes")}
    src = WT_LEAN.read_text(encoding="utf-8")
    cites = re.findall(r'cite := "([^"]+)"', src)
    rule_ids = [c for c in cites if not c.startswith("wt.c.")]
    n_coup = len(cites) - len(rule_ids)
    n_wt = len(wt_rows)

    def status(fid: str, extra_ok: bool = True) -> Literal["candidate", "agreed"]:
        return "agreed" if extra_ok and all(agreed(wt_readings, i) for i in rest[fid]) else "candidate"

    wt_what = f"the {n_wt} rows of `wtQuotes` (every rule, guard, situation measure, deviation flag, definition and coupling of the encoding)"

    def footer(fid: str, what: str) -> str:
        return _wt_reading_summary(wt_readings, rest[fid], what)

    model = (
        f"The pilot encodes ZDR-1 Arts. 143–156 as {len(rule_ids)} rules (`wtRules` in "
        "`SlLaw/Rules/ZDR1/WorkingTime.lean`). Each rule sets a floor or a ceiling on one quantity the "
        "employer chooses (full time, overtime per week, month and year, the working day, the break, "
        "daily and weekly rest, complementary work, working days a week, working time in a week) when "
        "its condition on the facts of the case holds. An exception that changes a figure is encoded as "
        "a guard: 144(3) 170 hours of overtime a year only without consent, 144(4) 230 hours with it; "
        "155(1) 12 hours of daily rest only under even distribution, 155(2) 11 hours under uneven "
        "distribution or temporary redistribution. Every rule, guard and measure quotes its words "
        "(`wtQuotes`), checked against NPB 14 by `tests/test_lean_quotes.py`. The theorems are in "
        "`SlLaw/Audit/ZDR1WorkingTime.lean`. The rule conditions read the facts of the case only "
        "through 0/1 thresholds, so `decide` checks finite grids of 0/1 points and a lemma carries "
        "the result to every well-formed, deviation-free situation. For `wt_consistent` the grid is "
        "built per quantity from the thresholds of the rules on that quantity; the other theorems use "
        "the 96 well-formed, deviation-free points of one grid over all the facts of the case.")

    # --- wt-consistent
    consistent = Finding(
        id="wt-consistent",
        title="Working-time rules as encoded: no floor above a ceiling (Arts. 143–156)",
        basis="reading",
        basis_note=WT_BASIS_NOTE,
        site=f"ZDR-1 Arts. 143–156 ({len(rule_ids)} encoded rules)",
        quote=wt_rows["wt.144-4.otYear.atMost230"][2],
        source=SOURCE,
        status=status("wt-consistent"),
        body=(
            model + "\n\n"
            "Proved over the encoding, in every well-formed situation with no deviation flag set:\n\n"
            "- `wt_consistent`: no two encoded rules set a floor and a ceiling on the same quantity with "
            "the floor above the ceiling. In the encoding only full time carries both a floor (143(4)) "
            "and a ceiling (143(1)), as `wt_two_sided` shows, so this check bears on that quantity "
            "only; the other results are `wt_coherent` and `wt_complete`.\n"
            "- `wt_no_dead_rules`: every encoded rule applies in at least one such situation, so the "
            "result does not come from rules that never apply.\n"
            "- `wt_complete`: the encoded rules always put in force a ceiling on yearly overtime (170 "
            "hours, 230 with consent, or 0 under 146(2)), a ceiling on the working day (10 hours), a floor "
            "on daily rest (12 hours, or 11 under uneven distribution or temporary redistribution) and "
            "a floor on weekly rest (24 hours). The weekly-rest conjunct is about the stricter per-week reading of 156(1) kept in "
            "the encoding, not about the 14-day average of 156(3).\n\n"
            "What this shows: the encoding, as read, has no floor-above-ceiling clash on the stated "
            "domain, and since full time is the only quantity with both a floor and a ceiling, that "
            "is a check on full time alone. It does not show that the articles are free of conflict: the encoding is a reading, "
            "it leaves out every out-of-model site (`wt-out-of-model`), and nothing is claimed for "
            "situations with a deviation. Quoted below: 144(4), where the guard on consent keeps the "
            "170-hour and 230-hour yearly ceilings apart.\n\n"
            + WEEKLY_REST_SPLIT + "\n\n" + _wt_caveats()
        ) + footer("wt-consistent", wt_what),
    )

    # --- wt-coherent
    coherent = Finding(
        id="wt-coherent",
        title="Working-time rules as encoded: the rest floors fit into 24 hours and 7 days",
        basis="reading",
        basis_note=WT_BASIS_NOTE,
        site=f"ZDR-1 Arts. 143–156, couplings from 155(1) and 156(1) ({n_coup} couplings)",
        quote=_para_text(act, "156", 1),
        source=SOURCE,
        status=status("wt-coherent"),
        body=(
            "The encoding adds three couplings, each a bound on a sum of quantities in minutes, from the "
            "quoted words and the facts that a day has 1440 minutes and seven days 10080:\n\n"
            "- 155(1) \"v obdobju 24 ur\": working day + daily rest ≤ 1440 minutes.\n"
            "- 156(1), even distribution: full time + weekly overtime + complementary work (hours × 60) "
            "+ weekly rest + six daily rests ≤ 10080 minutes.\n"
            "- 156(1), uneven distribution: working time in the week + complementary work (hours × 60) "
            "+ weekly rest + six daily rests ≤ 10080 minutes.\n\n"
            "Proved over the encoding, in every well-formed situation with no deviation flag set:\n\n"
            "- `wt_coherent`: whatever the employer picks within the encoded ceilings, the encoded "
            "floors on daily and weekly rest can still be given so that all three couplings hold. For "
            "example, a 10-hour day and 12 hours of daily rest give 600 + 720 = 1320 ≤ 1440; 40 hours of "
            "full time, 8 of overtime and 8 of complementary work with 24 hours of weekly rest and six "
            "12-hour daily rests give 3360 + 1440 + 4320 = 9120 ≤ 10080.\n"
            "- `wt_compliable` (a weaker sanity check): some choice of all quantities meets every "
            "encoded limit and every coupling.\n\n"
            "What this shows: the encoded figures, as read, do not squeeze the encoded rest floors out "
            "of a day or a week. It is not a statement that the articles are coherent. The break floor "
            "(154(1)) and the minimum of four working days (148(5)) are not in any coupling, so the "
            "theorem says nothing about them fitting. A quantity with no limit in a situation is set to "
            "0 in the check (`wt-unlimited`). The even-week coupling uses the full time in force (up to "
            "40 hours) also for a part-time worker, which can only make it harder to meet.\n\n"
            + WEEKLY_REST_SPLIT + " Coherence holds a fortiori for the averaged rule of 156(3), as a "
            "reading: a 14-day average of 24 hours asks no more of a given week than a 24-hour floor in "
            "every week, and a stricter floor only makes coherence harder. The averaged rule itself is "
            "not encoded.\n\n" + _wt_caveats()
        ) + footer("wt-coherent", wt_what),
    )

    # --- wt-out-of-model
    oom = [e for e in load_inventory(WT_INVENTORY)["reconciled"] if e["kind"] == "out-of-model"]
    split = []
    for e in oom:
        m = _PROV.search(e.get("notes", ""))
        if m and m.group(1) != m.group(2):
            split.append(e["site"])
    by_reason: dict[str, int] = {}
    for e in oom:
        k = e["reason"].split(":")[0]
        by_reason[k] = by_reason.get(k, 0) + 1
    rows = "\n".join(
        f"| {e['site']} | {_cell(_reason(e['reason']))} | {_cell(e['quote'])} | {_cell(_figures(e.get('notes', '')))} |"
        for e in oom)
    q1563 = next(e for e in oom if e["site"] == "156(3)")
    out_of_model = Finding(
        id="wt-out-of-model",
        title="Working-time and leave rules left out of the encoding (Arts. 142–165)",
        basis="reading",
        basis_note=WT_INVENTORY_BASIS_NOTE,
        site=f"ZDR-1 Arts. 142–165 ({len(oom)} out-of-model entries)",
        quote=q1563["quote"],
        source=SOURCE,
        status=status("wt-out-of-model", extra_ok=not split),
        body=(
            "The reconciled inventory of Arts. 142–165 (`data/reading/working-time/inventory.jsonl`, "
            f"reader `reconciled`) marks {len(oom)} entries as out of model: rules this pilot does not "
            "encode as a fixed limit on totals in a case (see the Reason column). They are not in the encoding, so no theorem in the "
            "other `wt-*` findings covers them. Reasons: "
            + ", ".join(f"{k} {v}" for k, v in sorted(by_reason.items(), key=lambda kv: (-kv[1], kv[0])))
            + ". `deviation`: a law, collective agreement or contract may provide otherwise; `average`: "
            "stated as an average over a reference period; `schedule`: a time window or order; "
            "`open-standard`: an open-textured standard; `procedural`: a duty of procedure or form; "
            "`other`: as stated.\n\n"
            "The inventory was read twice, independently. For "
            f"{len(split)} of these entries the two readings classified the site differently (sites "
            f"{', '.join(dict.fromkeys(split))}); the project owner reconciled them by recorded rulings. "
            "The `agree` record on `wt-inventory` accepts the reconciled list; it is not a further "
            "independent reading. So this finding stays `candidate` while the two readings differ on any "
            "listed entry, although that record is agreed.\n\n"
            "Figures in the last column are the ones the reconciled entry's notes state; where the column "
            "is empty, any figure is in the quote.\n\n"
            "| Site | Reason | Quote | Figure stated in the reading's notes |\n|---|---|---|---|\n" + rows
        ) + _wt_reading_summary(wt_readings, rest["wt-out-of-model"],
                                "the inventory record `wt-inventory`"),
    )

    # --- wt-unlimited
    unlimited = Finding(
        id="wt-unlimited",
        title="Two quantities in the weekly couplings have no encoded limit in some situations",
        basis="reading",
        basis_note=WT_BASIS_NOTE,
        site="ZDR-1 Arts. 147(1), 148(6), 156(1)",
        quote=wt_rows["wt.147-1.complementary.atMost8"][2],
        source=SOURCE,
        status=status("wt-unlimited"),
        body=(
            "Proved over the encoding (`wt_uncapped`, and `wt_uncapped_iff` for every situation): of the "
            "seven quantities that enter a coupling, exactly two have, in some well-formed, "
            "deviation-free situation, neither a ceiling nor a floor in force:\n\n"
            "- `complementary` (147(1), work for another employer): capped at 8 hours a week only for a "
            "worker who works full time; nothing in the encoding limits it for a part-time worker.\n"
            "- `weekWork` (148(6), working time in a week): capped at 56 hours only under uneven "
            "distribution or temporary redistribution; nothing in the encoding limits it under even "
            "distribution.\n\n"
            "In those situations `wt_coherent` sets the quantity to 0, so the weekly couplings are checked "
            "without it (see `wt-coherent`).\n\n"
            "Both were put to a second reading (records `wt-fault-1` and `wt-fault-2` in "
            "`data/reading/working-time/faults.jsonl`, questions in `data/reading/questions/`). Both were "
            "read as encoding gaps:\n\n"
            "- `complementary`: a part-time worker's work for several employers falls under Art. 66, "
            "outside Arts. 142–165, not under 147(1). The second reading takes 66(1), \"Delavec lahko "
            "sklene pogodbo o zaposlitvi za krajši delovni čas z več delodajalci in tako doseže polni "
            "delovni čas, določen z zakonom.\", as the likely bound: the contracts together reach the "
            "statutory full time (at most 40 hours, 143(1)). It notes that the words are a permission "
            "(\"lahko … doseže\"), not an express prohibition, and that whether rest is counted across "
            "employers may depend on case law. Art. 66 is outside the pilot and is not encoded.\n"
            "- `weekWork`: under even distribution the week is full time (at most 40 hours, 143(1)) plus "
            "overtime (at most 8 hours a week, 144(3)), both capped, and the coupling "
            "`wt.c.156-1.weekFullTime` already covers that case; `weekWork` is meaningful only under "
            "uneven distribution. The second reading adds that the weekly overtime limit may be averaged "
            "over up to six months (a deviation, out of model) and that Art. 145 work has no numeric "
            "limit.\n\n"
            "No conflict in the law is claimed. Both points are gaps of the encoding, recorded as checks "
            "to review.\n\n" + WEEKLY_REST_SPLIT + "\n\n"
            "Caveats: Art. 145 (disaster work, no numeric limit) and the conditions of 147(1) are outside "
            "the model, as in `wt-coherent`. " + WT_DOMAIN
        ) + footer("wt-unlimited", wt_what + " and the two second readings `wt-fault-1`, `wt-fault-2`, "
                   "whose verdict (`encoding-gap`) is not an agreement"),
    )

    # --- wt-leave-floor
    leave_floor = Finding(
        id="wt-leave-floor",
        title="Annual leave as encoded: at least 20 working days, with room for a two-week part",
        basis="reading",
        basis_note=WT_BASIS_NOTE,
        site="ZDR-1 Arts. 159(2)–(4), 160(4)–(5), 162(1)",
        quote=leave_rows["leave.159-2.fourWeeks"][2],
        source=SOURCE,
        status=status("wt-leave-floor"),
        body=(
            "Leave is encoded as functions in working days (`SlLaw/Rules/ZDR1/Leave.lean`), not as grid "
            "rules. Proved over the encoding, for a worker with a 5-day week:\n\n"
            "- `leave_floor_ge_20`: the encoded minimum annual leave is at least 20 working days (159(2), "
            "four weeks), whatever the 159(3) category and the number of children under 15 (159(4)).\n"
            "- `leave_parts_fit`: the encoded minimum annual leave always has room for one part of at "
            "least two weeks, 10 working days (162(1)).\n\n"
            "Figures as encoded, checked by `decide` examples: four weeks are 20 working days for a "
            "5-day week and 24 for a 6-day week (159(2), 160(4), 160(5)); the 159(3) categories add 3 "
            "days once, even if several apply (as read: the text does not add them up); each child under "
            "15 adds 1 day (159(4)); proportional leave is 1/12 per month of employment, half a day or "
            "more rounded up (161(1), 161(3)), so 6 months of a 20-day leave give 10 days and 3 months "
            "give 5.\n\n"
            "Limits: the two theorems are for a 5-day week (a 6-day week only has examples). Leave has "
            "floors only; 160(1) lets a collective agreement or contract set longer leave. "
            "`leave_parts_fit` is about full-year leave; proportional leave under 161(1) is outside it "
            "(see `wt-fault-4`)."
        ) + footer("wt-leave-floor", "the rows of `leaveQuotes` the two theorems use: "
                   + ", ".join(f"`{i}`" for i in rest["wt-leave-floor"])),
    )

    # --- wt-fault-3
    f3 = Finding(
        id="wt-fault-3",
        title="Art. 165: seven-day yearly total of paid personal absence against at least one day per event",
        basis="reading",
        basis_note=WT_FAULT_BASIS_NOTE,
        site="ZDR-1 Art. 165",
        quote=_para_text(act, "165", None),
        source=SOURCE,
        status=status("wt-fault-3"),
        body=(
            "Art. 165 gives a yearly total, \"" + leave_rows["leave.165.maxPaidAbsence"][2] + "\", and, "
            "\"" + leave_rows["leave.165.eachEvent"][2] + "\" of the listed personal circumstances, a "
            "minimum: \"" + leave_rows["leave.165.perEvent"][2] + "\". Encoded as "
            "`maxPaidAbsenceDays = 7` and `minPaidAbsencePerEvent = 1`. A Lean example in "
            "`SlLaw/Rules/ZDR1/Leave.lean`, proved by `decide`, shows 8 × 1 = 8 > 7: with eight "
            "qualifying events in one calendar year, the per-event minimums add up to more than the "
            "yearly total. The encoding does not say which figure governs.\n\n"
            "Second reading (record `wt-fault-3` in `data/reading/working-time/faults.jsonl`, verdict "
            "`candidate`): the situation is real, though rare, since the listed events can repeat in one "
            "year (for example several deaths in the family, or several children starting the first "
            "grade). The text does not say which figure governs when the per-event minimums add up to "
            "more than seven days. The order of the sentences suggests that the per-event right works "
            "inside the yearly total, but the text does not say so, and no other article of ZDR-1 settles "
            "it. 9(2) lets a contract or collective agreement grant more, but does not settle the "
            "statutory default.\n\n"
            "This is a candidate for legal review, not an established conflict. How it resolves may "
            "depend on collective agreements or case law outside ZDR-1."
        ) + footer("wt-fault-3", "the three 165 rows of `leaveQuotes` and the second reading "
                   "`wt-fault-3`, whose verdict (`candidate`) is not an agreement"),
    )

    # --- wt-fault-4
    f4 = Finding(
        id="wt-fault-4",
        title="Proportional leave under two weeks against \"izrabiti najmanj dva tedna\" (Arts. 161, 162)",
        basis="reading",
        basis_note=WT_FAULT_BASIS_NOTE,
        site="ZDR-1 Arts. 161(1), 161(3), 162(1), 162(3)",
        quote=_para_text(act, "162", 3),
        source=SOURCE,
        status=status("wt-fault-4"),
        body=(
            "Under 161(1), a worker employed for part of a calendar year has a right to \"1/12 letnega "
            "dopusta za vsak mesec zaposlitve\", rounded under 161(3). 162(1) says \""
            + leave_rows["leave.162-1.longestPart"][2] + "\" and 162(3): \"…"
            + leave_rows["leave.162-3.usedByYearEnd"][2] + "\". A Lean example in "
            "`SlLaw/Rules/ZDR1/Leave.lean`, proved by `decide`, shows that three months of a 20-day "
            "leave give 5 days (`proRataDays 20 3 = 5`), fewer than the 10 working days of two weeks for "
            "a 5-day week.\n\n"
            "Second reading (record `wt-fault-4` in `data/reading/working-time/faults.jsonl`, verdict "
            "`candidate`): the situation is real. 162(1) and 162(3) are stated for \"letni dopust\" in "
            "general, and the text does not exclude proportional leave from them; 162(6) and 131(4) deal "
            "with proportional leave without adjusting the two-week figures. For 162(1) the question may "
            "not arise: the two-week part applies when leave is used \"v več delih\", so a 5-day "
            "entitlement used at once may fall outside it (a reading, not express text). For 162(3) the "
            "text does not resolve it: the duty to use at least two weeks by the end of the year cannot "
            "be met when the whole entitlement is shorter, and nothing in ZDR-1 scales the figure. The "
            "natural answer (use the whole entitlement) rests on general principles, not on the text.\n\n"
            "This is a candidate for legal review, not an established conflict."
        ) + footer("wt-fault-4", "the 159(2), 161 and 162 rows of `leaveQuotes` that the example uses "
                   "and the second reading `wt-fault-4`, whose verdict (`candidate`) is not an agreement"),
    )

    return [consistent, coherent, out_of_model, unlimited, leave_floor, f3, f4]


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
        "A pilot also encodes Arts. 142–165 (working time, rest and leave) as typed rules and proves "
        "facts about that encoding in Lean 4 (findings `wt-*`). The encoding is a reading of the text, so "
        "every `wt-*` finding has basis `reading`, even where its core is a theorem.",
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
        "- [ ] Owner to revisit the pilot ruling on the weekly rest of 156(1) after the two disagreeing "
        "second readings: keep the stricter per-week floor, or model the 14-day average of 156(3) "
        "(`wt-consistent`, `wt-coherent`, `wt-unlimited`).",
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
