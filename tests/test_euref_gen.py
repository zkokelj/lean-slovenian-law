"""EU reference data: generation, snapshot and report."""
import csv
import io
import json
import re
import zipfile

import pytest

from sltools import euref_gen as g
from sltools.euref_cellar import formex_articles
from sltools.euref import EuCitation


@pytest.fixture(scope="module")
def files():
    return g.outputs()


@pytest.fixture(scope="module")
def snap():
    return g.Snapshot.load()


def test_committed_files_match_the_generator(files):
    assert [p.name for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text] == []
    assert set(g.OUT.glob("*.lean")) == {p for p in files if p.parent == g.OUT}


def test_ratifications_are_not_read(files):
    rat = {e["module"] for e in json.loads(g.MANIFEST.read_text(encoding="utf-8")) if e.get("ratification")}
    assert not rat & {p.stem for p in files if p.parent == g.OUT}


def test_snapshot_is_whole(snap):
    ids = [a["celex"] for a in snap.acts]
    assert ids == sorted(set(ids)) and all(a["dates"] for a in snap.acts)
    assert snap.info["found"] == len(ids)
    assert not set(snap.info["not_in_cellar"]) & set(ids)
    assert set(snap.lists) <= set(ids)
    sums = (g.DATA / "SHA256SUMS").read_text().splitlines()
    assert all(re.fullmatch(r"[0-9a-f]{64}  \w+/[\w.()-]+", x) for x in sums)
    held = {x.split()[0] for x in sums}
    assert all(s["sha256"] in held for r in snap.lists.values() for s in r["sources"])


def rows(files, name):
    return list(csv.DictReader(io.StringIO(files[g.RESULTS / name])))


def test_known_leads_come_out(files):
    found = {(r["act"], r["article"], r["celex"]): r["suggestion"] for r in rows(files, "eu_ref_candidates.csv")
             if r["check"] == "no such act"}
    for key, meant in {("ZBan4", "97", "32024R0139"): "32004R0139", ("ZViS1", "3", "32025L0036"): "32005L0036",
                       ("ZIUETDS", "20", "32016R0697"): "32016R0679", ("ZMedPri1", "37", "32017R0246"): "32017R0746",
                       ("ZORR", "13", "32022R1060"): "32021R1060"}.items():
        assert found[key].startswith(meant)


def test_date_check_finds_a_number_that_hits_another_act(files):
    (r,) = [r for r in rows(files, "eu_ref_candidates.csv") if r["celex"] == "32008D0316" and r["check"] == "other date"]
    assert r["suggestion"].startswith("32009D0316")


def test_missing_article_shows_a_number_that_hits_another_act(files):
    found = {(r["act"], r["celex"]): r["suggestion"] for r in rows(files, "eu_ref_candidates.csv")
             if r["check"] == "no such article"}
    assert found["ZMedPri1", "32017R0045"].startswith("32017R0745")
    assert found["ZPOmK2", "32013R0001"].startswith("32003R0001")


def test_not_in_force_is_not_a_candidate(files):
    assert {r["check"] for r in rows(files, "eu_ref_candidates.csv")} <= {"no such act", "no such article", "other date"}
    assert "not been checked against the Uradni list" in files[g.RESULTS / "eu_references.md"]


def test_an_act_never_asked_about_stops_the_run(snap):
    r = EuCitation("X", "1", 1, "32099R0001", (), "cite", None, "number", False, "")
    with pytest.raises(g.StaleSnapshot):
        snap.apply([r], [])


def test_a_list_may_begin_with_the_acts_own_articles(snap):
    r = EuCitation("ZDDV1", "141", 1, "32011R0282", ("77", "63b"), "cite", None, "number", False,
                   "77. člen, 63.b člen Izvedbene uredbe (EU) št. 282/2011")
    left = []
    assert [x.arts for x in snap.apply([r], left)] == [("63b",)] and len(left) == 1


def test_one_edit():
    assert g.one_edit("2016/697", "2016/679") and g.one_edit("2016/42", "2016/429") and g.one_edit("2024/139", "2004/139")
    assert not g.one_edit("2016/679", "2016/679") and not g.one_edit("2011/16", "2022/16")


def test_formex_articles_skip_quoted_wording():
    art = "<ARTICLE><TI.ART>{}</TI.ART><ALINEA>x</ALINEA>{}</ARTICLE>"
    xml = ("<ACT><ENACTING.TERMS>" + art.format("Člen 1", "") + art.format("Člen 2", "<QUOT.S>" + art.format("Člen 99", "")
           + "</QUOT.S>") + art.format("Člen\u00a010a", "") + "</ENACTING.TERMS></ACT>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("a.xml", xml)
        z.writestr("a.doc.xml", "<DOC/>")
    assert formex_articles(buf.getvalue()) == ["1", "2", "10a"]
