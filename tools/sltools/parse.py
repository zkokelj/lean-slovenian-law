"""Parse the PIS JSON of an act into an article tree."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from sltools.normalize import normalize

_HEADER = re.compile(r"^(\d+)\.(?:([a-zčšž])\.?)?\s*člen")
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
    status: Literal["in_force", "repealed", "struck"]
    chapter: str
    paragraphs: list[Paragraph] = field(default_factory=list)


def load_elements(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["data"]


def parse_act(elements: list[dict]) -> list[Article]:
    articles: list[Article] = []
    chapter = ""
    cur: Article | None = None
    para: Paragraph | None = None
    expect_title = False

    def current_para() -> Paragraph:
        # implicit paragraph for items / trailing text with no odstavek yet
        nonlocal para
        if para is None:
            para = Paragraph(None, "")
            cur.paragraphs.append(para)
        return para

    for el in elements:
        kind = el["struktura"]
        text = normalize(el["vsebina"])
        if kind == "poglavje":
            chapter = text
        elif kind == "clen":
            m = _HEADER.match(text)
            if m:
                art_id = m.group(1) + (f".{m.group(2)}" if m.group(2) else "")
                status = "repealed" if "prenehal veljati" in text else "in_force"
                cur = Article(art_id, "", status, chapter)
                articles.append(cur)
                para = None
                expect_title = True
            elif cur is not None and expect_title:
                cur.title = text
                if text == "(črtan)":  # struck by an amending act
                    cur.status = "struck"
                expect_title = False
        elif cur is None:
            continue
        elif kind == "odstavek":
            expect_title = False
            m = _PARA_NUM.match(text)
            num = int(m.group(1)) if m else None
            para = Paragraph(num, text[m.end():] if m else text)
            cur.paragraphs.append(para)
        elif kind in ("alinea_za_odstavkom", "stevilcna_tocka"):
            expect_title = False
            current_para().items.append(text)
        elif kind == "napaka" and text:
            expect_title = False
            current_para().trailing.append(text)
    return articles
