"""Fetch an EU act as Formex from Cellar and pin it under data/eu/acts/<CELEX>/.

    uv run python -m sltools.formex_fetch 32019L1152
    uv run python -m sltools.formex_fetch 32019L1152 --from-zip sl=a.zip en=b.zip --retrieved 2026-12-27

One request per language. Cellar builds the zip anew for each request, so the zip's own hash
changes; the XML files in it do not, and those are what is stored and hashed.
"""
import argparse
import datetime
import hashlib
import json
import urllib.request
from pathlib import Path

from sltools.formex import parse_xml, read_zip

ROOT = Path(__file__).resolve().parents[2]
ACTS_DIR = ROOT / "data" / "eu" / "acts"
URL = "http://publications.europa.eu/resource/celex/{celex}"
ACCEPT = "application/zip;mtype=fmx4"
LANGS = {"sl": "slv", "en": "eng"}
_OJ = {"sl": ("UL", "str."), "en": ("OJ", "p.")}


def download(celex: str, lang: str) -> bytes:
    req = urllib.request.Request(URL.format(celex=celex), headers={
        "Accept": ACCEPT, "Accept-Language": LANGS[lang], "User-Agent": "formex-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def oj_citation(files: dict[str, bytes], lang: str) -> str:
    """"UL L 186, 11.7.2019, str. 105" from the metadata file; since October 2023 each act is its
    own issue: "UL L, 2024/1689, 12.7.2024"."""
    for data in files.values():
        root = parse_xml(data)
        if root.tag != "DOC" or root.find("PUBLICATION.REF") is None:
            continue
        pub = root.find("PUBLICATION.REF")
        d = pub.find("DATE").get("ISO")
        date = f"{int(d[6:])}.{int(d[4:6])}.{d[:4]}"
        name, page = _OJ[lang]
        if pub.findtext("NO.OJ"):
            first = root.findtext(".//DOC.MAIN.PUB/PAGE.FIRST")
            return f"{name} {pub.findtext('COLL')} {pub.findtext('NO.OJ')}, {date}, {page} {first}"
        no = root.find("BIB.DOC/NO.DOC")
        return f"{name} {pub.findtext('COLL')}, {no.findtext('YEAR')}/{no.findtext('NO.CURRENT')}, {date}"
    raise ValueError("no Official Journal metadata")


def pin(celex: str, zips: dict[str, bytes], retrieved: str) -> None:
    folder = ACTS_DIR / celex
    out = {"celex": celex, "url": URL.format(celex=celex), "accept": ACCEPT, "languages": {}}
    for lang, data in zips.items():
        files = read_zip(data)
        (folder / lang).mkdir(parents=True, exist_ok=True)
        for name, xml in files.items():
            (folder / lang / name).write_bytes(xml)
        out["languages"][lang] = {
            "accept_language": LANGS[lang], "retrieved": retrieved, "oj": oj_citation(files, lang),
            "sha256": {n: hashlib.sha256(files[n]).hexdigest() for n in sorted(files)}}
        print(f"pinned {celex} {lang}: {', '.join(files)}")
    (folder / "source.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("celex")
    ap.add_argument("--from-zip", nargs="+", metavar="LANG=ZIP", help="use zips already downloaded")
    ap.add_argument("--retrieved", help="date the zips were downloaded")
    a = ap.parse_args()
    if a.from_zip:
        if not a.retrieved:
            ap.error("--from-zip needs --retrieved")
        zips = {k: Path(v).read_bytes() for k, v in (x.split("=", 1) for x in a.from_zip)}
    else:
        zips = {lang: download(a.celex, lang) for lang in LANGS}
    pin(a.celex, zips, a.retrieved or datetime.date.today().isoformat())


if __name__ == "__main__":
    main()
