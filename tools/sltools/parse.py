"""Parse the PIS JSON of an act into an article tree."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from sltools.normalize import normalize

# "94. člen", "217.č člen", "70.da člen" (ZGD-1), optionally followed by "(title)" or a status
_HEADER = re.compile(r"^(\d+)\.(?:([a-zčšž]{1,2})\.?)?\s*člen\b\s*(.*)$")
# status markers that stand where a title would be
_STATUS_MARKS = {
    "(prenehal veljati)": "repealed",  # repealed by a later act
    "(črtan)": "struck",  # struck by an amending act
    "(razveljavljen)": "annulled",  # annulled (Ustavno sodišče)
}
_ITEM_KINDS = ("alinea_za_odstavkom", "alinea", "stevilcna_tocka", "crkovna_tocka")
_PARA_NUM = re.compile(r"^\((\d+)\)\s*")


@dataclass
class Paragraph:
    num: int | None
    text: str
    items: list[str] = field(default_factory=list)
    trailing: list[str] = field(default_factory=list)


@dataclass
class Article:
    id: str
    title: str
    status: Literal["in_force", "repealed", "struck", "annulled"]
    chapter: str
    paragraphs: list[Paragraph] = field(default_factory=list)


def load_elements(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["data"]


def _is_paren(text: str) -> bool:
    return text.startswith("(") and text.endswith(")")


def parse_act(elements: list[dict]) -> list[Article]:
    """Articles in document order.

    Title placement differs between acts: on the header line ("14. člen (…)"), in the next
    element (kind `clen`, `del` or `napaka`, in parentheses), or, in OZ, in a `clen`
    element without parentheses before the header. A status marker ("(prenehal veljati)",
    "(črtan)", "(razveljavljen)") in any title position sets the status. Inside »…« (an
    article quoting new wording for another act) every element is kept as text of the
    current paragraph, so a quoted "177.a člen" is not taken for an article.
    """
    articles: list[Article] = []
    chapter = ""
    cur: Article | None = None
    para: Paragraph | None = None
    expect_title = False
    pending_title = ""  # OZ: unbracketed title before the article header

    def current_para() -> Paragraph:
        # implicit paragraph for items / trailing text with no odstavek yet
        nonlocal para
        if para is None:
            para = Paragraph(None, "")
            cur.paragraphs.append(para)
        return para

    def set_title(a: Article, text: str, inline: bool = False) -> None:
        # a marker on its own line is also kept as the title (ZDR-1 Art. 181: "(črtan)"),
        # unless the article already has one (OZ Art. 184); a marker on the header line
        # is not (ZDR-1 Arts. 218–223)
        if text in _STATUS_MARKS:
            a.status = _STATUS_MARKS[text]
            if inline or a.title:
                return
        a.title = text

    depth = 0  # nesting depth of »…«: quoted text is kept as text, never a new article
    for el in elements:
        kind = el["struktura"]
        text = normalize(el["vsebina"])
        was_quoted = depth > 0
        for ch in text:  # quotes nest: »… »upravni spor« …«
            if ch == "»":
                depth += 1
            elif ch == "«":
                depth = max(0, depth - 1)
        opens_quote = "»" in text and kind not in ("odstavek", "napaka", "tabela", *_ITEM_KINDS)
        if cur is not None and (was_quoted or opens_quote):
            if text:
                expect_title = False
                current_para().trailing.append(text)
            continue
        if kind == "poglavje":
            chapter = text
        elif kind == "clen":
            m = _HEADER.match(text)
            if m:
                art_id = m.group(1) + (f".{m.group(2)}" if m.group(2) else "")
                cur = Article(art_id, "", "in_force", chapter)
                articles.append(cur)
                para = None
                rest = m.group(3)
                if rest:
                    set_title(cur, rest, inline=True)
                    expect_title = False
                else:
                    expect_title = True
                if pending_title and not cur.title:
                    cur.title = pending_title
                pending_title = ""
            elif not _is_paren(text):
                pending_title = text
                expect_title = False
            elif cur is not None and expect_title:
                set_title(cur, text)
                expect_title = False
        elif cur is None:
            continue
        elif kind in ("del", "napaka") and expect_title and _is_paren(text):
            set_title(cur, text)
            expect_title = False
        elif kind == "odstavek":
            expect_title = False
            m = _PARA_NUM.match(text)
            num = int(m.group(1)) if m else None
            para = Paragraph(num, text[m.end():] if m else text)
            cur.paragraphs.append(para)
        elif kind in _ITEM_KINDS:
            expect_title = False
            current_para().items.append(text)
        elif kind in ("napaka", "tabela") and text:
            expect_title = False
            current_para().trailing.append(text)
    return articles
