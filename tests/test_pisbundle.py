import gzip
import hashlib
import json

import pytest

from sltools.pisbundle import BundleError, unpack


def _bundle(tmp_path, name="b.json.gz", batch=1, files=None, acts=None, errors=None, sums=None):
    files = files if files is not None else {
        "ZAKO1/register.json": '{"data": {"evidencniPodatki": {"naslov": "Zakon o č (ZČ)"}}}',
        "ZAKO1/npb2_99.json": '{"data": [{"vsebina": "1. člen"}]}',
    }
    acts = acts if acts is not None else [{"id": "ZAKO1", "abbr": "ZČ", "title": "Zakon o č (ZČ)",
                                           "register": "ZAKO1/register.json",
                                           "texts": [{"label": "NPB 2", "text_id": 99, "start_of_use": None,
                                                      "file": "ZAKO1/npb2_99.json"}]}]
    sums = sums if sums is not None else {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}
    b = {"batch": batch, "created": "2026-12-13T00:00:00Z", "acts": acts, "files": files, "sha256": sums,
         "errors": errors or []}
    p = tmp_path / name
    with gzip.open(p, "wt", encoding="utf-8") as f:
        json.dump(b, f, ensure_ascii=False)
    return p


def test_unpack_writes_files_index_and_sums(tmp_path):
    out = tmp_path / "pis"
    s = unpack([_bundle(tmp_path)], out)
    assert s["acts"] == 1 and s["with_text"] == 1 and s["files"] == 2
    assert json.loads((out / "ZAKO1" / "npb2_99.json").read_text(encoding="utf-8"))["data"][0]["vsebina"] == "1. člen"
    index = json.loads((out / "index.json").read_text(encoding="utf-8"))
    assert index["acts"]["ZAKO1"]["texts"][0]["label"] == "NPB 2"
    lines = (out / "SHA256SUMS").read_text().splitlines()
    assert len(lines) == 2 and all("  ZAKO1/" in line for line in lines)


def test_bad_digest_writes_nothing(tmp_path):
    p = _bundle(tmp_path, sums={"ZAKO1/register.json": "0" * 64, "ZAKO1/npb2_99.json": "0" * 64})
    out = tmp_path / "pis"
    with pytest.raises(BundleError, match="sha256 mismatch"):
        unpack([p], out)
    assert not out.exists()


def test_unsafe_path_is_refused(tmp_path):
    files = {"../evil.json": "{}"}
    p = _bundle(tmp_path, files=files, acts=[])
    with pytest.raises(BundleError, match="unsafe path"):
        unpack([p], tmp_path / "pis")


def test_later_bundle_clears_earlier_error(tmp_path):
    out = tmp_path / "pis"
    first = _bundle(tmp_path, "a.json.gz", files={}, acts=[], errors=[{"id": "ZAKO1", "error": "failed"}])
    assert unpack([first], out)["errors"] == {"ZAKO1": "failed"}
    assert unpack([_bundle(tmp_path, "b.json.gz", batch=2)], out)["errors"] == {}
