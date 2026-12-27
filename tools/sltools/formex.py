"""Parse Formex 4 (the XML the EU Publications Office publishes) into a tree.

An act has divisions (chapters, sections), articles, recitals and annexes. An article holds
nested units, each with its position among its siblings and its printed label, because labels
can repeat (the Slovenian GDPR prints "(c)" twice in Art. 14(2)):
- paragraph: a numbered `PARAG` ("1.");
- subparagraph: an unnumbered `ALINEA`, only where its parent has several;
- point: a labelled list `ITEM` ("(a)", "(ii)"), nested to any depth;
- indent: a list item without a label, or with a dash.

Not in the tree: footnotes (counted) and `QUOT.S`, new wording for another act (counted).
An element this module does not know raises an error instead of losing text.
"""
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from xml.parsers import expat

MAX_XML = 50_000_000  # bytes per file
_MEMBER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\-]*\.xml")

# One step of an address: ("par", 2, "") for "2.", ("sub", 1), ("point", "a"), ("indent", 1)
Step = tuple
Path_ = tuple[Step, ...]


@dataclass
class Unit:
    """An article ("article"), or a unit in it ("par", "sub", "point", "indent")."""
    kind: str
    printed: str  # the label as printed: "Člen 4", "2.", "(a)"; "" if none
    step: Step | None  # None for an article
    texts: list[str] = field(default_factory=list)  # text before, between and after nested lists
    children: list["Unit"] = field(default_factory=list)


@dataclass
class EuArticle(Unit):
    id: str = ""
    title: str = ""

    def walk(self) -> Iterator[tuple[tuple[int, ...], Path_, Unit]]:
        """Every unit below the article in document order: position, address, unit."""
        def go(u: Unit, pos: tuple[int, ...], addr: Path_):
            for i, c in enumerate(u.children, 1):
                yield pos + (i,), addr + (c.step,), c
                yield from go(c, pos + (i,), addr + (c.step,))
        return go(self, (), ())


@dataclass
class Division:
    level: int  # 1 for a chapter, 2 for a section in it, ...
    label: str
    title: str
    articles: list[str] = field(default_factory=list)  # also those in nested divisions


@dataclass
class EuDoc:
    title: str
    citations: list[str]  # "ob upoštevanju ..."
    recitals: list[tuple[str, str]]  # printed number without brackets, text
    divisions: list[Division]
    articles: list[EuArticle]
    annexes: list[tuple[str, str]]  # label, title
    notes: int = 0  # footnotes left out
    quoted: int = 0  # QUOT.S blocks left out


def parse_xml(data: bytes) -> ET.Element:
    """Parse XML that must not have a DOCTYPE, so no entity or DTD is ever declared or loaded."""
    if len(data) > MAX_XML:
        raise ValueError(f"XML larger than {MAX_XML} bytes")

    def refuse(*_):
        raise ValueError("XML with a DOCTYPE is refused")

    p = expat.ParserCreate()
    p.StartDoctypeDeclHandler = refuse
    p.Parse(data, True)
    return ET.fromstring(data)


def read_zip(data: bytes) -> dict[str, bytes]:
    """The XML files of a Cellar zip, by name. Plain file names only: no folders, no "..", no links."""
    out: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for i in z.infolist():
            is_link = (i.external_attr >> 16) & 0o170000 == 0o120000
            if not _MEMBER.fullmatch(i.filename) or is_link or i.filename in out:
                raise ValueError(f"unexpected zip member {i.filename!r}")
            if i.file_size > MAX_XML:
                raise ValueError(f"zip member too large: {i.filename!r}")
            out[i.filename] = z.read(i)
    return out


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


_BLOCK = {"P", "NP", "TXT", "ALINEA", "GR.SEQ"}
_INLINE = {"HT", "DATE", "FT", "REF.DOC", "REF.DOC.OJ", "IE", "KEYWORD"}


