import re
from pathlib import Path

import pytest

from sltools.parse import load_elements
from sltools.readings import agreed, load_readings
from sltools.report import (
    CSV_OUT,
    DISCLAIMER,
    MD_OUT,
    NPB14_ID,
    READING_IDS,
    SOURCE,
    build_findings,
    render_csv,
    render_md,
)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
READINGS = ROOT / "data" / "reading"

IDS = ["refs-resolve", "art9-ref-222", "napaka-operative-text", "pis-npb-222-lag", "art94-curve", "counts"]
WT_IDS = ["wt-consistent", "wt-coherent", "wt-out-of-model", "wt-unlimited", "wt-leave-floor",
          "wt-fault-3", "wt-fault-4"]


@pytest.fixture(scope="module")
def elements():
    return load_elements(RAW)


@pytest.fixture(scope="module")
def readings():
    return load_readings(READINGS)


@pytest.fixture(scope="module")
def findings(elements, readings):
    return build_findings(elements, readings)


def by_id(findings, fid):
    return next(f for f in findings if f.id == fid)


def test_ids(findings):
    assert [f.id for f in findings] == IDS + WT_IDS


def test_quote_and_source(findings):
    for f in findings:
        assert f.quote.strip(), f.id
        if f.id == "pis-npb-222-lag":
            continue
        assert f.source == SOURCE
        assert "8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6" in f.source


def test_status_follows_readings(findings, readings):
    for f in findings:
        if f.id.startswith("wt-"):
            continue
        if f.basis == "reading" and f.status == "agreed":
            assert agreed(readings, READING_IDS[f.id]), f.id
        assert f.status == ("agreed" if agreed(readings, READING_IDS[f.id]) else "candidate"), f.id


def test_status_agreed_with_fake_readings(elements):
    fake = {"art9-ref-222": [
        {"finding": "art9-ref-222", "reader": "reading-1", "verdict": "x"},
        {"finding": "art9-ref-222", "reader": "reading-2", "verdict": "agree"},
    ]}
    fs = build_findings(elements, fake)
    assert by_id(fs, "art9-ref-222").status == "agreed"
    assert by_id(fs, "art94-curve").status == "candidate"


def test_mixed_findings_not_labelled_proved(findings):
    # meaning of the law is a reading; only facts about the extracted data / encoding are proved
    assert by_id(findings, "art9-ref-222").basis == "reading"
    assert by_id(findings, "art94-curve").basis == "reading"
    assert by_id(findings, "refs-resolve").basis == "proved"
    assert by_id(findings, "napaka-operative-text").basis == "mechanical"
    assert by_id(findings, "counts").basis == "mechanical"
    assert by_id(findings, "pis-npb-222-lag").basis == "mechanical"


def test_art9_quote(findings):
    f = by_id(findings, "art9-ref-222")
    assert "172. in 222. člena tega zakona" in f.quote
    assert f.site == "ZDR-1 Art. 9(3)"


def test_art9_history(findings):
    body = by_id(findings, "art9-ref-222").body
    assert "PZ-F (Uradni list RS, št. 33/16)" in body
    assert "ZDR-1A (Uradni list RS, št. 52/16) Art. 2" in body
    assert "identical in all 15 pinned texts" in body
    assert "through NPB 14" in body
    assert "has not yet been pinned" not in body
    assert "`pis-npb-222-lag`" in body
    assert "restates a seniority-allowance rule" in body
    assert "who had the allowance when ZDR-1 took effect (\"ob uveljavitvi tega zakona\")" in body
    assert "Whether the reference could be read as allowing a wider" in body
    assert "stale reference" not in body
    assert "on a literal reading it cannot" not in body
    assert "which would explain its place" in body
    assert "For a lawyer to confirm" in body


