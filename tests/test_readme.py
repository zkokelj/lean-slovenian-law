"""The numbers in README.md are the ones in the generated graphics and the generated data."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def svg(name):
    return re.findall(r">([^<>]+)</text>", (ROOT / "docs" / "img" / f"{name}-light.svg").read_text(encoding="utf-8"))


def test_badges():
    articles = sum(f.read_text(encoding="utf-8").count("{ id := ") for f in (ROOT / "SlLaw" / "Gen").glob("*/Articles.lean"))
    acts = len(list((ROOT / "SlLaw" / "Gen").glob("*/Articles.lean")))
    assert f"badge/articles-{articles:,}-blue".replace(",", "%2C") in README
    assert f"badge/acts-{acts}-blue" in README
    assert f"{articles:,}" in svg("kpis-en")


def test_alt_texts_give_the_numbers_of_the_graphics():
    for lang, number in (("en", r"\d[\d,]*"), ("sl", r"\d[\d.]*")):
        shown = {t for t in svg(f"kpis-{lang}") if re.fullmatch(number, t)}
        alt = re.search(rf'<img alt="([^"]*)" src="docs/img/kpis-{lang}-light.svg">', README).group(1)
        assert shown and shown == set(re.findall(rf"(?<!\w){number}(?= )", alt)), lang
        total = max(shown & set(re.findall(rf"\*\*({number})\*\*", README)), key=len)  # the references table
        assert f"| **{total}** |" in README


def test_waiting_candidates():
    n = len((ROOT / "data" / "reading" / "refs" / "pending.jsonl").read_text(encoding="utf-8").splitlines())
    assert f"**{n}** more candidates" in README and f"čaka še **{n}** kandidatov" in README
