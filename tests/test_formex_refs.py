"""References in the Slovenian text of EU acts, and the generated Lean."""
import re
from collections import Counter

import pytest

from sltools.formex import EuArticle, EuDoc, Unit, load_dir, show_path
from sltools.formex_fetch import ACTS_DIR, ROOT
from sltools.formex_lean import ACTS, outputs, render_facts
from sltools.formex_refs import celex, extract, resolves
from sltools.gen_lean import ZDR1
from sltools.parse import load_elements, parse_act

DIR = ACTS_DIR / "32019L1152"

# Read by hand from the Slovenian text of the enacting terms, before the extractor was run:
# citing unit -> cited units, lists and ranges written out.
HAND_READ = {
    "1(4)": "1(3)", "1(5)[2]": "1(5)", "1(7)": "12 13 15(1)(a)", "1(8)": "4(2)(m) 4(2)(o) 7 9 10 12",
    "4(2)": "4(1)", "4(2)(m)(iii)": "10(3)",
    "4(3)": "4(2)(g) 4(2)(h) 4(2)(i) 4(2)(j) 4(2)(k) 4(2)(l) 4(2)(o)",
    "5(1)": "4(2)(a) 4(2)(b) 4(2)(c) 4(2)(d) 4(2)(e) 4(2)(g) 4(2)(k) 4(2)(l) 4(2)(m) 4(2)",
    "5(2)": "5(1)", "6(1)": "4(2) 7", "6(2)": "6(1) 5(1) 7",
    "7(1)": "5(1)", "7(3)": "7(1)(b) 7(2)(a)", "7(4)": "7(1) 7(2)",
    "10(1)(a)": "4(2)(m)(ii)", "10(1)(b)": "4(2)(m)(iii)", "10(2)": "10(1)", "10(4)": "10",
    "12(1)": "12", "12(2)": "12(1)", "14": "8 9 10 11 12 13",
    "15(1)": "5(1) 6", "15(2)": "15(1)",
    "18(3)": "18(2) 18(1)", "18(4)": "18(3)", "18(5)": "18(3)", "18(6)": "18(3)", "21(2)": "21(1)",
    "22": "5(1) 6 7 8 9 10 11 12 13",
}
HAND_READ_OTHER = Counter({
    ("article", "1(5)[2]", "32008L0104", ""): 1, ("article", "1(8)", "32009L0013", ""): 1,
    ("article", "1(8)", "32017L0159", ""): 1, ("article", "7(2)", "31996L0071", ""): 1,
    ("article", "7(2)(c)", "32014L0067", "5(2)"): 1, ("article", "24", "31991L0533", ""): 1,
})


@pytest.fixture(scope="module")
def doc():
    return load_dir(DIR / "sl")


def test_internal_references_equal_the_hand_reading(doc):
    found = Counter((show_path(r.citing, r.src), show_path(r.cited, r.path)) for r in extract(doc).internal)
    assert found == Counter((a, b) for a, bs in HAND_READ.items() for b in bs.split())
    assert sum(found.values()) == 71


def test_chapters_other_acts_and_what_is_left(doc):
    f = extract(doc)
    assert [(show_path(r.citing, r.src), r.cited) for r in f.chapters] == [("1(6)", "III"), ("1(8)", "II")]
    assert Counter((r.place.kind, show_path(r.place.id, r.place.path), r.celex, show_path(r.article, r.path))
                   for r in f.other if r.place.kind == "article") == HAND_READ_OTHER
    assert Counter(r.place.kind for r in f.other) == {"citation": 3, "recital": 20, "article": 6}
    assert [p.id for p, _ in f.leftover] == ["46", "4"]  # "navedenega člena", "navedene točke"


def test_every_reference_names_one_unit(doc):
    assert {resolves(doc, r) for r in extract(doc).internal} == {1}


def small(text: str, title: str = "") -> EuDoc:
    """Articles 1 to 9, each with paragraphs 1 to 3 with points (a) to (d); `text` stands in 5(2)."""
    arts = []
    for n in range(1, 10):
        a = EuArticle("article", f"Člen {n}", None, id=str(n))
        for k in (1, 2, 3):
            points = [Unit("point", f"({x})", ("point", x)) for x in "abcd"]
            a.children.append(Unit("par", f"{k}.", ("par", k, ""), [text] if (n, k) == (5, 2) else [], points))
        arts.append(a)
    return EuDoc(title, [], [], [], arts, [])