def test_pis_lag(findings):
    f = by_id(findings, "pis-npb-222-lag")
    assert f.title == "PIS consolidated texts NPB 2–12 keep the original Art. 222 in the body after noting its repeal"
    assert f.site == "PIS ZDR-1 NPB 2–12, Art. 222"
    assert f.quote == ("Zakon o spremembah in dopolnitvah Pomorskega zakonika – PZ-F (Uradni list RS, št. 33/16) "
                       "spreminja 222. člen zakona tako, da se glasi: »222. člen (prenehal veljati)«;")
    for tid in ("11435208", "11468167", "10924029", "19985789", "9350787", "347057165"):
        assert tid in f.source
    assert "SHA256SUMS" in f.source
    assert "| NPB 12 | yes | yes | yes | yes | yes | yes | yes |" in f.body
    assert "| NPB 13 | no | no | no | no | no | yes | yes |" in f.body
    assert "not about the law" in f.body
    assert "its original title \"(dodatek za delovno dobo)\" and text" in f.body
    assert "Art. 223, also repealed by PZ-F, shows the same pattern: in NPB 2–12" in f.body
    assert "NPB 13 is the first text whose body shows it as \"(prenehal veljati)\"" in f.body
    assert "same PZ-F provision" not in f.body


def test_status_pis_lag_with_fake_readings(elements):
    fake = {"pis-npb-222-lag": [
        {"finding": "pis-npb-222-lag", "reader": "reading-1", "verdict": "x"},
        {"finding": "pis-npb-222-lag", "reader": "reading-2", "verdict": "agree"},
    ]}
    fs = build_findings(elements, fake)
    assert by_id(fs, "pis-npb-222-lag").status == "agreed"
    assert by_id(fs, "art9-ref-222").status == "candidate"


def test_napaka_sites(findings):
    f = by_id(findings, "napaka-operative-text")
    assert "ne daljši kot 60 dni" in f.quote
    assert f.site == "ZDR-1 Arts. 94(2), 94(3), 98, 112(1), 157, 165, 191(1), 196"
    assert f.body.count("| Art. 94(3) |") == 2
    assert "3 are empty; the other 9 carry" in f.body


def test_art94_reading_id():
    assert READING_IDS["art94-curve"] == "art94-encoding-v2"


def test_art94_curve_in_years(findings):
    body = by_id(findings, "art94-curve").body
    assert "months" not in body.replace("completed months", "")
    assert "`art94-encoding-v2`" in body


def test_art94_caveats(findings):
    body = by_id(findings, "art94-curve").body
    assert ("- Exactly one year of service gives 30 days ('od enega leta' read as inclusive, 'do enega leta' "
            "as exclusive); to be confirmed by a lawyer.") in body
    assert ("- A sectoral period (kolektivna pogodba na ravni dejavnosti) applies only over 25 years, with a "
            "floor of 60 days and no ceiling, as read.") in body
    assert body.count("(with and without a sectoral period)") == 1
    assert "25-year boundary (with and without a sectoral period)" in body


def test_art94_proved_years_match_lean(findings):
    lean = (ROOT / "SlLaw" / "Rules" / "ZDR1" / "Art94.lean").read_text(encoding="utf-8")
    examples = [l for l in lean.splitlines() if l.startswith("example : minNotice .businessOrIncapacity ")]
    cited = [int(y) for y in re.search(r"values of `minNotice` at ([\d, and]+) completed",
                                       by_id(findings, "art94-curve").body).group(1)
             .replace(" and ", ", ").split(", ")]
    assert cited == [0, 1, 2, 3, 16, 17, 24, 25, 26]
    for y in cited:
        assert any(l.split()[4] == str(y) for l in examples), y
    assert "List.range 50" in lean


def test_npb14_id():
    assert NPB14_ID == "347057165"
    assert f"PIS NPB 14 ({NPB14_ID})" in SOURCE


def test_art94_quote_complete(findings):
    q = by_id(findings, "art94-curve").quote
    for part in ("- do enega leta zaposlitve pri delodajalcu 15 dni,",
                 "- od enega do dveh let zaposlitve pri delodajalcu 30 dni.",
                 "največ pa do 60 dni.", "vendar ne krajši kot 60 dni."):
        assert part in q


