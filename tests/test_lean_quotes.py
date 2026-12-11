"""Quote tables in the working-time and leave Lean modules against NPB 14 and the inventory."""
import re
from pathlib import Path

import pytest

from sltools.inventory import load_inventory, site_text
from sltools.lean_quotes import lean_strings, read_table
from sltools.normalize import normalize
from sltools.parse import load_elements, parse_act
from sltools.readings import load_readings

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
WT = ROOT / "SlLaw" / "Rules" / "ZDR1" / "WorkingTime.lean"
LEAVE = ROOT / "SlLaw" / "Rules" / "ZDR1" / "Leave.lean"
WT_DIR = ROOT / "data" / "reading" / "working-time"
ENCODED_KINDS = {"floor", "ceiling", "coupling", "exception", "definition"}

# Ruling R4: reconciled-inventory definitions that the encoding does not use. The implementer
# may not relabel them; they are listed in the Task 5 report as "unused definition, relabel
# non-numeric" and skipped here until the controller rules. Each entry is (site, kind).
UNUSED_DEFINITIONS = {
    ("142(2)", "definition"),  # "Efektivni delovni čas ...": no quantity measures effective time
    ("160(3)", "definition"),  # days not counted as leave days: the floor function does not deduct days
}


@pytest.fixture(scope="module")
def act():
    return parse_act(load_elements(RAW))


@pytest.fixture(scope="module")
def wt_quotes():
    return read_table(WT, "wtQuotes")


@pytest.fixture(scope="module")
def leave_quotes():
    return read_table(LEAVE, "leaveQuotes")


@pytest.fixture(scope="module")
def all_quotes(wt_quotes, leave_quotes):
    return wt_quotes + leave_quotes


def _site_in_range(site: str) -> bool:
    m = re.fullmatch(r"(\d+)(?:\.[a-zč])?(?:\(\d+\))?", site)
    return bool(m) and 142 <= int(m.group(1)) <= 165


# ---- read_table itself -------------------------------------------------------------------------

def test_read_table_parses_escapes_and_comments(tmp_path):
    src = tmp_path / "T.lean"
    src.write_text(
        'def other : List (String × String × String) := [("x", "1", "y")]\n'
        "def tbl : List (String × String × String) := [\n"
        '  -- a comment with "quotes" and ]\n'
        '  ("a", "142(1)", "say \\"hi\\" – č"),\n'
        '  ("b", "fact", "")\n'
        "]\n",
        encoding="utf-8",
    )
    assert read_table(src, "tbl") == [("a", "142(1)", 'say "hi" – č'), ("b", "fact", "")]
    assert read_table(src, "other") == [("x", "1", "y")]
    with pytest.raises(KeyError):
        read_table(src, "missing")


def test_tables_nonempty_and_ids_unique(all_quotes):
    ids = [r[0] for r in all_quotes]
    assert len(ids) >= 30
    assert len(ids) == len(set(ids))


# ---- brief tests ------------------------------------------------------------------------------

def test_quotes_verbatim(act, all_quotes):
    for rid, site, quote in all_quotes:
        if site == "fact":
            assert quote == "", rid
            continue
        assert quote, rid
        assert normalize(quote) in site_text(act, site), (rid, site, quote)


def test_sites_in_range(all_quotes):
    for rid, site, _ in all_quotes:
        assert site == "fact" or _site_in_range(site), (rid, site)


def test_every_encoded_inventory_entry_has_rule(all_quotes):
    reconciled = load_inventory(WT_DIR / "inventory.jsonl")["reconciled"]
    sites = {site for _, site, _ in all_quotes}
    missing = [
        (e["site"], e["kind"], e["quote"][:60])
        for e in reconciled
        if e["kind"] in ENCODED_KINDS and (e["site"], e["kind"]) not in UNUSED_DEFINITIONS and e["site"] not in sites
    ]
    assert missing == []


def test_unused_definitions_are_inventory_definitions(all_quotes):
    """The allowlist names real reconciled definitions that no row uses (keeps it from rotting)."""
    reconciled = load_inventory(WT_DIR / "inventory.jsonl")["reconciled"]
    defs = {(e["site"], e["kind"]) for e in reconciled if e["kind"] == "definition"}
    sites = {site for _, site, _ in all_quotes}
    for site, kind in UNUSED_DEFINITIONS:
        assert (site, kind) in defs
        assert site not in sites, site


def _q_constructors() -> list[str]:
    src = WT.read_text(encoding="utf-8")
    m = re.search(r"^inductive Q where\n((?:  \|.*\n|  --.*\n)+)", src, re.M)
    assert m, "inductive Q not found"
    return re.findall(r"^  \| (\w+)", m.group(1), re.M)


def test_no_leave_ceiling():
    """Ruling R3: leave quantities are not quantities of the grid law, and the leave module states
    no ceiling (no `atMost` anywhere in it)."""
    ctors = _q_constructors()
    assert len(ctors) >= 8
    assert not [c for c in ctors if "leave" in c.lower() or "absence" in c.lower()]
    assert "atMost" not in LEAVE.read_text(encoding="utf-8")


def test_rules_have_reading1(all_quotes):
    recs = load_readings(WT_DIR)
    for rid, site, quote in all_quotes:
        r1 = [r for r in recs.get(rid, []) if r.get("reader") == "reading-1"]
        assert len(r1) == 1, rid
        assert r1[0]["site"] == site and r1[0]["quote"] == quote, rid
        assert r1[0]["encoding"], rid


# ---- cross-checks between the Lean source and its tables --------------------------------------

def test_every_lean_cite_has_quote_row(wt_quotes):
    """Every rule `cite` and coupling `cite` in WorkingTime.lean names a row of wtQuotes."""
    ids = {r[0] for r in wt_quotes}
    cites = re.findall(r'cite := "([^"]+)"', WT.read_text(encoding="utf-8"))
    assert len(cites) >= 15
    assert [c for c in cites if c not in ids] == []


def test_question_file_lists_every_row(all_quotes):
    q = (ROOT / "data" / "reading" / "questions" / "wt-rules.md").read_text(encoding="utf-8")
    for rid, _, quote in all_quotes:
        assert f"`{rid}`" in q, rid
        if quote:
            assert quote in q, rid


def test_lean_strings_helper():
    assert lean_strings('("a\\\\b", "c") -- "d"\n "e"') == ["a\\b", "c", "e"]
