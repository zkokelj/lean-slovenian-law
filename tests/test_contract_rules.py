"""The rules behind the contract checks: quotes against the pinned texts, and the two readings."""
import json
import re
from pathlib import Path

import pytest

from sltools.inventory import site_text
from sltools.lean_quotes import read_table
from sltools.normalize import normalize
from sltools.parse import load_elements, parse_act
from sltools.readings import agreed, load_readings

ROOT = Path(__file__).resolve().parent.parent
TERMS = ROOT / "SlLaw" / "Rules" / "ZDR1" / "ContractTerms.lean"
QUESTIONS = ROOT / "data" / "reading" / "questions" / "contract-rules.md"
READINGS = ROOT / "data" / "reading" / "contract-rules.jsonl"
OPEN = {"c.94.employeeShorter", "c.144.agreementYear"}  # the two readings differ


@pytest.fixture(scope="module")
def text():
    zdr = parse_act(load_elements(ROOT / "data" / "raw" / "zdr1_npb14.json"))
    oz = parse_act(load_elements(ROOT / "data" / "raw" / "oz_npb04_4903572.json"))
    return lambda site: site_text(oz, site[3:]) if site.startswith("OZ ") else site_text(zdr, site)


def test_quotes_verbatim(text):
    rows = read_table(TERMS, "contractQuotes")
    assert len(rows) >= 20 and len({r[0] for r in rows}) == len(rows)
    for rid, site, quote in rows:
        assert quote and normalize(quote) in text(site), (rid, site)


def test_article_lists_match_the_text(text):
    src = TERMS.read_text(encoding="utf-8")
    listed = re.search(r"def agreementArticles .*?\[(.*?)\]", src, re.S)[1]
    in_text = re.search(r"v primerih iz (.*?) člena", text("9(3)"))[1]
    assert re.findall(r"\d+", listed) == re.findall(r"\d+", in_text)
    ordinals = {"sedmi": 7, "osmi": 8, "deveti": 9, "deseti": 10, "enajsti": 11, "dvanajsti": 12}
    words = re.search(r"navedenih v (.*?) alineji", text("31(2)"))[1]
    indents = re.search(r"def referenceIndents .*?\[(.*?)\]", src, re.S)[1]
    assert [ordinals[w] for w in re.findall(r"\w+", words) if w != "in"] == [int(n) for n in re.findall(r"\d+", indents)]


def test_question_file_quotes_the_statute(text):
    q = QUESTIONS.read_text(encoding="utf-8")
    sites = re.findall(r"^- \*\*(.+?)\*\*: (.*)$", q, re.M)
    assert len(sites) >= 40
    for site, words in sites:
        assert words == text(site), site


def test_readings_are_complete_and_compared_by_answer():
    records = [json.loads(line) for line in READINGS.read_text(encoding="utf-8").splitlines()]
    ids = re.findall(r"^### `(.+?)`", QUESTIONS.read_text(encoding="utf-8"), re.M)
    by = {who: {r["finding"]: r for r in records if r["reader"] == who} for who in ("reading-1", "reading-2")}
    assert list(by["reading-1"]) == list(by["reading-2"]) == ids and len(records) == 2 * len(ids)
    for i in ids:
        same = by["reading-1"][i]["answer"] == by["reading-2"][i]["answer"]
        assert by["reading-2"][i]["verdict"] == ("agree" if same else "disagree"), i


def test_open_disagreements():
    readings = load_readings(ROOT / "data" / "reading")
    ids = [i for i in readings if i.startswith("c.")]
    assert {i for i in ids if not agreed(readings, i)} == OPEN
