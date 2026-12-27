from pathlib import Path

import pytest

from sltools.parse import Article, Paragraph, load_elements, parse_act
from sltools.refs import count_relative, extract_external, extract_refs, named_articles, parse_number_list

RAW = Path(__file__).resolve().parent.parent / "data" / "raw" / "zdr1_npb14.json"

# Golden counts for NPB 14, fixed after a manual spot check (see data/README.md).
EXPLICIT_N = 198
PAREN_N = 31
RELATIVE_N = 102


@pytest.fixture(scope="module")
def act():
    return parse_act(load_elements(RAW))


@pytest.fixture(scope="module")
def refs(act):
    return extract_refs(act)


def texts(act, art_id):
    a = next(a for a in act if a.id == art_id)
    return [t for p in a.paragraphs for t in [p.text, *p.items, *p.trailing]]


def test_list_with_repealed(refs):
    r = [x.cited for x in refs if x.citing == "9" and x.kind == "explicit" and "222." in x.quote]
    assert r == ["33", "54", "59", "94", "120", "132", "144", "158", "172", "222"]


def test_range():
    assert parse_number_list("126. do 130., 133. do 135. in 137.") == ["126", "127", "128", "129", "130", "133", "134", "135", "137"]


def test_lettered_ref():
    assert parse_number_list("217.č") == ["217.č"]


def test_number_list_separators():
    assert parse_number_list("65. ali 67.") == ["65", "67"]
    assert parse_number_list("168. ali 168.a") == ["168", "168.a"]
    assert parse_number_list("4.") == ["4"]


def test_paragraph_ref(refs):
    assert any(x.cited == "31" and x.cited_par == 1 for x in refs)


def test_paragraph_only_on_first(refs):
    # 217.a(1) 16.: "tretji, četrti in peti odstavek 160. člena" names several paragraphs
    r = [x for x in refs if x.citing == "217.a" and x.cited in ("66", "159", "160")]
    assert [(x.cited, x.cited_par) for x in r] == [("66", 3), ("159", None), ("160", None)]


def test_parenthetical(refs):
    p = [(x.citing, x.cited) for x in refs if x.kind == "parenthetical"]
    # "(151. in 152. člen)" is in Art. 217.a (penalty provision), not Art. 217
    assert ("217.a", "151") in p and ("217.a", "152") in p
    assert {c for c, _ in p} <= {"146", "217", "217.a", "217.b", "217.c"}


def test_chain_before_tega_zakona(refs):
    # 217(1) 15.: "v nasprotju s 85. členom in tretjim odstavkom 89. člena tega zakona"
    r = [(x.cited, x.cited_par) for x in refs if x.citing == "217" and x.cited in ("85", "89")]
    assert r == [("85", None), ("89", 3)]


def test_quotes_are_verbatim(refs, act):
    for x in refs:
        assert any(x.quote in t for t in texts(act, x.citing)), x


def test_external_not_internal(refs, act):
    assert not any(x.citing == "229" for x in refs)  # 229(2) cites old ZDR 218–223
    assert any(c == "229" for c, _ in extract_external(act))


def test_counts_golden(refs, act):
    assert len([x for x in refs if x.kind == "explicit"]) == EXPLICIT_N
    assert len([x for x in refs if x.kind == "parenthetical"]) == PAREN_N
    assert count_relative(act) == RELATIVE_N


def test_lettered_range_follows_document_order():
    from sltools.parse import load_elements, parse_act
    act = parse_act(load_elements(Path(__file__).resolve().parent.parent / "data" / "raw" / "zgd1_npb24_603422892.json"))
    refs = [r for r in extract_refs(act) if r.citing == "281.b" and r.quote.startswith("579. do 673.a")]
    cited = [r.cited for r in refs]
    assert cited[0] == "579" and cited[-1] == "673.a" and "579.a" in cited


def test_two_letter_number():
    assert parse_number_list("70.da") == ["70.da"]


def test_listed_article_of_other_document_is_not_internal():
    # ZSPJS Art. 49.b lists articles of a collective agreement: "- 80.g člen (povečanje dodatka iz 80.e člena)"
    from sltools.refs import _LISTED_ARTICLE
    assert _LISTED_ARTICLE.match("- 80.g člen (povečanje dodatka iz 80.e člena),")
    assert not _LISTED_ARTICLE.match("- 80.g člen tega zakona (povečanje dodatka iz 80.e člena),")
    assert not _LISTED_ARTICLE.match("Za plačilo (iz 80. člena) se uporablja …")


def refs_in(text, ids=()):
    act = [Article(i, "", "in_force", "", []) for i in ids] + [Article("500", "", "in_force", "", [Paragraph(None, text)])]
    return [(r.cited, r.cited_par) for r in extract_refs(act)]


@pytest.mark.parametrize("text, cited", [
    ("iz prvega odstavka 297. a člena tega zakona", [("297.a", 1)]),  # ZGD-1 Art. 296
    ("iz 37.b. člena tega zakona", [("37.b", None)]),  # ZLS Art. 37.c
    ("iz 110 člena tega zakona", [("110", None)]),  # ZVO-2 Art. 142
    ("iz 16. in 18 člena tega zakona", [("16", None), ("18", None)]),  # ZKVCTC Art. 19
    ("39., 49., in 50 člena tega zakona", [("39", None), ("49", None), ("50", None)]),  # ZSDP-1 Art. 111
    ("15., 16., in 17. člena tega zakona", [("15", None), ("16", None), ("17", None)]),  # ZPIZ-2 Art. 124
    ("v nasprotju s 43.členom tega zakona", [("43", None)]),  # ZŽiv Art. 110
    ("z drugim odstavkom 29. Člena tega zakona", [("29", 2)]),  # ZDZdr Art. 107
    ("po 53. čČlenu tega zakona", [("53", None)]),  # ZVEtL-1 Art. 57
    ("iz 4, člena tega zakona", [("4", None)]),  # ZDen Art. 8
    ("prvega odstavka 544.. člena tega zakona", [("544", 1)]),  # ZTFI-1 Art. 546
    ("s 357. členom tega zakon in drugim", [("357", None)]),  # ZTFI-1 Art. 195
    ("iz 113. in 114. člena, tega zakona so", [("113", None), ("114", None)]),  # SZ Art. 117
    ("iz tretjega odstavka a165.a člena tega zakona", [("a165.a", 3)]),  # ZKP Art. 165.a
    ("iz č42.a in d42.a člena tega zakona", [("č42.a", None), ("d42.a", None)]),  # ZOZP
    ("iz 3.eaa člena tega zakona", [("3.eaa", None)]),
])
def test_spellings_of_a_reference(text, cited):
    assert refs_in(text) == cited


def test_not_read_as_references():
    for text in ("v 5 členih tega zakona", "iz prvega člena tega zakona", "88. in nadaljnjih členov tega zakona",
                 "razen po 7/a členu tega zakona", "v 5. členu", "iz 16. točke tega člena"):
        assert refs_in(text) == [], text


def test_named_articles_are_the_ends_of_a_range():
    assert named_articles("80. do 80.j člena tega zakona") == {"80", "80.j"}
    assert named_articles("drugega odstavka 49. c člena tega zakona") == {"49.c"}
    assert named_articles("(66.b, 67. in 119.a člen)") == {"66.b", "67", "119.a"}
