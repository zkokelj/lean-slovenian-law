"""Formex parser, pinned EU sources and the Slovenian/English comparison."""
import hashlib
import io
import json
import zipfile

import pytest

from sltools.formex import load_dir, parse_files, parse_xml, read_zip, show_path
from sltools.formex_check import compare, lean_eu_law, number_tokens, structure
from sltools.formex_fetch import ACTS_DIR, oj_citation
from sltools.formex_lean import ACTS

DIR = ACTS_DIR / "32019L1152"


def act(body: str) -> dict[str, bytes]:
    return {"a.xml": f"<ACT><TITLE><TI><P>T</P></TI></TITLE><ENACTING.TERMS>{body}</ENACTING.TERMS></ACT>".encode()}


def article(body: str) -> str:
    return f"<ARTICLE><TI.ART>Člen 1</TI.ART>{body}</ARTICLE>"


def item(label: str, rest: str) -> str:
    return f"<ITEM><NP><NO.P>{label}</NO.P>{rest}</NP></ITEM>"


def paths(files: dict[str, bytes]) -> list[str]:
    return [show_path(a.id, addr) for a in parse_files(files).articles for _, addr, _ in a.walk()]


def test_doctype_is_refused():
    with pytest.raises(ValueError, match="DOCTYPE"):
        parse_xml(b'<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>')


@pytest.mark.parametrize("name", ["../a.xml", "/a.xml", "d/a.xml", "a.sh", "..xml", "d\\a.xml"])
def test_zip_member_names_are_checked(name):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, "<a/>")
    with pytest.raises(ValueError, match="zip member"):
        read_zip(buf.getvalue())


@pytest.mark.parametrize("spec", ACTS, ids=lambda s: s.celex)
def test_pinned_files_match_source_json(spec):
    source = json.loads((spec.folder / "source.json").read_text(encoding="utf-8"))
    for lang, info in source["languages"].items():
        files = {f.name: f.read_bytes() for f in (spec.folder / lang).iterdir()}
        assert {n: hashlib.sha256(b).hexdigest() for n, b in files.items()} == info["sha256"]
        assert oj_citation(files, lang) == info["oj"]


def test_directive_structure():
    d = load_dir(DIR / "sl")
    assert [a.id for a in d.articles] == [str(n) for n in range(1, 27)]
    kinds = [u.kind for a in d.articles for _, _, u in a.walk()]
    assert {k: kinds.count(k) for k in set(kinds)} == {"par": 47, "point": 37, "sub": 4}
    assert [n for n, _ in d.recitals] == [str(n) for n in range(1, 53)]
    assert [x.label for x in d.divisions] == [f"POGLAVJE {r}" for r in ("I", "II", "III", "IV", "V")]
    assert (len(d.annexes), d.notes, d.quoted) == (0, 15, 0)
    art4 = {show_path("4", addr): u for _, addr, u in d.articles[3].walk()}
    assert art4["4(2)(c)"].texts == ["bodisi:"]
    assert art4["4(2)(c)(ii)"].texts == ["kratko določitev ali opis dela;"]
    assert art4["4(2)(i)"].texts[0].startswith("trajanje plačanega dopusta")


@pytest.mark.parametrize("spec", ACTS, ids=lambda s: s.celex)
def test_slovenian_and_english_agree(spec):
    sl, en = load_dir(spec.folder / "sl"), load_dir(spec.folder / "en")
    assert compare(structure(sl), structure(en)) == []
    assert compare(number_tokens(sl), number_tokens(en)) == []


def test_repeated_label_keeps_both_points():
    files = act(article("<PARAG><NO.PARAG>1.</NO.PARAG><ALINEA><P>V:</P><LIST>"
                        + item("(c)", "<TXT>x</TXT>") + item("(c)", "<TXT>y</TXT>") + "</LIST></ALINEA></PARAG>"))
    units = list(parse_files(files).articles[0].walk())
    assert [(pos, addr[-1]) for pos, addr, _ in units[1:]] == [((1, 1), ("point", "c")), ((1, 2), ("point", "c"))]


def test_text_after_a_list_stays_with_its_unit():
    files = act(article("<ALINEA><P>prej</P><LIST>" + item("—", "<TXT>x<NOTE><P>opomba</P></NOTE></TXT>")
                        + "</LIST><P>potem</P></ALINEA>"))
    a = parse_files(files).articles[0]
    assert a.texts == ["prej", "potem"]
    assert paths(files) == ["1[-1]"] and a.children[0].texts == ["x"]


def test_subparagraphs_only_where_there_are_several():
    assert paths(act(article("<ALINEA>a</ALINEA>"))) == []
    assert paths(act(article("<ALINEA>a</ALINEA><ALINEA>b</ALINEA>"))) == ["1[1]", "1[2]"]


def test_quoted_wording_of_another_act_is_left_out():
    d = parse_files(act(article("<ALINEA><P>nadomesti se:</P><QUOT.S><ARTICLE><TI.ART>Člen 9</TI.ART></ARTICLE>"
                                "</QUOT.S></ALINEA>")))
    assert ([a.id for a in d.articles], d.quoted) == (["1"], 1)


def test_unknown_element_is_an_error():
    with pytest.raises(ValueError, match="TBL"):
        parse_files(act(article("<ALINEA><TBL/></ALINEA>")))


def test_compare_reports_a_different_label():
    def one(label: str):
        return structure(parse_files(act(article(f"<ALINEA><P>V</P><LIST>{item(label, '<TXT>x</TXT>')}</LIST></ALINEA>"))))
    assert [k for k, _, _ in compare(one("(c)"), one("(d)"))] == ["art. 1"]


def test_lean_eu_law_is_read_as_text(tmp_path):
    for sub, text in (("S/y/P0.lean", 'noncomputable def «x».a0 : Art := ⟨"1", .inForce, [("p-1", .inForce), '
                                      '("p-1/pt-a", .inForce)]⟩\n'),
                      ("R/R0.lean", '  ⟨⟨EuLaw.S.y.cat, 8, "x", some 0, "1", "p-1", some 0⟩, '
                                    '⟨EuLaw.S.y.cat, 8, "x", some 3, "4", "", none⟩⟩,\n')):
        f = tmp_path / "EuLaw" / sub
        f.parent.mkdir(parents=True)
        f.write_text(text, encoding="utf-8")
    assert lean_eu_law(tmp_path, "x") == ({"1": ["p-1", "p-1/pt-a"]}, {("1", "p-1", "4")})
