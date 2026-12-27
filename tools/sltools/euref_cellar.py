"""Snapshot of the cited EU acts from Cellar, the EU Publications Office's open database.

    uv run python -m sltools.euref_cellar status     # status, date, title, repealing acts
    uv run python -m sltools.euref_cellar articles   # article lists of the acts cited by article

Needs the network; nothing else in the project does. Raw responses go to an untracked cache
(`data/pis/eu-cellar/`, reused when present); the tracked result is small:

- `data/eu/refs/acts.jsonl`: one line per cited act that Cellar has;
- `data/eu/refs/articles.jsonl`: the articles of an act, from Slovenian Formex;
- `data/eu/refs/snapshot.json`: snapshot date, the ids asked for and the ids Cellar does not have;
- `data/eu/refs/SHA256SUMS`: sha256 of every raw response.

Source: Cellar, © European Union; reuse under Commission Decision 2011/833/EU.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "eu" / "refs"
CACHE = ROOT / "data" / "pis" / "eu-cellar"
ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"
RESOURCE = "http://publications.europa.eu/resource/celex/"
AGENT = "eu-reference-check/1.0"
BATCH = 150  # 400 ids in one query got HTTP 403
PAUSE = 1.5  # seconds between requests

PREFIXES = ("PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> "
            "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> ")
SLV = "<http://publications.europa.eu/resource/authority/language/SLV>"
QUERIES = {
    "status": "SELECT DISTINCT ?c ?f ?d WHERE { VALUES ?c {%s} ?w cdm:resource_legal_id_celex ?c . "
              "OPTIONAL {?w cdm:resource_legal_in-force ?f} OPTIONAL {?w cdm:work_date_document ?d} } ORDER BY ?c ?f ?d",
    "repeals": "SELECT DISTINCT ?c ?r ?how WHERE { VALUES ?c {%s} ?w cdm:resource_legal_id_celex ?c . "
               "{ ?x cdm:resource_legal_repeals_resource_legal ?w . BIND(\"explicit\" AS ?how) } UNION "
               "{ ?x cdm:resource_legal_implicitly_repeals_resource_legal ?w . BIND(\"implicit\" AS ?how) } "
               "?x cdm:resource_legal_id_celex ?r } ORDER BY ?c ?r ?how",
    "titles": "SELECT DISTINCT ?c ?t WHERE { VALUES ?c {%s} ?w cdm:resource_legal_id_celex ?c . "
              f"?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language {SLV} ; "
              "cdm:expression_title ?t } ORDER BY ?c ?t",
    "formats": "SELECT DISTINCT ?c ?m WHERE { VALUES ?c {%s} ?w cdm:resource_legal_id_celex ?c . "
               f"?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language {SLV} . "
               "?x cdm:manifestation_manifests_expression ?e ; cdm:manifestation_type ?m } ORDER BY ?c ?m",
    "versions": "SELECT DISTINCT ?c ?v WHERE { VALUES ?c {%s} ?w cdm:resource_legal_id_celex ?c . "
                "?x cdm:act_consolidated_consolidates_resource_legal ?w ; cdm:resource_legal_id_celex ?v } ORDER BY ?c ?v",
}


class Cellar:
    """Fetches with a pause between requests; every response is kept in the cache."""

    def __init__(self, cache: Path = CACHE):
        self.cache = cache
        self.last = 0.0

    def _get(self, name: str, req: urllib.request.Request) -> bytes | None:
        path = self.cache / name
        if path.exists():
            return path.read_bytes() or None
        time.sleep(max(0.0, PAUSE - (time.monotonic() - self.last)))
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    body = r.read()
                break
            except urllib.error.HTTPError as e:
                if e.code not in (404, 406):
                    raise
                body = b""  # no such document in this language and format
                break
            except OSError:  # connection reset, timeout
                if attempt == 3:
                    raise
                time.sleep(30 * (attempt + 1))
        self.last = time.monotonic()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return body or None

    def query(self, kind: str, ids: list[str]) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for i in range(0, len(ids), BATCH):
            part = ids[i:i + BATCH]
            q = PREFIXES + QUERIES[kind] % " ".join(f'"{c}"^^xsd:string' for c in part)
            tag = hashlib.sha256(q.encode()).hexdigest()[:12]
            body = self._get(f"{kind}/{tag}.csv", urllib.request.Request(
                ENDPOINT, data=urllib.parse.urlencode({"query": q}).encode(),
                headers={"Accept": "text/csv", "User-Agent": AGENT}))
            rows += csv.DictReader(io.StringIO((body or b"").decode("utf-8")))
        return rows

    def formex(self, celex: str) -> bytes | None:
        return self._get(f"fmx4/{celex}.zip", urllib.request.Request(RESOURCE + celex, headers={
            "Accept": "application/zip;mtype=fmx4", "Accept-Language": "slv", "User-Agent": AGENT}))


_ART_TITLE = re.compile(r"^\W*[Čč]len\s+(\d+)\s*([a-z]{0,2})\b", re.I)


def formex_articles(data: bytes) -> list[str]:
    """Article ids ("6", "10a") of the act in a Formex zip, in document order. Articles quoted as
    new wording for another act, and those of annexed documents, are not the act's own."""
    out: list[str] = []

    def walk(el: ET.Element) -> None:
        for ch in el:
            if ch.tag.startswith("QUOT") or ch.tag in ("ANNEX", "CONS.ANNEX"):
                continue
            if ch.tag == "ARTICLE":
                ti = ch.find("TI.ART")
                text = "".join(ti.itertext()).replace("\xa0", " ") if ti is not None else ""
                m = _ART_TITLE.match(text)
                if m:
                    out.append(m.group(1) + m.group(2).lower())
                elif re.match(r"\W*edini\s+člen", text, re.I):
                    out.append("1")
            walk(ch)

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in sorted(z.namelist()):
            if not name.lower().endswith(".xml") or name.lower().endswith(".doc.xml"):
                continue
            root = ET.fromstring(z.read(name))
            if root.tag in ("ACT", "CONS.ACT", "CONS.DOC"):
                walk(root)
    return list(dict.fromkeys(out))


