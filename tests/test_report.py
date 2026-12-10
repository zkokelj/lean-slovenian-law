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
    assert [f.id for f in findings] == IDS


def test_quote_and_source(findings):
    for f in findings:
        assert f.quote.strip(), f.id
        if f.id == "pis-npb-222-lag":
            continue
        assert f.source == SOURCE
        assert "8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6" in f.source


def test_status_follows_readings(findings, readings):
    for f in findings:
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
    for fid in IDS:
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
