from pathlib import Path

import pytest

from sltools.normalize import normalize
from sltools.parse import load_elements, parse_act

RAW = Path(__file__).resolve().parent.parent / "data" / "raw" / "zdr1_npb14.json"


@pytest.fixture(scope="module")
def act():
    return parse_act(load_elements(RAW))


def by_id(act, art_id):
    return next(a for a in act if a.id == art_id)


def test_article_count(act):
    assert len(act) == 243


def test_lettered(act):
    ids = [a.id for a in act]
    assert [i for i in ids if "." in i] == ["65.a", "67.a", "67.b", "141.a", "142.a", "167.a", "168.a", "189.a", "189.b", "217.a", "217.b", "217.c", "217.č"]


def test_repealed(act):
    assert [a.id for a in act if a.status == "repealed"] == ["218", "219", "220", "221", "222", "223"]


def test_struck(act):
    assert [a.id for a in act if a.status == "struck"] == ["181"]


def test_titles(act):
    assert by_id(act, "94").title == "(minimalni odpovedni roki)"


def test_art94_trailing(act):
    p = {p.num: p for p in by_id(act, "94").paragraphs}
    assert p[2].trailing == ["S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni."]
    assert len(p[3].trailing) == 2 and p[3].trailing[0].startswith("Nad dve leti") and p[3].trailing[1].startswith("Nad 25 let")


def test_all_napaka_kept(act):
    assert sum(len(p.trailing) for a in act for p in a.paragraphs) == 9  # 12 napaka, 3 whitespace-only


def test_midsentence_napaka(act):
    assert any(t.startswith("je dolžan izdelati program") for p in by_id(act, "98").paragraphs for t in p.trailing)


def test_chapter(act):
    assert by_id(act, "217").chapter.startswith("IX.")


def test_normalize():
    assert normalize("94. člen<div>(prenehal veljati)</div>") == "94. člen (prenehal veljati)"


DATA = Path(__file__).resolve().parent.parent / "data" / "raw"


@pytest.fixture(scope="module")
def acts():
    files = {"zvpot1": "zvpot1_npb01_662020552.json", "zgd1": "zgd1_npb24_603422892.json",
             "zpp": "zpp_npb30_161587001.json", "oz": "oz_npb04_4903572.json"}
    return {k: {a.id: a for a in parse_act(load_elements(DATA / f))} for k, f in files.items()}


def test_header_counts(acts):
    # article-number lines counted by a plain regex over the raw elements; OZ's 1060–1062
    # appear only inside a quotation in the notes at the end, not in the body
    assert {k: len(v) for k, v in acts.items()} == {"zvpot1": 266, "zgd1": 843, "zpp": 554, "oz": 1060}


def test_title_on_header_line(acts):
    assert acts["zvpot1"]["14"].title == "(označevanje in upoštevanje cen)"


def test_title_in_del_element(acts):
    assert acts["zvpot1"]["6"].title == "(prodajni pogoji)"


def test_two_letter_suffix(acts):
    assert acts["zgd1"]["70.da"].title == "(predložitev informacij na evropsko enotno točko dostopa)"


def test_title_before_header(acts):
    assert acts["oz"]["1"].title == "Uporaba tega zakonika"
    assert acts["oz"]["185"].title == "Deljena odgovornost in zmanjšanje odškodnine"


def test_status_markers(acts):
    assert acts["zvpot1"]["158"].status == "struck"  # "158. člen (črtan)"
    assert acts["zpp"]["121"].status == "struck"  # "(črtan)" in a napaka element
    assert acts["oz"]["376"].status == "struck"
    a184 = acts["oz"]["184"]
    assert a184.status == "annulled" and a184.title == "Dedovanje in odstop terjatve za povrnitev nepremoženjske škode"


def test_alinea_items_kept(acts):
    assert sum(len(p.items) for a in acts["zvpot1"].values() for p in a.paragraphs) == 724


