from pathlib import Path

import pytest

from sltools.inventory import (
    OUT_OF_MODEL_REASONS,
    load_inventory,
    paragraph_sites,
    site_text,
    uncovered,
)
from sltools.normalize import normalize
from sltools.parse import load_elements, parse_act
from sltools.readings import agreed, load_readings

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "zdr1_npb14.json"
INVENTORY = ROOT / "data" / "reading" / "working-time" / "inventory.jsonl"
KINDS = {"floor", "ceiling", "coupling", "exception", "definition", "out-of-model", "non-numeric"}


@pytest.fixture(scope="module")
def act():
    return parse_act(load_elements(RAW))


READERS = ["reading-1", "reading-2", "reconciled"]


@pytest.fixture(scope="module")
def inventories():
    return load_inventory(INVENTORY)


@pytest.fixture(params=READERS)
def entries(request, inventories):
    return inventories[request.param]


def test_paragraph_sites_range(act):
    sites = paragraph_sites(act, 142, 165)
    for s in ("142.a(1)", "144(3)", "155(2)", "165"):
        assert s in sites
    assert "141.a(1)" not in sites
    assert not any(s.startswith("166") for s in sites)
    assert len(sites) == len(set(sites))
    assert len(paragraph_sites(act, 142, 165)) == 85


def test_paragraph_sites_order(act):
    sites = paragraph_sites(act, 142, 165)
    assert sites[:4] == ["142(1)", "142(2)", "142(3)", "142.a(1)"]
    assert sites[-1] == "165"


def test_uncovered():
    assert uncovered(["1(1)", "1(2)", "2"], [{"site": "1(2)"}]) == ["1(1)", "2"]


def test_inventory_covers_all(act, entries):
    assert uncovered(paragraph_sites(act, 142, 165), entries) == []


def test_entries_well_formed(act, entries):
    sites = set(paragraph_sites(act, 142, 165))
    for e in entries:
        assert e["site"] in sites, e
        assert e["kind"] in KINDS, e
        assert e["quote"], e


def test_out_of_model_has_reason(entries):
    for e in entries:
        if e["kind"] == "out-of-model":
            r = e.get("reason", "")
            assert r in OUT_OF_MODEL_REASONS or (r.startswith("other:") and len(r) > 6), e


def test_quotes_verbatim(act, entries):
    for e in entries:
        assert normalize(e["quote"]) in site_text(act, e["site"]), e


def test_wt_inventory_agreed():
    assert agreed(load_readings(INVENTORY.parent), "wt-inventory")


def test_verdict_line_is_not_an_inventory_reader(inventories):
    assert set(inventories) == set(READERS)