def kind_of(celex: str) -> str:
    return {"R": "regulation", "L": "directive", "D": "decision", "F": "frameworkDecision",
            "H": "recommendation", "E": "cfsp"}.get(celex[5], "other")


def fetch_status(cited: list[str], net: Cellar, today: str) -> None:
    acts: dict[str, dict] = {}

    def add(rows: list[dict[str, str]]) -> None:
        for r in rows:
            a = acts.setdefault(r["c"], {"celex": r["c"], "kind": kind_of(r["c"]), "title_sl": "", "dates": [],
                                         "in_force": None, "repealed_by": []})
            if r["f"] != "":
                a["in_force"] = r["f"] in ("1", "true")
            if r["d"] and r["d"][:10] not in a["dates"]:
                a["dates"].append(r["d"][:10])

    add(net.query("status", cited))
    # numbers Cellar lacks: is there an act of another kind with that number? Decisions of the Member
    # States' representatives ("Sklep 96/409/SZVP") are in CELEX sector 4, not 3.
    absent = [c for c in cited if c not in acts]
    variants = {f"{sector}{c[1:5]}{letter}{c[6:]}": c for c in absent for sector in "34" for letter in "LRDFHEX"}
    other: dict[str, list[str]] = {}
    for r in net.query("status", sorted(variants)):
        if r["c"] not in other.setdefault(variants[r["c"]], []):
            other[variants[r["c"]]].append(r["c"])
    sector4 = {c: "4" + c[1:] for c, v in sorted(other.items()) if "4" + c[1:] in v}
    add(net.query("status", sorted(sector4.values())))
    found = sorted(acts)
    for r in net.query("titles", found):
        a = acts[r["c"]]
        a["title_sl"] = a["title_sl"] or " ".join(r["t"].replace("\xa0", " ").split())
    for r in net.query("repeals", found):
        a = acts[r["c"]]
        if r["r"] not in a["repealed_by"] and r["r"][0] == "3":
            a["repealed_by"].append(r["r"])
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "acts.jsonl").write_text(
        "".join(json.dumps(acts[c], ensure_ascii=False) + "\n" for c in found), encoding="utf-8")
    (DATA / "snapshot.json").write_text(json.dumps(
        {"source": ENDPOINT, "date": today, "asked": len(cited), "found": len(found),
         "sector4": sector4,
         "not_in_cellar": [c for c in absent if c not in sector4],
         "same_number_other_kind": {c: v for c, v in sorted(other.items()) if c not in sector4}}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(cited)} ids asked, {len(found)} acts found")


def fetch_articles(wanted: dict[str, set[str]], net: Cellar) -> None:
    """The article list of each act in `wanted` (CELEX → articles cited): the original act; when a
    cited article is not in it or it has no Slovenian Formex, also its consolidated versions, newest
    first and those of a coming date included (enacted, not yet applied), until every cited article is found. The list is their union, so an article
    counts as missing only when no version read has it."""
    ids = sorted(wanted)
    fmx = {r["c"] for r in net.query("formats", ids) if r["m"].startswith("fmx4")}
    lines = []
    versions: dict[str, list[str]] = {}
    lists: dict[str, tuple[list[str], list[dict]]] = {}

    def read(base: str, celex: str) -> None:
        body = net.formex(celex)
        if not body:
            return
        try:
            arts = formex_articles(body)
        except (zipfile.BadZipFile, ET.ParseError) as e:
            print(f"  {celex}: {e}")
            return
        if arts:
            have, src = lists.setdefault(base, ([], []))
            have += [a for a in arts if a not in have]
            src.append({"celex": celex, "articles": len(arts), "sha256": hashlib.sha256(body).hexdigest()})

    for c in ids:
        if c in fmx:
            read(c, c)
    short = [c for c in ids if c not in lists or wanted[c] - set(lists[c][0])]
    for r in net.query("versions", short):
        # the query also gives consolidations of other acts that mention this one
        if r["v"].startswith("0" + r["c"][1:] + "-"):
            versions.setdefault(r["c"], []).append(r["v"])
    flat = sorted(v for vs in versions.values() for v in vs)
    fmx_v = {r["c"] for r in net.query("formats", flat) if r["m"].startswith("fmx4")}
    for c in short:
        for v in sorted(versions.get(c, []), reverse=True):
            if v not in fmx_v:
                continue
            read(c, v)
            if c in lists and not wanted[c] - set(lists[c][0]):
                break
    for c in ids:
        if c in lists:
            have, src = lists[c]
            unread = [v for v in versions.get(c, []) if v not in fmx_v]
            lines.append(json.dumps({"celex": c, "articles": have, "missing": sorted(wanted[c] - set(have)),
                                     "sources": src, "versions_without_formex": unread}) + "\n")
    (DATA / "articles.jsonl").write_text("".join(lines), encoding="utf-8")
    print(f"{len(ids)} acts cited by article, {len(lines)} with an article list")


def write_sums(cache: Path = CACHE) -> None:
    lines = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(cache).as_posix()}\n"
             for f in sorted(cache.glob("*/*")) if f.stat().st_size]
    (DATA / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")


def main() -> None:
    from sltools.euref_gen import corpus_citations
    ap = argparse.ArgumentParser(description="Fetch the status snapshot and article lists of the cited EU acts.")
    ap.add_argument("what", choices=["status", "articles"])
    a = ap.parse_args()
    found, _ = corpus_citations()
    today = datetime.date.today().isoformat()
    net = Cellar()
    if a.what == "status":
        fetch_status(sorted({r.celex for r in found}), net, today)
    else:
        have = {json.loads(line)["celex"] for line in (DATA / "acts.jsonl").read_text(encoding="utf-8").splitlines()}
        wanted: dict[str, set[str]] = {}
        for r in found:
            if r.arts and r.celex in have:
                wanted.setdefault(r.celex, set()).update(r.arts)
        fetch_articles(wanted, net)
    write_sums()


if __name__ == "__main__":
    main()