def test_numbering_has_no_gaps(acts):
    # article numbers run 1..max without gaps and never go back; letters only add articles
    for name, arts in acts.items():
        nums = [int(i.split(".")[0]) for i in arts]
        assert nums == sorted(nums), name
        assert set(nums) == set(range(1, max(nums) + 1)), name
    assert {k: max(int(i.split(".")[0]) for i in v) for k, v in acts.items()} == {
        "zvpot1": 249, "zgd1": 709, "zpp": 503, "oz": 1059}


# --- corpus acts (data/acts.json) ---------------------------------------------------------

import json  # noqa: E402

from sltools.parse import quote_depth  # noqa: E402

MANIFEST = json.loads((DATA.parent / "acts.json").read_text())


@pytest.fixture(scope="module")
def corpus():
    return {r["key"]: parse_act(load_elements(DATA / r["text"])) for r in MANIFEST}


def test_corpus_numbering_has_no_gaps(corpus):
    for name, arts in corpus.items():
        nums = [int(a.id.split(".")[0]) for a in arts]
        assert nums == sorted(nums), name
        assert set(nums) == set(range(1, max(nums) + 1)), name
        assert len({a.id for a in arts}) == len(arts), name


def test_quote_carries_over_only_when_element_starts_with_it():
    assert quote_depth("»III. PREHODNE IN KONČNE DOLOČBE", 0) == 1  # quoted note opens
    assert quote_depth("Ta zakon začne veljati … Slovenije.«.", 1) == 0
    # ZTuj-2 Art. 31(2): an unclosed » inside a sentence stays local to its element
    assert quote_depth("(2) Pravico … »modri karti EU ali", 0) == 0
    assert quote_depth("V členu se besedilo »x« nadomesti z besedilom »y«.", 0) == 0


def test_unclosed_quote_does_not_swallow_articles(corpus):
    ids = {k: [a.id for a in v] for k, v in corpus.items()}
    assert len(ids["ztuj2"]) == 209 and ids["ztuj2"][-1] == "152"
    assert ids["zpiz2"][-3:] == ["430", "430.a", "431"]  # once lost to ZPIZ-2's last note


def test_nested_items_kept(corpus):
    # points and indents below other points (crkovna_tocka_za_odstavkom, alinea_za_stevilcno_tocko, …)
    zekom2 = {x.id: x for x in corpus["zekom2"]}
    assert sum(len(p.items) for p in zekom2["3"].paragraphs) == 100
    assert sum(len(p.items) for x in corpus["zutd"] for p in x.paragraphs) == 640


def test_rocni_vnos_kept(corpus):
    texts = [t for a in corpus["zvis1"] for p in a.paragraphs for t in p.trailing]
    assert any("kot njena članica pripojijo javni univerzi" in t for t in texts)


def test_header_quirks_from_batch_01(corpus):
    # ZPotK-3 Art. 38: »…« in the inline title does not swallow the article
    zpotk3 = {a.id: a for a in corpus["zpotk3"]}
    assert zpotk3["38"].title.startswith("(uporaba izrazov »neodvisno svetovanje«")
    # ZPlaSSIED NPB 3: header "244 člen" without the dot
    assert "244" in {a.id for a in corpus["zplassied"]}


def test_header_quirks_from_batch_02(corpus):
    # ZAgrS NPB 2: a bare "35. člena" is the header of Art. 35
    assert "35" in {a.id for a in corpus["zagrs"]}
    # ZZLPPO NPB 5: "66. člen" after "… spreminja 66. člen zakona tako, da se glasi:" is quoted
    # new wording in a note, not an article; the act ends at Art. 62
    assert [a.id for a in corpus["zzlppo"]][-1] == "62"


def test_missing_first_header(corpus):
    # ZFZ NPB 6: no "1. člen" line; the paragraphs after the act's title are Art. 1
    a1 = corpus["zfz"][0]
    assert a1.id == "1" and len(a1.paragraphs) == 3
    assert a1.paragraphs[0].text.startswith("Ta zakon v skladu z Direktivo 2002/47/ES")


def test_header_tagged_npb(corpus):
    # ZDVP NPB 3: the header "6. člen" is tagged npb, not clen
    assert [a.id for a in corpus["zdvp"]][:8] == ["1", "2", "3", "4", "5", "5.a", "6", "7"]


