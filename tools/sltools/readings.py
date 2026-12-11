"""Load independent reading records and check that two readings agree."""
import json
from pathlib import Path


def load_readings(dir: Path) -> dict[str, list[dict]]:
    """Read every ``*.jsonl`` directly in ``dir``; group lines by their "finding" id."""
    out: dict[str, list[dict]] = {}
    for path in sorted(Path(dir).glob("*.jsonl")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                finding = rec["finding"]
            except (json.JSONDecodeError, KeyError, TypeError) as e:
                raise ValueError(f"{path.name} line {n}: invalid reading record ({e})") from e
            out.setdefault(finding, []).append(rec)
    return out


def agreed(readings: dict[str, list[dict]], finding_id: str) -> bool:
    """True iff reading-1 exists, at least one reading-2 verdict exists, every reading-2 verdict
    says "agree", and nobody says "disagree". A reading-2 record without a verdict (a bare
    reading, e.g. an inventory line carrying entries) is evidence only and does not count."""
    recs = readings.get(finding_id, [])
    if any(r.get("verdict") == "disagree" for r in recs):
        return False
    has1 = any(r.get("reader") == "reading-1" for r in recs)
    r2 = [r for r in recs if r.get("reader") == "reading-2" and "verdict" in r]
    return has1 and bool(r2) and all(r["verdict"] == "agree" for r in r2)
