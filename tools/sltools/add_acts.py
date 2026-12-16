"""Add acts from the local PIS cache (data/pis/, see pisbundle.py) to data/acts.json in batches.

Picks laws in force that are not ratifications, not official consolidated texts (UPB) and not
already in the corpus, largest first. With --no-longer-in-force it picks instead the laws whose
register entry has a "valid until" date (veljaDo) but no end of use: PIS lists them as no longer in
force but still applied (or, for a date ahead, in force until then). Their rows carry valid_until.
With --ratifications it picks the ratification acts in force; only the ratifying act's own
articles are parsed, not the treaty text (sltools.treaty). Their rows carry "ratification": true. Copies each act's register entry and latest text into
data/raw/, adds them to data/raw/SHA256SUMS and appends a row to data/acts.json.

    uv run python -m sltools.add_acts --count 100            # list the batch
    uv run python -m sltools.add_acts --count 100 --write    # pin it
    uv run python -m sltools.add_acts --count 50 --no-longer-in-force
    uv run python -m sltools.add_acts --count 2000 --ratifications
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from sltools.parse import load_elements, parse_act

ROOT = Path(__file__).resolve().parents[2]
PIS = ROOT / "data" / "pis"
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "acts.json"
SUMS = RAW / "SHA256SUMS"
EXCLUDED = ROOT / "data" / "excluded.json"

_RATIFICATION = re.compile(r"ratifikacij|ratificira|potrditvi .*(sporazum|konvencij|pogodb)", re.I)


def ascii_name(abbr: str) -> str:
    """'ZVPot-1' -> 'ZVPot1', 'ZŠtip-1' -> 'ZStip1': letters and digits only, ASCII."""
    s = unicodedata.normalize("NFKD", abbr).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]", "", s)


def _label_slug(label: str) -> str:
    """'NPB 14' -> 'npb14', 'Osnovni' -> 'osnovni'."""
    return re.sub(r"[^a-z0-9]", "", label.lower())


def _register(pis_id: str) -> dict:
    return json.loads((PIS / pis_id / "register.json").read_text(encoding="utf-8"))["data"]


def _in_force(reg: dict) -> bool:
    ev = reg["evidencniPodatki"]
    return ev.get("veljaDo") is None and ev.get("datumKoncaUporabe") is None


def _still_applied(reg: dict) -> bool:
    ev = reg["evidencniPodatki"]
    return ev.get("veljaDo") is not None and ev.get("datumKoncaUporabe") is None


def candidates(count: int, no_longer_in_force: bool = False, ratifications: bool = False) -> list[dict]:
    """The next `count` acts to add, largest first, as manifest rows (plus 'articles')."""
    index = json.loads((PIS / "index.json").read_text(encoding="utf-8"))["acts"]
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    have_ids = {json.loads(f.read_text(encoding="utf-8"))["data"]["evidencniPodatki"]["zunanjiID"]
                for f in RAW.glob("*register.json")}
    excluded = json.loads(EXCLUDED.read_text(encoding="utf-8")) if EXCLUDED.exists() else {}
    taken_keys = {r["key"] for r in rows} | {f.name.split("_register")[0] for f in RAW.glob("*register.json")}
    taken_mods = {r["module"].lower() for r in rows} | {p.name.lower() for p in (ROOT / "SlLaw" / "Gen").iterdir()}
    picked = []
    for pis_id, a in index.items():
        # any PIS id: most laws are ZAKO…, but the Constitution is USTA1 and some laws are URED…, NAVO…
        if pis_id in have_ids or pis_id in excluded or not a["texts"]:
            continue
        if bool(_RATIFICATION.search(a["title"])) != ratifications or "UPB" in (a.get("abbr") or ""):
            continue
        reg = _register(pis_id)
        if not (_still_applied(reg) if no_longer_in_force else _in_force(reg)):
            continue
        t = a["texts"][-1]
        n = len(parse_act(load_elements(PIS / t["file"])))
        picked.append((n, pis_id, a, t, reg))
    picked.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for n, pis_id, a, t, reg in picked:
        if len(out) == count:
            break
        abbr = a.get("abbr") or reg["evidencniPodatki"].get("kratica") or pis_id
        mod = ascii_name(abbr)
        if not mod[:1].isalpha():
            mod = "A" + mod
        key = mod.lower()
        if key in taken_keys or mod.lower() in taken_mods:
            key, mod = f"{key}_{pis_id.lower()}", f"{mod}{pis_id[4:]}"
        taken_keys.add(key)
        taken_mods.add(mod.lower())
        out.append({"key": key, "abbr": abbr, "module": mod, "pis_id": pis_id,
                    "title": reg["evidencniPodatki"]["naslov"], "register": f"{key}_register.json",
                    "text": f"{key}_{_label_slug(t['label'])}_{t['text_id']}.json", "label": t["label"],
                    "text_id": t["text_id"], "start_of_use": t["start_of_use"],
                    **({"valid_until": reg["evidencniPodatki"]["veljaDo"]} if no_longer_in_force else {}),
                    **({"ratification": True} if ratifications else {}),
                    "articles": n, "_src_register": a["register"], "_src_text": t["file"]})
    return out


def write(batch: list[dict]) -> None:
    """Copy the files into data/raw/, extend SHA256SUMS and data/acts.json."""
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    sums = SUMS.read_text(encoding="utf-8")
    for b in batch:
        for src, dst in ((b["_src_register"], b["register"]), (b["_src_text"], b["text"])):
            data = (PIS / src).read_bytes()
            (RAW / dst).write_bytes(data)
            sums += f"{hashlib.sha256(data).hexdigest()}  {dst}\n"
        rows.append({k: v for k, v in b.items() if not k.startswith("_") and k != "articles"})
    SUMS.write_text(sums, encoding="utf-8")
    MANIFEST.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Add the next batch of acts from data/pis/ to data/acts.json.")
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--write", action="store_true", help="pin the batch (default: only list it)")
    ap.add_argument("--no-longer-in-force", action="store_true",
                    help="laws with a 'valid until' date but no end of use (still applied)")
    ap.add_argument("--ratifications", action="store_true",
                    help="ratification acts in force (the act's own articles, not the treaty text)")
    args = ap.parse_args()
    batch = candidates(args.count, args.no_longer_in_force, args.ratifications)
    for b in batch:
        print(f"{b['pis_id']:10} {b['module']:14} {b['articles']:5}  {b['label']:8}  {b['title'][:70]}")
    print(f"{len(batch)} acts, {sum(b['articles'] for b in batch)} articles")
    if args.write:
        write(batch)
        print(f"wrote data/raw/ files and {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
