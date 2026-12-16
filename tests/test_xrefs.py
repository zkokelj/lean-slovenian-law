from sltools.parse import Article, Paragraph
from sltools.xrefs import ActName, extract_xrefs, genitive, own_numbers


def test_genitive():
    assert genitive("Zakon o delovnih razmerjih") == "Zakona o delovnih razmerjih"
    assert genitive("Zakon za uravnoteženje javnih financ") == "Zakona za uravnoteženje javnih financ"
    assert genitive("Obligacijski zakonik") == "Obligacijskega zakonika"
    assert genitive("Gradbeni zakon") == "Gradbenega zakona"
    assert genitive("Zakon o izvršbi in zavarovanju") == "Zakona o izvršbi in zavarovanju"


def test_own_numbers_skip_changes_by_other_acts():
    citat = "Uradni list RS, št. 21/13, 78/13 – popr., 47/15 – ZZSDT, 15/17 – odl. US, 81/19"
    assert own_numbers(citat) == {"21/13", "78/13", "15/17", "81/19"}


ZDR1 = ActName("ZDR1", "ZDR-1", "Zakon o delovnih razmerjih", frozenset({"21/13"}))
KZ1 = ActName("KZ1", "KZ-1", "Kazenski zakonik", frozenset({"50/12"}))
ORDERS = {"ZDR1": [str(i) for i in range(1, 250)], "KZ1": [str(i) for i in range(1, 400)]}


def refs(text: str):
    act = [Article("1", "", "in_force", "", [Paragraph(None, text)])]
    return extract_xrefs("X", act, [ZDR1, KZ1], ORDERS)


def test_title_abbreviation_and_chain():
    found, other = refs("v skladu s prvim odstavkom 14. člena in 20. členom Zakona o delovnih razmerjih "
                        "ter 157. členom KZ-1 in (240. člen kazenskega zakonika)")
    assert [(r.cited_act, r.cited, r.cited_par) for r in found] == [
        ("ZDR1", "14", 1), ("ZDR1", "20", None), ("KZ1", "157", None), ("KZ1", "240", None)]
    assert other == []


def test_amending_act_is_not_the_act():
    found, _ = refs("14. člena ZDR-1A in 15. člena Zakona o spremembah in dopolnitvah Zakona o delovnih razmerjih")
    assert found == []


def test_older_act_with_same_title():
    found, other = refs("97. členom Zakona o delovnih razmerjih (Uradni list RS, št. 42/02, 103/07 in 21/13 – ZDR-1)")
    assert found == [] and [(r.cited_act, r.cited) for r in other] == [("ZDR1", "97")]
    found, _ = refs("97. členom Zakona o delovnih razmerjih (Uradni list RS, št. 21/13 in 78/13 – popr.)")
    assert [(r.cited_act, r.cited) for r in found] == [("ZDR1", "97")]


def test_two_acts_with_the_same_title():
    old = ActName("ZVO1", "ZVO-1", "Zakon o varstvu okolja", frozenset({"41/04", "39/06"}))
    new = ActName("ZVO2", "ZVO-2", "Zakon o varstvu okolja", frozenset({"44/22"}))
    orders = {m: [str(i) for i in range(1, 300)] for m in ("ZVO1", "ZVO2")}

    def xrefs(text):
        act = [Article("1", "", "in_force", "", [Paragraph(None, text)])]
        return extract_xrefs("X", act, [new, old], orders)

    # the citation picks the act, whichever is listed first
    found, _ = xrefs("172. člena Zakona o varstvu okolja (Uradni list RS, št. 39/06 – uradno prečiščeno besedilo)")
    assert [(r.cited_act, r.cited) for r in found] == [("ZVO1", "172")]
    found, _ = xrefs("23. člena Zakona o varstvu okolja (Uradni list RS, št. 44/22)")
    assert [(r.cited_act, r.cited) for r in found] == [("ZVO2", "23")]
    # no citation, or one naming neither: left unresolved as ambiguous
    for text in ("22. člena zakona o varstvu okolja", "22. člena Zakona o varstvu okolja (Uradni list RS, št. 32/93)"):
        found, other = xrefs(text)
        assert found == [] and [r.why for r in other] == ["ambiguous: several acts of the corpus have this title"]
    # the abbreviation is not ambiguous
    found, _ = xrefs("22. člena ZVO-1")
    assert [(r.cited_act, r.cited) for r in found] == [("ZVO1", "22")]


def test_bare_title_goes_to_the_twin_in_force():
    # KZ (1994) is no longer in force but still applied; KZ-1 is in force
    old = ActName("KZ", "KZ", "Kazenski zakonik", frozenset({"63/94"}), in_force=False)
    new = ActName("KZ1", "KZ-1", "Kazenski zakonik", frozenset({"55/08"}))
    orders = {m: [str(i) for i in range(1, 400)] for m in ("KZ", "KZ1")}

    def xrefs(citing, text):
        act = [Article("1", "", "in_force", "", [Paragraph(None, text)])]
        return extract_xrefs(citing, act, [old, new], orders)

    found, _ = xrefs("ZKP", "29. člen kazenskega zakonika")
    assert [(r.cited_act, r.cited) for r in found] == [("KZ1", "29")]
    # a citation still decides
    found, _ = xrefs("ZKP", "29. člen Kazenskega zakonika (Uradni list RS, št. 63/94)")
    assert [(r.cited_act, r.cited) for r in found] == [("KZ", "29")]
    # the citing act has the title too: KZ-1 Art. 377 means the old KZ, so ambiguous
    found, other = xrefs("KZ1", "392. člena Kazenskega zakonika")
    assert found == [] and [r.why for r in other] == ["ambiguous: several acts of the corpus have this title"]


def test_act_without_abbreviation_is_found_by_title():
    decree = ActName("Uredba", "", "Zakon o luki", frozenset())
    act = [Article("1", "", "in_force", "", [Paragraph(None, "po 5. členu Zakona o luki in 3. členu ZL")])]
    found, _ = extract_xrefs("X", act, [decree], {"Uredba": [str(i) for i in range(1, 20)]})
    assert [(r.cited_act, r.cited) for r in found] == [("Uredba", "5")]


def test_constitution_is_found_by_its_genitive():
    urs = ActName("URS", "URS", "Ustava Republike Slovenije", frozenset())
    act = [Article("1", "", "in_force", "", [Paragraph(None, "po drugem odstavku 90. člena Ustave Republike Slovenije")])]
    found, _ = extract_xrefs("X", act, [urs], {"URS": ["89", "90", "91"]})
    assert [(r.cited_act, r.cited, r.cited_par) for r in found] == [("URS", "90", 2)]
