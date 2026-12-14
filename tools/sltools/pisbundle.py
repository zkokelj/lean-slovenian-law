"""Unpack PIS download bundles into a local cache of acts in force.

A bundle is a gzipped JSON file saved from a pisrs.si tab: for each act its register entry
(`/api/rezultat/zbirka/id/<id>`) and its current text (`/api/rezultat/neuradno-precisceno-besedilo/<text id>`;
the newest NPB, or the original text "Osnovni" when PIS has no NPB, plus the NPB before it when the
newest one starts later than the day of download). Each file carries the sha256 of the bytes PIS sent.

    {"batch": 1, "created": "...", "acts": [{"id", "abbr", "title", "register", "texts": [{"label",
     "text_id", "start_of_use", "file"}]}], "files": {path: text}, "sha256": {path: hex}, "errors": [...]}

`unpack` checks every digest before writing anything, writes `<out>/<PIS id>/…`, and keeps
`<out>/index.json` (all acts unpacked so far, by PIS id) and `<out>/SHA256SUMS`.

    uv run python -m sltools.pisbundle ~/Downloads/pis_all_batch_*.json.gz [--out data/pis]
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "pis"


class BundleError(ValueError):
    pass


def load(path: Path) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def check(bundle: dict) -> None:
    """Raise BundleError if a file's digest does not match, a path is unsafe, or an act names a
    file the bundle lacks."""
    files, sums = bundle["files"], bundle["sha256"]
    if set(files) != set(sums):
        raise BundleError(f"files without digest or digest without file: {sorted(set(files) ^ set(sums))[:5]}")
    for name, text in files.items():
        p = Path(name)
        if p.is_absolute() or ".." in p.parts or len(p.parts) != 2:
            raise BundleError(f"unsafe path {name!r}")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != sums[name]:
            raise BundleError(f"sha256 mismatch for {name}")
    for act in bundle["acts"]:
        for name in [act["register"]] + [t["file"] for t in act["texts"]]:
            if name not in files:
                raise BundleError(f"{act['id']} names missing file {name}")


def unpack(paths: list[Path], out: Path = OUT) -> dict:
    """Unpack bundles into ``out``; return a summary. Nothing is written for a bundle that fails
    its check."""
    bundles = [(p, load(p)) for p in paths]
    for p, b in bundles:
        try:
            check(b)
        except BundleError as e:
            raise BundleError(f"{p.name}: {e}") from None
    out.mkdir(parents=True, exist_ok=True)
    index_path = out / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {"acts": {}, "errors": {}}
    files = 0
    for p, b in sorted(bundles, key=lambda x: x[1]["batch"]):
        for name, text in b["files"].items():
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            files += 1
        for act in b["acts"]:
            index["acts"][act["id"]] = {**act, "batch": b["batch"], "bundle": p.name, "downloaded": b["created"]}
            index["errors"].pop(act["id"], None)
        for err in b["errors"]:
            if not index["acts"].get(err["id"], {}).get("texts"):
                index["errors"][err["id"]] = err["error"]
    index["acts"] = dict(sorted(index["acts"].items()))
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    sums = sorted(
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}"
        for f in out.glob("*/*.json")
    )
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    with_text = sum(1 for a in index["acts"].values() if a["texts"])
    return {"bundles": len(bundles), "files": files, "acts": len(index["acts"]), "with_text": with_text,
            "errors": index["errors"]}


def main() -> None:
    ap = argparse.ArgumentParser(description="Unpack PIS download bundles into a local cache.")
    ap.add_argument("bundles", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    s = unpack(a.bundles, a.out)
    print(f"{s['bundles']} bundles, {s['files']} files; {s['acts']} acts in {a.out}, {s['with_text']} with a text")
    for pid, err in s["errors"].items():
        print(f"  {pid}: {err}")


if __name__ == "__main__":
    main()
