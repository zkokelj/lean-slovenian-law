"""Rule inventory of an article range: paragraph sites, inventory readings, coverage."""
import json
import re
from pathlib import Path

from sltools.normalize import normalize
from sltools.parse import Article

OUT_OF_MODEL_REASONS = ("average", "schedule", "open-standard", "procedural", "deviation")

_LEAD = re.compile(r"^(\d+)")


def _lead(art_id: str) -> int:
    return int(_LEAD.match(art_id).group(1))


def paragraph_sites(act: list[Article], lo: int, hi: int) -> list[str]:
    """Every paragraph site of articles ``lo..hi`` (by leading number, lettered included),
    in document order: ``"<art>(<num>)"``, or ``"<art>"`` for a single-paragraph article."""
    sites: list[str] = []
    for a in act:
        if not lo <= _lead(a.id) <= hi:
            continue
        for p in a.paragraphs:
            sites.append(a.id if p.num is None else f"{a.id}({p.num})")
    return sites


def site_text(act: list[Article], site: str) -> str:
    """Normalised text of a site: paragraph text, then its items, then its trailing text."""
    m = re.fullmatch(r"(.+?)(?:\((\d+)\))?", site)
    art_id, num = m.group(1), (int(m.group(2)) if m.group(2) else None)
    art = next(a for a in act if a.id == art_id)
    para = next(p for p in art.paragraphs if p.num == num)
    return normalize(" ".join([para.text, *para.items, *para.trailing]))


def load_inventory(path: Path) -> dict[str, list[dict]]:
    """Entries per reader from an inventory JSONL file (one line per reader).
    Verdict-only lines (no ``entries``) belong to ``readings.agreed`` and are skipped."""
    out: dict[str, list[dict]] = {}
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            if "entries" not in rec and "verdict" in rec:
                continue
            out.setdefault(rec["reader"], []).extend(rec["entries"])
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            raise ValueError(f"{Path(path).name} line {n}: invalid inventory record ({e})") from e
    return out


def uncovered(sites: list[str], entries: list[dict]) -> list[str]:
    """Sites that no entry names, in the order given."""
    covered = {e["site"] for e in entries}
    return [s for s in sites if s not in covered]
