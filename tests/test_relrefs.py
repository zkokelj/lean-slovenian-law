from sltools.parse import Article, Paragraph
from sltools.relrefs import extract_relative


def art(i, pars, status="in_force"):
    return Article(i, "", status, "", [Paragraph(None, t) for t in pars])


def test_number_of_units():
    act = [art("1", ["a"]), art("2", ["b"]), art("3", ["iz prejšnjih dveh členov", "po prejšnjima odstavkoma"]),
           art("4", ["x", "y", "iz prejšnjih odstavkov in prejšnjega člena"])]
    rs = [(r.citing, r.unit, r.targets) for r in extract_relative(act)]
    assert rs == [("3", "article", ["1", "2"]), ("3", "paragraph", [0]),
                  ("4", "paragraph", [0, 1]), ("4", "article", ["3"])]


def test_problems():
    act = [art("1", ["a"]), art("2", [], status="struck"),
           art("3", ["iz prejšnjega odstavka", "(črtan)", "iz prejšnjega odstavka in prejšnjega člena"])]
    rs = [(r.unit, r.problem.split(":")[0]) for r in extract_relative(act)]
    assert rs == [("paragraph", "no paragraph before"), ("paragraph", "paragraph before not in force"),
                  ("article", "article before not in force")]


def test_lettered_article_cites_the_one_before():
    act = [art("67", ["a"]), art("67.a", ["kot v prejšnjem členu"])]
    assert extract_relative(act)[0].targets == ["67"]


def test_quoted_text_is_not_a_reference():
    act = [art("1", ["a"]), art("2", ["Besedilo »iz prejšnjega člena« se črta."])]
    assert extract_relative(act) == []


def test_unlettered_article_skips_inserted_articles():
    act = [art("10", ["a"]), art("10.a", ["kot v prejšnjem členu"]), art("10.b", ["b"], status="annulled"),
           art("11", ["po prejšnjem členu"])]
    assert [(r.citing, r.targets, r.problem) for r in extract_relative(act)] == [("10.a", ["10"], ""), ("11", ["10"], "")]


def test_article_inserted_before_another_does_not_shift_it():
    act = [art("16.b", ["a"]), art("a16.c", ["po prejšnjem členu"]), art("16.c", ["po prejšnjem členu"]),
           art("17", ["po prejšnjem členu"])]
    assert [(r.citing, r.targets) for r in extract_relative(act)] == [("a16.c", ["16.b"]), ("16.c", ["16.b"]), ("17", [])]