@pytest.mark.parametrize("text, expected", [
    ("iz člena 4(2)", "4(2)"),
    ("točka (b) člena 6(1)", "6(1)(b)"),
    ("člena 6(1)(b)", "6(1)(b)"),
    ("odstavek 1", "5(1)"),
    ("odstavka 1 tega člena", "5(1)"),
    ("odstavkov 1 in 2 člena 7", "7(1) 7(2)"),
    ("členi 4 do 7", "4 5 6 7"),
    ("členov 2, 3 in 4(1) ali (2)", "2 3 4(1) 4(2)"),
    ("točk (a) do (c) člena 6(1)", "6(1)(a) 6(1)(b) 6(1)(c)"),
    ("odstavka 1(a) do (c)", "5(1)(a) 5(1)(b) 5(1)(c)"),
    ("točka (c)", "5(2)(c)"),
    ("prvega pododstavka člena 6(1)", "6(1)[1]"),
    ("točke (a) prvega pododstavka odstavka 3", "5(3)[1](a)"),
    ("tega člena", "5"),
    ("ta odstavek", "5(2)"),
    ("člena 4 te direktive", "4"),
])
def test_forms_of_internal_reference(text, expected):
    f = extract(small(text))
    assert " ".join(show_path(r.cited, r.path) for r in f.internal) == expected
    assert (f.other, f.leftover) == ([], [])


@pytest.mark.parametrize("text, expected", [
    ("člena 5(2) Direktive 2014/67/EU", [("32014L0067", "5(2)")]),
    ("točke (b) člena 6 Uredbe (EU) 2016/679", [("32016R0679", "6(b)")]),
    ("člena 2 v povezavi s členom 3 Uredbe (ES) št. 45/2001", [("32001R0045", "2"), ("32001R0045", "3")]),
    ("direktivi 2009/13/ES in (EU) 2017/159", [("32009L0013", ""), ("32017L0159", "")]),
    ("člena 16 PDEU", [("12016E/TXT", "16")]),
    ("člena 4 navedene direktive", [("", "4")]),
])
def test_references_to_other_acts_are_not_internal(text, expected):
    f = extract(small(text))
    assert f.internal == []
    assert [(r.celex, show_path(r.article, r.path)) for r in f.other] == expected


@pytest.mark.parametrize("key, number, expected", [
    ("Direktiv", "91/533/EGS", "31991L0533"), ("Uredb", "(EU) št. 1024/2012", "32012R1024"),
    ("Uredb", "(EU) 2016/679", "32016R0679"), ("Sklep", "št. 1313/2013/EU", "32013D1313"),
    ("Sklep", "2010/87/EU", "32010D0087"),
])
def test_celex(key, number, expected):
    assert celex(key, number) == expected


def test_missing_and_ambiguous_units_are_listed():
    d = small("točka (d) člena 6(1), člen 12 in člen 7(9)")
    d.articles[5].children[0].children[2].step = ("point", "d")  # (d) twice in 6(1)
    f = extract(d)
    assert [resolves(d, r) for r in f.internal] == [2, 0, 0]
    facts = render_facts(ACTS[0], d, f)
    assert '= [("5", "6", [.par 1, .point "d"]), ("5", "12", []), ("5", "7", [.par 9])] := by' in facts
    assert "theorem refs_exist" not in facts


@pytest.mark.parametrize("spec", ACTS, ids=lambda s: s.celex)
def test_generated_files_are_current(spec):
    for path, text in outputs(spec).items():
        assert path.read_bytes() == text.encode("utf-8"), path.name


def test_quotes_in_the_comparison_table():
    """Each »quote« in the table of docs/eu-directive-2019-1152.md is in the article named before it."""
    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.replace("\xa0", " "))

    eu = {a.id: norm(" ".join([*a.texts, *(t for _, _, u in a.walk() for t in u.texts)]))
          for a in load_dir(DIR / "sl").articles}
    zdr = {a.id: norm(" ".join(t for p in a.paragraphs for t in [p.text, *p.items, *p.trailing]))
           for a in parse_act(load_elements(ZDR1.raw))}
    checked = 0
    for line in (ROOT / "docs" / "eu-directive-2019-1152.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if "»" not in line or len(cells) != 4:
            continue
        for source, cell in ((eu, cells[1]), (zdr, cells[2])):
            art = None
            for m in re.finditer(r"\*\*(\d+(?:\.[a-zč])?)|»([^«]+)«", cell):
                if m[1]:
                    art = m[1]
                    continue
                for part in m[2].split(" … "):
                    assert norm(part) in source[art], (art, part)
                    checked += 1
    assert checked > 30