class _Parser:
    def __init__(self) -> None:
        self.notes = 0
        self.quoted = 0

    def inline(self, el: ET.Element) -> str:
        """Text of an element without footnotes and quoted wording of other acts."""
        out = [el.text or ""]
        for c in el:
            if c.tag == "NOTE":
                self.notes += 1
            elif c.tag in ("QUOT.START", "QUOT.END"):
                out.append(chr(int(c.get("CODE", "22"), 16)))
            elif c.tag in _INLINE or c.tag == "P":
                out.append(self.inline(c) + (" " if c.tag == "P" else ""))
            else:
                raise ValueError(f"unexpected <{c.tag}> in <{el.tag}>")
            out.append(c.tail or "")
        return "".join(out)

    def fill(self, el: ET.Element, unit: Unit) -> None:
        """Add the text and lists of a block element to `unit`."""
        buf = [el.text or ""]

        def flush() -> None:
            if t := _clean("".join(buf)):
                unit.texts.append(t)
            buf.clear()

        for c in el:
            if c.tag == "NO.P":
                pass  # the label, read by `item`
            elif c.tag == "LIST":
                flush()
                for it in c:
                    self.item(it, unit)
            elif c.tag == "QUOT.S":
                flush()
                self.quoted += 1
            elif c.tag in _BLOCK:
                flush()
                self.fill(c, unit)
            else:
                wrap = ET.Element("P")
                wrap.append(c)
                buf.append(self.inline(wrap))  # with the tail of `c`
                continue
            buf.append(c.tail or "")
        flush()

    def item(self, el: ET.Element, parent: Unit) -> None:
        if el.tag != "ITEM":
            raise ValueError(f"unexpected <{el.tag}> in <LIST>")
        no = el.find("./NP/NO.P")
        printed = _clean(self.inline(no)) if no is not None else ""
        label = printed.strip("().")
        if re.fullmatch(r"\w+", label):
            u = Unit("point", printed, ("point", label))
        else:
            n = 1 + sum(c.kind == "indent" for c in parent.children)
            u = Unit("indent", printed, ("indent", n))
        parent.children.append(u)
        self.fill(el, u)

    def alineas(self, els: list[ET.Element], unit: Unit) -> None:
        """One `ALINEA` is the text of `unit` itself; several are its subparagraphs."""
        if len(els) == 1 and not unit.children:
            self.fill(els[0], unit)
            return
        for n, a in enumerate(els, 1):
            s = Unit("sub", "", ("sub", n))
            unit.children.append(s)
            self.fill(a, s)

    def article(self, el: ET.Element) -> EuArticle:
        printed = _clean(self.inline(el.find("TI.ART")))
        m = re.fullmatch(r"\w+ (\d+)\s?([a-z]*)", printed)
        if not m:
            raise ValueError(f"article heading {printed!r}")
        title = el.find("STI.ART")
        art = EuArticle("article", printed, None, id=m.group(1) + m.group(2),
                        title=_clean(self.inline(title)) if title is not None else "")
        for c in el.findall("PARAG"):
            no = _clean(self.inline(c.find("NO.PARAG")))
            n = re.fullmatch(r"\(?(\d+)([a-z]*)[.)]?", no)
            if not n:
                raise ValueError(f"paragraph number {no!r} in {printed}")
            u = Unit("par", no, ("par", int(n.group(1)), n.group(2)))
            art.children.append(u)
            self._only(c, {"NO.PARAG", "ALINEA"})
            self.alineas(c.findall("ALINEA"), u)
        self._only(el, {"TI.ART", "STI.ART", "PARAG", "ALINEA"})
        if direct := el.findall("ALINEA"):
            if art.children:
                raise ValueError(f"{printed}: numbered and unnumbered paragraphs mixed")
            self.alineas(direct, art)
        return art

    @staticmethod
    def _only(el: ET.Element, tags: set[str]) -> None:
        for c in el:
            if c.tag not in tags:
                raise ValueError(f"unexpected <{c.tag}> in <{el.tag}>")

    def heading(self, el: ET.Element) -> tuple[str, str]:
        t = el.find("TITLE")
        parts = [t.find(x) if t is not None else None for x in ("TI", "STI")]
        label, title = (_clean(self.inline(p)) if p is not None else "" for p in parts)
        return label, title


def parse_files(files: dict[str, bytes]) -> EuDoc:
    """The act in the XML files of one Cellar zip: the main text and its annexes, in file order."""
    p = _Parser()
    main, annexes = None, []
    for name in sorted(files):
        root = parse_xml(files[name])
        if root.tag in ("ACT", "CONS.ACT"):
            if main is not None:
                raise ValueError("more than one main text")
            main = root
        elif root.tag == "ANNEX":
            annexes.append(p.heading(root))
        elif root.tag not in ("DOC", "PUBLICATION"):  # metadata and table of contents
            raise ValueError(f"unexpected document <{root.tag}> in {name}")
    if main is None:
        raise ValueError("no main text")

    ti = main.find("TITLE/TI") if main.find("TITLE/TI") is not None else main.find("CONS.DOC/TITLE/TI")
    doc = EuDoc(_clean(p.inline(ti)), [], [], [], [], annexes)
    doc.annexes += [p.heading(x) for x in main.iterfind(".//CONS.ANNEX")]  # consolidated texts
    p.notes = 0  # footnotes of titles are not counted
    doc.citations = [_clean(p.inline(v)) for v in main.iterfind(".//PREAMBLE/GR.VISA/VISA")]
    for c in main.iterfind(".//PREAMBLE/GR.CONSID/CONSID"):
        doc.recitals.append((_clean(p.inline(c.find("NP/NO.P"))).strip("()"), _clean(p.inline(c.find("NP/TXT")))))

    def division(el: ET.Element, open_: list[Division]) -> None:
        for c in el:
            if c.tag == "DIVISION":
                label, title = p.heading(c)
                d = Division(len(open_) + 1, label, title)
                doc.divisions.append(d)
                division(c, open_ + [d])
            elif c.tag == "ARTICLE":
                a = p.article(c)
                doc.articles.append(a)
                for d in open_:
                    d.articles.append(a.id)
            elif c.tag != "TITLE":
                raise ValueError(f"unexpected <{c.tag}> in <{el.tag}>")

    division(main.find(".//ENACTING.TERMS"), [])
    doc.notes, doc.quoted = p.notes, p.quoted
    return doc


def load_dir(folder: Path) -> EuDoc:
    return parse_files({f.name: f.read_bytes() for f in sorted(folder.glob("*.xml"))})


def show_path(art: str, path: Path_) -> str:
    """"4(2)(m)(ii)"; a subparagraph is written "[2]" and an indent "[-1]"."""
    out = art
    for s in path:
        out += {"par": lambda: f"({s[1]}{s[2]})", "sub": lambda: f"[{s[1]}]",
                "point": lambda: f"({s[1]})", "indent": lambda: f"[-{s[1]}]"}[s[0]]()
    return out