def test_md(findings):
    md = render_md(findings)
    assert DISCLAIMER == ("Informational check, not legal advice. "
                          "NPB is unofficial; only Uradni list RS is authoritative.")
    assert DISCLAIMER in md
    assert "no custom axioms" in md
    assert "no axioms" not in md.replace("no custom axioms", "")
    assert "among extracted references" in md
    assert "error in law" not in md.lower()
    assert "(črtan)" in md
    assert "boundary at 25 years is under review" not in md
    assert "25 years and any day more" in md
    assert "completed years" in md
    assert "pending owner sign-off" in md
    assert ("Every finding, including `agreed` ones, is pending owner sign-off and a check against the "
            "Uradni list RS before publication.") in md
    assert "two independent automated readings of the text" in md
    assert "Neither reading is a legal review" in md
    for vendor in ("Claude", "Anthropic", "OpenAI", "GPT", "LLM"):
        assert vendor not in md
    assert "appear to continue a sentence" in md
    assert "left in place when Art. 222 stopped being in force" in md
    assert "the amendment that repealed it" not in md
    assert "confirmed by a lawyer" in md
    assert "comes from the Python extraction, not from Lean" in md
    for fid in IDS + WT_IDS:
        assert f"`{fid}`" in md


def test_before_publishing(findings):
    md = render_md(findings)
    tail = md[md.index("## Before publishing"):]
    assert md.rstrip().endswith(tail.rstrip())
    assert "Owner sign-off on each finding" in tail
    for cite in ("21/13", "PZ-F", "33/16", "ZDR-1A", "52/16", "Uradni list RS"):
        assert cite in tail
    assert "Lawyer review" in tail and "`reading`" in tail


def test_deterministic(findings):
    assert render_md(findings) == render_md(findings)
    assert render_csv(findings) == render_csv(findings)


def test_up_to_date(findings):
    assert MD_OUT.read_text(encoding="utf-8") == render_md(findings)
    assert CSV_OUT.read_text(encoding="utf-8") == render_csv(findings)


# ---- working-time pilot findings (wt-*) ---------------------------------------------------------

from sltools.inventory import load_inventory  # noqa: E402
from sltools.lean_quotes import read_table  # noqa: E402
from sltools.report import (  # noqa: E402
    WT_BASIS_NOTE,
    WT_FAULT_BASIS_NOTE,
    WT_INVENTORY_BASIS_NOTE,
    WT_READINGS,
    wt_rest_on,
)

WT_LEAN = ROOT / "SlLaw" / "Rules" / "ZDR1" / "WorkingTime.lean"
LEAVE_LEAN = ROOT / "SlLaw" / "Rules" / "ZDR1" / "Leave.lean"
WT_AUDIT = ROOT / "SlLaw" / "Audit" / "ZDR1WorkingTime.lean"
INVENTORY = ROOT / "data" / "reading" / "working-time" / "inventory.jsonl"
RETIRED = ["wt.dev.rest.158-2", "wt.dev.rest.158-3", "wt.m.overtimeBan.protection", "wt.m.overtimeBan.older"]
WEEKLY = "wt.156-1.weeklyRest.atLeast1440.perWeek"


def current_ids():
    return ([r[0] for r in read_table(WT_LEAN, "wtQuotes")]
            + [r[0] for r in read_table(LEAVE_LEAN, "leaveQuotes")])


def all_agreed(ids):
    out = {}
    for i in ids:
        out[i] = [{"finding": i, "reader": "reading-1"}, {"finding": i, "reader": "reading-2", "verdict": "agree"}]
    return out


@pytest.fixture(scope="module")
def wt_readings():
    return load_readings(WT_READINGS)


def test_wt_findings_present(findings):
    ids = [f.id for f in findings]
    for fid in WT_IDS:
        assert fid in ids
    for f in findings:
        if f.id in WT_IDS:
            assert f.quote.strip() and f.body.strip(), f.id
            assert f.source == SOURCE, f.id


def test_wt_basis_is_reading(findings):
    for f in findings:
        if f.id in WT_IDS:
            assert f.basis == "reading", f.id
    assert WT_BASIS_NOTE == "proved over the encoding; the encoding is a reading"
    for fid in ("wt-consistent", "wt-coherent", "wt-unlimited", "wt-leave-floor"):
        assert by_id(findings, fid).basis_note == WT_BASIS_NOTE
    # nothing is proved about the out-of-model list: its note must not say "proved"
    assert by_id(findings, "wt-out-of-model").basis_note == WT_INVENTORY_BASIS_NOTE
    assert "nothing in it is proved" in WT_INVENTORY_BASIS_NOTE
    for fid in ("wt-fault-3", "wt-fault-4"):
        assert by_id(findings, fid).basis_note == WT_FAULT_BASIS_NOTE
        assert "Lean example" in WT_FAULT_BASIS_NOTE and "reading" in WT_FAULT_BASIS_NOTE


