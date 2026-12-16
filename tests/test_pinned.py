import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SUMS = RAW / "SHA256SUMS"

NPB_FILES = [
    "zdr1_osnovni_11435208.json",
    "zdr1_npb01_11468167.json",
    "zdr1_npb02_10924029.json",
    "zdr1_npb03_19994516.json",
    "zdr1_npb04_5175139.json",
    "zdr1_npb05_9622413.json",
    "zdr1_npb06_10304873.json",
    "zdr1_npb07_10012957.json",
    "zdr1_npb08_9904696.json",
    "zdr1_npb09_5259536.json",
    "zdr1_npb10_9708994.json",
    "zdr1_npb11_9788393.json",
    "zdr1_npb12_19985789.json",
    "zdr1_npb13_9350787.json",
]


def _sums() -> dict[str, str]:
    out = {}
    for line in SUMS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            out[name] = digest
    return out


def test_sha256sums():
    sums = _sums()
    assert sums
    for name, digest in sums.items():
        assert hashlib.sha256((RAW / name).read_bytes()).hexdigest() == digest, name


def test_npb_history_pinned():
    sums = _sums()
    for f in NPB_FILES:
        assert f"npb/{f}" in sums, f
    assert set(p.name for p in (RAW / "npb").glob("*.json")) == set(NPB_FILES)


def test_npb_files_parse():
    for f in NPB_FILES:
        d = json.loads((RAW / "npb" / f).read_text(encoding="utf-8"))
        assert isinstance(d["data"], list) and len(d["data"]) > 1000, f


# Current texts of further acts, saved on 2026-12-11 (see data/README.md).
ACTS = {
    # file: (register file, register title, NPB label)
    "zvpot1_osnovni_10337714.json": ("zvpot1_register.json", "Zakon o varstvu potrošnikov (ZVPot-1)", "Osnovni"),
    "zvpot1_npb01_662020552.json": ("zvpot1_register.json", "Zakon o varstvu potrošnikov (ZVPot-1)", "NPB 1"),
    "zgd1_npb24_603422892.json": ("zgd1_register.json", "Zakon o gospodarskih družbah (ZGD-1)", "NPB 24"),
    "zpp_npb30_161587001.json": ("zpp_register.json", "Zakon o pravdnem postopku (ZPP)", "NPB 30"),
    "oz_npb04_4903572.json": ("oz_register.json", "Obligacijski zakonik (OZ)", "NPB 4"),
}


def test_acts_pinned_and_listed_in_register():
    sums = _sums()
    for f, (reg, title, label) in ACTS.items():
        assert f in sums and reg in sums, f
        r = json.loads((RAW / reg).read_text(encoding="utf-8"))["data"]
        assert r["evidencniPodatki"]["naslov"] == title, reg
        text_id = int(f.rsplit("_", 1)[1].removesuffix(".json"))
        versions = {v["id"]: v["naziv"] for v in r["besedilo"]["npbVerzije"]}
        assert versions.get(text_id) == label, f
        d = json.loads((RAW / f).read_text(encoding="utf-8"))
        assert isinstance(d["data"], list) and len(d["data"]) > 1000, f


def test_corpus_manifest():
    """data/acts.json: each act's text is pinned and is the listed version in its register entry."""
    sums = _sums()
    rows = json.loads((ROOT / "data" / "acts.json").read_text(encoding="utf-8"))
    assert len({r["key"] for r in rows}) == len(rows) == len({r["module"] for r in rows})
    assert len({r["pis_id"] for r in rows}) == len(rows)
    for r in rows:
        assert r["register"] in sums and r["text"] in sums, r["key"]
        reg = json.loads((RAW / r["register"]).read_text(encoding="utf-8"))["data"]
        assert reg["evidencniPodatki"]["naslov"] == r["title"], r["key"]
        versions = {v["id"]: v["naziv"] for v in reg["besedilo"]["npbVerzije"]}
        assert versions.get(r["text_id"]) == r["label"], r["key"]
        assert r["text"].endswith(f"_{r['text_id']}.json"), r["key"]


def test_excluded_acts_stay_out():
    """data/excluded.json: acts left out of the corpus, each with a reason."""
    excluded = json.loads((ROOT / "data" / "excluded.json").read_text(encoding="utf-8"))
    rows = json.loads((ROOT / "data" / "acts.json").read_text(encoding="utf-8"))
    assert all(e["reason"] for e in excluded.values())
    assert not set(excluded) & {r["pis_id"] for r in rows}


def test_valid_until_only_on_acts_no_longer_in_force():
    """Rows with valid_until are the laws PIS lists with a 'velja do' date and no end of use."""
    rows = json.loads((ROOT / "data" / "acts.json").read_text(encoding="utf-8"))
    for r in rows:
        ev = json.loads((ROOT / "data" / "raw" / r["register"]).read_text(encoding="utf-8"))["data"]["evidencniPodatki"]
        assert r.get("valid_until") == ev.get("veljaDo"), r["key"]
        assert ev.get("datumKoncaUporabe") is None, r["key"]
    assert sum("valid_until" in r for r in rows) == 42


def test_ratifications_are_marked():
    rows = json.loads((ROOT / "data" / "acts.json").read_text(encoding="utf-8"))
    rat = [r for r in rows if r.get("ratification")]
    assert len(rat) == 1282 and all("ratifik" in r["title"].lower() or "potrditvi" in r["title"].lower()
                                     or "ratific" in r["title"].lower() for r in rat)
