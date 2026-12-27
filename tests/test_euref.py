"""Citations of EU acts: the patterns, and the reading of the saved samples."""
from sltools.euref import extract_eu
from sltools.euref_sample import score
from sltools.parse import Article, Paragraph


def cites(*pars: str, module: str = "X"):
    act = [Article(str(i), "", "in_force", "", [Paragraph(1, p)]) for i, p in enumerate(pars, 1)]
    return extract_eu(module, act)


def pairs(*pars: str):
    return [(c.celex, c.arts) for c in cites(*pars)[0]]


def test_number_forms():
    assert pairs("v skladu z Uredbo (EU) 2016/679") == [("32016R0679", ())]
    assert pairs("v skladu z Uredbo (EU) št. 575/2013") == [("32013R0575", ())]
    assert pairs("v skladu z Uredbo 575/2013/EU") == [("32013R0575", ())]
    assert pairs("v skladu z Direktivo 2013/36/EU") == [("32013L0036", ())]
    assert pairs("v skladu z Direktivo 89/665/EGS") == [("31989L0665", ())]
    assert pairs("v skladu z Uredbo Sveta (EGS) št. 2137/85") == [("31985R2137", ())]
    assert pairs("v skladu s Priporočilom Komisije 2003/361/ES") == [("32003H0361", ())]


def test_lists_share_the_kind_of_act():
    assert pairs("vnose, določene v Uredbah 1072/2009/ES in 1073/2009/ES") == [("32009R1072", ()), ("32009R1073", ())]


def test_the_kind_is_the_nearest_word():
    assert pairs("Uredba 1030/2002/ES in prebivanje po 10. čl. DIR 2004/38/ES") == [
        ("32002R1030", ()), ("32004L0038", ("10",))]


def test_all_articles_of_a_list():
    assert pairs("iz prvega odstavka 13. člena, 14. člena in 5.a člena Uredbe 715/2009/ES") == [
        ("32009R0715", ("13", "14", "5a"))]
    assert pairs("za 3. do 6. člen Uredbe 438/2016/EU") == [("32016R0438", ("3", "4", "5", "6"))]
    assert pairs("prenos 19., 19a., 20. in prvega odstavka 29d. člena Direktive 2013/34/EU") == [
        ("32013L0034", ("19", "19a", "20", "29d"))]
    assert pairs("v skladu s členom 8(2) in (6) Uredbe (EU) št. 1227/2011") == [("32011R1227", ("8",))]


def test_an_article_of_this_act_is_not_the_eu_acts():
    assert pairs("iz 35. člena tega zakona se uporablja Uredba (EU) 2016/679") == [("32016R0679", ())]


FULL = ("Direktive (EU) 2015/849 Evropskega parlamenta in Sveta z dne 20. maja 2015 o preprečevanju pranja denarja "
        "in razveljavitvi Direktive 2005/60/ES (UL L št. 141 z dne 5. 6. 2015, str. 73), zadnjič spremenjene z Direktivo "
        "(EU) 2024/1640 z dne 31. maja 2024 (UL L št. 2024/1640 z dne 19. 6. 2024), "
        "(v nadaljnjem besedilu: Direktiva 2015/849/EU)")


def test_roles_and_dates():
    found, left = cites("na podlagi 9. člena " + FULL)
    assert [(c.celex, c.role, c.date) for c in found] == [
        ("32015L0849", "cite", "2015-05-20"), ("32005L0060", "inTitle", None),
        ("32024L1640", "amendTail", "2024-05-31"), ("32015L0849", "shortDef", None)]
    assert not left


def test_transposition_is_by_this_act():
    (c,), _ = cites("S tem zakonom se v slovenski pravni red prenaša Direktiva (EU) 2016/943.")
    assert c.role == "transposed"
    (c,), _ = cites("po predpisu države članice, sprejetem za prenos Direktive 2013/34/EU")
    assert c.role == "cite"


def test_short_name_of_the_same_act():
    found, _ = cites("Uredba (EU) 2016/679 z dne 27. aprila 2016 (v nadaljnjem besedilu: Splošna uredba) velja.",
                     "Ocena po 35. členu Splošne uredbe.")
    assert (found[-1].celex, found[-1].arts, found[-1].via) == ("32016R0679", ("35",), "name")


def test_a_back_reference_needs_one_candidate():
    found, left = cites("Po Uredbi 2016/679/EU in 6. členu navedene uredbe.")
    assert (found[-1].celex, found[-1].arts, found[-1].via) == ("32016R0679", ("6",), "backref") and not left
    found, left = cites("Po Uredbi 2016/679/EU in Uredbi 575/2013/EU ter 6. členu navedene uredbe.")
    assert len(found) == 2 and len(left) == 1


def test_never_guessed():
    found, left = cites("kot jo predvideva Priporočilo Sveta z dne 5. aprila 2022 o povezavah")
    assert not found and "date" in left[0].reason


def test_decrees_of_the_government_are_not_eu_acts():
    assert pairs("Uredba o enotni metodologiji (Uradni list RS, št. 14/10 in 27/16)") == []


def test_saved_samples_still_hold():
    """The two samples read by hand: every citation and role, all but one of the cited articles."""
    for result in score().values():
        for name in ("citations", "with role"):
            assert result[name]["recall"] == result[name]["precision"] == 1.0
        assert result["cited articles"]["precision"] == 1.0
        assert result["cited articles"]["read"] - result["cited articles"]["right"] <= 1