def test_wt_rest_on_current_ids_only():
    rest = wt_rest_on()
    cur = set(current_ids())
    wt = [r[0] for r in read_table(WT_LEAN, "wtQuotes")]
    assert set(rest) == set(WT_IDS)
    assert rest["wt-consistent"] == wt and rest["wt-coherent"] == wt
    for fid, ids in rest.items():
        for i in ids:
            assert i in cur or i == "wt-inventory" or i.startswith("wt-fault-"), (fid, i)
            assert i not in RETIRED, (fid, i)
    assert WEEKLY in rest["wt-unlimited"]
    assert all(i.startswith("leave.") for i in rest["wt-leave-floor"])
    assert "wt-fault-3" in rest["wt-fault-3"] and "wt-fault-4" in rest["wt-fault-4"]
    assert "wt-fault-1" in rest["wt-unlimited"] and "wt-fault-2" in rest["wt-unlimited"]


def test_wt_status_requires_all_rules_agreed(elements):
    ids = current_ids()
    fake = all_agreed(ids)
    fs = build_findings(elements, {}, wt_readings=fake)
    assert by_id(fs, "wt-consistent").status == "agreed"
    assert by_id(fs, "wt-coherent").status == "agreed"
    assert by_id(fs, "wt-leave-floor").status == "agreed"
    # one rule without a reading-2 verdict: candidate
    fake2 = dict(fake)
    fake2["wt.144-3.day.atMost600"] = [{"finding": "wt.144-3.day.atMost600", "reader": "reading-1"}]
    fs2 = build_findings(elements, {}, wt_readings=fake2)
    assert by_id(fs2, "wt-consistent").status == "candidate"
    assert by_id(fs2, "wt-coherent").status == "candidate"
    assert by_id(fs2, "wt-leave-floor").status == "agreed"
    # fault findings stay candidates: their own record never says "agree"
    assert by_id(fs, "wt-fault-3").status == "candidate"
    assert by_id(fs, "wt-fault-4").status == "candidate"


def test_wt_retired_ids_do_not_influence_status(elements):
    fake = all_agreed(current_ids())
    for i in RETIRED:
        fake[i] = [{"finding": i, "reader": "reading-1"}, {"finding": i, "reader": "reading-2", "verdict": "disagree"}]
    fs = build_findings(elements, {}, wt_readings=fake)
    assert by_id(fs, "wt-consistent").status == "agreed"
    assert by_id(fs, "wt-coherent").status == "agreed"
    for f in fs:
        for i in RETIRED:
            assert i not in f.body, (f.id, i)


def test_wt_real_status(findings, wt_readings):
    # the weekly-rest rule has two disagreeing reading-2 records (156(3) average): candidate
    assert not agreed(wt_readings, WEEKLY)
    for fid in ("wt-consistent", "wt-coherent", "wt-unlimited", "wt-fault-3", "wt-fault-4"):
        assert by_id(findings, fid).status == "candidate", fid
    assert by_id(findings, "wt-leave-floor").status == "agreed"
    # reading-1 and reading-2 gave different kinds at some out-of-model sites
    assert by_id(findings, "wt-out-of-model").status == "candidate"
    for fid in ("wt-consistent", "wt-coherent", "wt-unlimited"):
        body = by_id(findings, fid).body
        assert f"`{WEEKLY}`" in body, fid
        assert "14 zaporednih dni" in body, fid


def test_wt_delta_record_cited(findings):
    body = by_id(findings, "wt-consistent").body
    assert "wt-rules-delta.md" in body
    for i in ("wt.155-1.dailyRest.atLeast720", "wt.155-2.dailyRest.atLeast660", WEEKLY):
        assert f"`{i}`" in body
    assert "later reading-2 record" in body