def test_header_run_into_first_paragraph(corpus):
    # one odstavek element holds the header and the first sentence: "14. člen Sodnik …" (ZSS
    # NPB 26), "7 člen Revizijski organ …" (ZZPLP); taken only for the next article number
    zss = {a.id: a for a in corpus["zss"]}
    assert zss["14"].paragraphs[0].text.startswith("Sodnik izpolnjuje pogoje za imenovanje")
    assert [a.id for a in corpus["zzplp"]] == [str(i) for i in range(1, 10)]


def test_unclosed_paragraph_quote_ends_at_next_article(corpus):
    # PIS leaves out the « after a quoted paragraph wording; the act's own next article ends it.
    # ZOAIS NPB 1 had lost Arts. 190-240, ZIUOPDVE NPB 5 everything after Art. 21.
    assert [a.id for a in corpus["zoais"]][-1] == "240" and len(corpus["zoais"]) == 241
    ids = [a.id for a in corpus["ziuopdve"]]
    assert ids[-1] == "137" and "22" in ids
    # quotes in the notes still hold: OZ ends at Art. 1059, its transitional provisions are notes


def test_ratification_keeps_only_the_act_own_articles(corpus):
    # treaty text between Art. 2 ("… se v izvirniku … glasi:") and the act's Arts. 3-4
    # (ZAKO3029: the treaty numbers its articles 1., 2., … 14. too)
    bcassv = corpus["bcassv"]
    assert [a.id for a in bcassv] == ["1", "2", "3", "4"]
    assert bcassv[1].paragraphs[0].text.endswith("glasijo:*")
    assert bcassv[3].paragraphs[0].text.startswith("Ta zakon začne veljati")
    # the whole act first, the treaty after it (ZAKO5839, 52 treaty articles left out)
    assert [a.id for a in corpus["mkcjve"]] == ["1", "2", "3", "4"]
    # a government decree ratifying: "Ta uredba začne veljati" (ZAKO4329)
    assert [a.id for a in corpus["uredba_zako4329"]] == ["1", "2", "3", "4"]
    # Art. 1 tagged napaka (ZAKO1039)
    assert [a.id for a in corpus["bhulzo"]] == ["1", "2", "3", "4"]
    # garbled act headers: "1. len" (ZAKO1121), "1. člen" tagged napaka (ZAKO610); the treaty
    # announced without "glasi" (ZAKO8918: "… in prevodu v slovenskem jeziku:")
    for name in ("bitpodm", "busfpi", "bhrsuzp"):
        act = corpus[name]
        assert [a.id for a in act] == ["1", "2", "3", "4"], name
        assert act[0].paragraphs[0].text.startswith("Ratificira se"), name
        assert act[3].paragraphs[0].text.startswith("Ta zakon začne veljati"), name


def test_misplaced_repealed_stubs(corpus):
    # ZVRS NPB 19 gives "34.-37. člen (prenehal veljati)" between Arts. 28 and 29; Art. 34 also
    # stands in place with its text. The stub 34 is dropped, 35-37 go after Art. 34.
    zvrs = corpus["zvrs"]
    ids = [a.id for a in zvrs]
    assert len(ids) == len(set(ids)) == 40
    assert ids[ids.index("28"):ids.index("28") + 2] == ["28", "29"]
    assert ids[-4:] == ["34", "35", "36", "37"]
    by_id = {a.id: a for a in zvrs}
    assert by_id["34"].status == "in_force"
    assert by_id["34"].paragraphs[0].text.startswith("Ta zakon začne veljati")
    assert all(by_id[i].status == "repealed" for i in ("35", "36", "37"))


def test_constitution(corpus):
    # Ustava Republike Slovenije (PIS USTA1): 174 articles and 3.a, 62.a, 70.a, 74.a
    ids = [a.id for a in corpus["urs"]]
    assert len(ids) == 178 and ids[-1] == "174"
    assert [i for i in ids if "." in i] == ["3.a", "62.a", "70.a", "74.a"]
