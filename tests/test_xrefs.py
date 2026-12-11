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
