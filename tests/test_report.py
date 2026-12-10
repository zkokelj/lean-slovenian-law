from pathlib import Path

import pytest

from sltools.parse import load_elements
from sltools.readings import agreed, load_readings
from sltools.report import (
    CSV_OUT,
    DISCLAIMER,
    MD_OUT,
    READING_IDS,
    SOURCE,
    build_findings,
    render_csv,
    render_md,
)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
READINGS = ROOT / "data" / "reading"

IDS = ["refs-resolve", "art9-ref-222", "napaka-operative-text", "art94-curve", "counts"]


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


def test_art9_quote(findings):
    f = by_id(findings, "art9-ref-222")
    assert "172. in 222. člena tega zakona" in f.quote
    assert f.site == "ZDR-1 Art. 9(3)"


def test_napaka_sites(findings):
    f = by_id(findings, "napaka-operative-text")
    assert "ne daljši kot 60 dni" in f.quote
    assert f.site == "ZDR-1 Arts. 94(2), 94(3), 94(3), 98, 112(1), 157, 165, 191(1), 196"


def test_art94_reading_id():
    assert READING_IDS["art94-curve"] == "art94-encoding-v2"


def test_art94_curve_in_years(findings):
    body = by_id(findings, "art94-curve").body
    assert "months" not in body.replace("completed months", "")
    assert "`art94-encoding-v2`" in body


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
    assert "appear to continue a sentence" in md
    assert "left in place when Art. 222 stopped being in force" in md
    assert "the amendment that repealed it" not in md
    assert "confirmed by a lawyer" in md
    assert "comes from the Python extraction, not from Lean" in md
    for fid in IDS:
        assert f"`{fid}`" in md


def test_deterministic(findings):
    assert render_md(findings) == render_md(findings)
    assert render_csv(findings) == render_csv(findings)


def test_up_to_date(findings):
    assert MD_OUT.read_text(encoding="utf-8") == render_md(findings)
    assert CSV_OUT.read_text(encoding="utf-8") == render_csv(findings)