def test_out_of_model_lists_sites(findings):
    f = by_id(findings, "wt-out-of-model")
    oom = [e for e in load_inventory(INVENTORY)["reconciled"] if e["kind"] == "out-of-model"]
    assert len(oom) == 51
    for e in oom:
        assert f"| {e['site']} |" in f.body, e["site"]
        assert e["quote"] in f.body, e["site"]
    assert f.body.count("\n| ") == len(oom) + 1  # header row + one row per entry
    for fig in ("≥ 36 h/week", "≥ 1 day", "≤ 12 months", "> 4 and ≤ 6 months", "≤ 12 months per calendar year",
                "notice to employer ≥ 3 days"):
        assert fig in f.body, fig
    for reason in ("deviation", "average", "schedule", "open-standard", "procedural",
                   "other (proportional entitlement, base not stated)"):
        assert reason in f.body, reason
    assert "provenance" not in f.body
    assert "reconciled" in f.body


def test_wt_coherent_caveats(findings):
    body = by_id(findings, "wt-coherent").body
    assert "a fortiori" in body
    assert "stricter floor only makes coherence harder" in body
    for art in ("Art. 145", "147(1)", "158(1)", "154(2)", "six daily rests", "lower bound"):
        assert art in body, art
    assert "well-formed and no deviation flag" in body
    assert "148(5)" in body and "154(1)" in body  # floors outside the couplings named


def test_wt_consistent_completeness(findings):
    body = by_id(findings, "wt-consistent").body
    assert "`wt_complete`" in body and "`wt_no_dead_rules`" in body
    assert "stricter per-week reading" in body
    # the clash check can only bite on full time; the body says so and cites the theorem
    assert "`wt_two_sided`" in body and "only full time carries both a floor" in body
    assert "or 11 under uneven distribution or temporary redistribution" in body


def test_wt_weekly_rest_ruling_matches_before_publishing(findings):
    md = render_md(findings)
    before = md[md.index("## Before publishing"):]
    assert "Owner to revisit the pilot ruling on the weekly rest of 156(1)" in before
    for fid in ("wt-consistent", "wt-coherent", "wt-unlimited"):
        body = by_id(findings, fid).body
        assert "kept for this pilot by an owner ruling" in body, fid
        assert "(see Before publishing)" in body, fid
        assert "approved by the project owner" not in body, fid


def test_wt_unlimited(findings):
    f = by_id(findings, "wt-unlimited")
    assert "`complementary`" in f.body and "`weekWork`" in f.body
    assert "66(1)" in f.body and "Art. 66" in f.body
    assert "encoding gap" in f.body
    assert "No conflict in the law is claimed" in f.body


def test_wt_faults_are_candidates_for_review(findings):
    f3, f4 = by_id(findings, "wt-fault-3"), by_id(findings, "wt-fault-4")
    assert "največ sedem delovnih dni" in f3.quote and "najmanj en delovni dan" in f3.quote
    assert "izrabiti najmanj dva tedna" in f4.quote
    for f in (f3, f4):
        assert "candidate for legal review" in f.body
        assert "faults.jsonl" in f.body
        assert f"`{f.id}`" in f.body


def test_wt_theorems_exist(findings):
    lean = WT_AUDIT.read_text(encoding="utf-8")
    names = set()
    for f in findings:
        if f.id in WT_IDS:
            names |= set(re.findall(r"`((?:wt|leave)_[A-Za-z0-9_]+)`", f.body))
    assert {"wt_consistent", "wt_coherent", "wt_compliable", "wt_no_dead_rules", "wt_complete",
            "wt_uncapped", "wt_uncapped_iff", "wt_two_sided", "leave_floor_ge_20", "leave_parts_fit"} <= names
    for n in names:
        assert re.search(rf"^theorem {n}\b", lean, re.M), n


def test_wt_no_overclaim(findings):
    md = render_md(findings)
    wt = md[md.index("## `wt-consistent`"):md.index("## Before publishing")]
    low = wt.lower()
    for bad in ("the law is consistent", "zdr-1 is consistent", "error in the law", "errors in the law",
                "fault in the law", "proves that the law", "the law has an error", "mistake"):
        assert bad not in low, bad
    assert "not about the law itself" in md
    assert "keep the stricter per-week floor" in md[md.index("## Before publishing"):]
