"""Charts for README.md, as static SVG in a light and a dark variant (docs/img/).

CLI: uv run python -m sltools.readme_charts

The numbers come from the pinned data and the committed results, so the charts can be
regenerated after the corpus grows. Palette: the validated default categorical order
(blue, orange, aqua, yellow) and its dark steps; text stays in the text inks.
"""
import json
from html import escape

from sltools.gen_lean import ACTS, ROOT, cross_refs, extract_relative
from sltools.parse import load_elements, parse_act
from sltools.refs import extract_refs

OUT = ROOT / "docs" / "img"
FONT = 'system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif'

THEMES = {
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7",
              "base": "#c2c2c2", "tile": "#f6f8fb", "series": ["#257de0", "#f47230", "#00b894", "#f2a600"],
              "other": "#b4b4b4", "on": ["#ffffff", "#ffffff", "#ffffff", "#0b0b0b"]},
    "dark": {"surface": "#0d1117", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#303030",
             "base": "#474747", "tile": "#161b22", "series": ["#338ced", "#e76624", "#00a888", "#d28e05"],
             "other": "#5c5c5c", "on": ["#ffffff", "#ffffff", "#ffffff", "#0b0b0b"]},
}


def stats() -> dict:
    acts, rows = {}, []
    elements = {}
    for s in ACTS:
        els = load_elements(s.raw)
        act = parse_act(els)
        elements[s.module], acts[s.module] = els, act
        rows.append({"abbr": s.label.split(" (")[0], "articles": len(act), "refs": len(extract_refs(act)),
                     "paragraphs": sum(len(a.paragraphs) for a in act)})
    found, _ = cross_refs(ACTS, elements, acts)
    relative = sum(len(extract_relative(a)) for a in acts.values())
    theorems = sum(f.read_text(encoding="utf-8").count("\ntheorem ") for f in (ROOT / "SlLaw").rglob("*.lean"))
    verdicts = {"dangling": 0, "intended": 0, "unclear": 0, "extraction_error": 0, "differ": 0}
    readings: dict[str, dict[str, str]] = {}
    for f in (ROOT / "data" / "reading" / "refs").glob("reading-*.jsonl"):
        for line in f.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            readings.setdefault(d["finding"], {})[d["reader"]] = d["verdict"]
    cands = {json.loads(x)["finding"] for x in
             (ROOT / "data" / "reading" / "refs" / "candidates.jsonl").read_text(encoding="utf-8").splitlines()}
    for k in cands:
        r = readings[k]
        verdicts[r["reading-1"] if r["reading-1"] == r["reading-2"] else "differ"] += 1
    return {"acts": sorted(rows, key=lambda r: -r["articles"]), "cross": len(found), "relative": relative,
            "theorems": theorems, "verdicts": verdicts}


def _svg(w: int, h: int, t: dict, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}" font-family=\'{FONT}\'>\n'
            f'<title>{escape(title)}</title>\n'
            f'<rect width="{w}" height="{h}" rx="12" fill="{t["surface"]}"/>\n{body}</svg>\n')


def _n(x: int) -> str:
    return f"{x:,}"


def kpis(s: dict, t: dict) -> str:
    acts = s["acts"]
    refs = sum(r["refs"] for r in acts) + s["cross"] + s["relative"]
    tiles = [(_n(len(acts)), "acts in Lean"), (_n(sum(r["articles"] for r in acts)), "articles"),
             (_n(sum(r["paragraphs"] for r in acts)), "paragraphs"), (_n(refs), "references checked"),
             (_n(s["theorems"]), "Lean theorems")]
    w, h, gap, pad = 900, 132, 12, 16
    tw = (w - 2 * pad - gap * (len(tiles) - 1)) / len(tiles)
    body = ""
    for i, (v, label) in enumerate(tiles):
        x = pad + i * (tw + gap)
        body += (f'<rect x="{x:.1f}" y="{pad}" width="{tw:.1f}" height="{h - 2 * pad}" rx="10" fill="{t["tile"]}"/>\n'
                 f'<text x="{x + tw / 2:.1f}" y="{pad + 54}" text-anchor="middle" font-size="34" font-weight="700" '
                 f'fill="{t["ink"]}">{v}</text>\n'
                 f'<text x="{x + tw / 2:.1f}" y="{pad + 82}" text-anchor="middle" font-size="14" '
                 f'fill="{t["ink2"]}">{label}</text>\n')
    return _svg(w, h, t, body, "Corpus in numbers: " + ", ".join(f"{v} {l}" for v, l in tiles))


def acts_chart(s: dict, t: dict, top: int = 20) -> str:
    rows = s["acts"][:top]
    rest = s["acts"][top:]
    w, row, left, right, y0 = 900, 24, 92, 70, 78
    h = y0 + row * (len(rows) + 1) + 40
    scale = (w - left - right) / rows[0]["articles"]
    body = (f'<text x="24" y="34" font-size="18" font-weight="700" fill="{t["ink"]}">'
            f'Articles per act: the {top} largest of {len(s["acts"])}</text>\n'
            f'<text x="24" y="56" font-size="13" fill="{t["ink2"]}">Parsed from the pinned PIS consolidated '
            f'texts; every article, paragraph and status is Lean data</text>\n')
    for i, r in enumerate(rows + [{"abbr": f"+{len(rest)} more", "articles": sum(x["articles"] for x in rest)}]):
        y = y0 + i * row
        other = i == len(rows)
        bw = max(2.0, r["articles"] * scale) if not other else (w - left - right)
        color = t["other"] if other else t["series"][0]
        label = (f'{_n(r["articles"])} articles in {len(rest)} smaller acts' if other else _n(r["articles"]))
        bx = left
        if other:  # the rest would not fit the scale: a text row, no bar
            body += (f'<text x="{left - 10}" y="{y + 15}" text-anchor="end" font-size="13" fill="{t["ink2"]}">'
                     f'{escape(r["abbr"])}</text>\n'
                     f'<text x="{left + 8}" y="{y + 15}" font-size="13" fill="{t["ink2"]}">{label}</text>\n')
            continue
        body += (f'<text x="{left - 10}" y="{y + 15}" text-anchor="end" font-size="13" fill="{t["ink"]}">'
                 f'{escape(r["abbr"])}</text>\n'
                 f'<path d="M{bx},{y + 3} h{bw - 4:.1f} a4,4 0 0 1 4,4 v8 a4,4 0 0 1 -4,4 h-{bw - 4:.1f} z" '
                 f'fill="{color}"/>\n'
                 f'<text x="{bx + bw + 8:.1f}" y="{y + 15}" font-size="12" fill="{t["ink2"]}">{label}</text>\n')
    yb = y0 + row * (len(rows) + 1) + 4
    body += f'<line x1="{left}" y1="{y0 - 6}" x2="{left}" y2="{yb - 8}" stroke="{t["base"]}" stroke-width="1"/>\n'
    return _svg(w, h, t, body, "Articles per act")


def verdicts_chart(s: dict, t: dict) -> str:
    v = s["verdicts"]
    parts = [("Dangling: points at law that no longer exists", v["dangling"]),
             ("Intended: transitional or time-limited", v["intended"]),
             ("Unclear from the text", v["unclear"] + v["extraction_error"]),
             ("The two readings differ", v["differ"])]
    total = sum(n for _, n in parts)
    w, h, x0, y, bh = 900, 214, 24, 76, 56
    bar = w - 2 * x0
    body = (f'<text x="24" y="34" font-size="18" font-weight="700" fill="{t["ink"]}">'
            f'Second readings of {total} suspicious references</text>\n'
            f'<text x="24" y="56" font-size="13" fill="{t["ink2"]}">Two separate LLM readings per candidate; '
            f'a verdict counts only when both agree</text>\n')
    x = x0
    for i, (name, n) in enumerate(parts):
        pw = bar * n / total
        gap = 2 if i < len(parts) - 1 else 0
        body += f'<rect x="{x:.1f}" y="{y}" width="{max(pw - gap, 1):.1f}" height="{bh}" rx="4" fill="{t["series"][i]}"/>\n'
        if pw > 40:
            body += (f'<text x="{x + pw / 2:.1f}" y="{y + bh / 2 + 7}" text-anchor="middle" font-size="20" '
                     f'font-weight="700" fill="{t["on"][i]}">{n}</text>\n')
        x += pw
    ly = y + bh + 30
    lx = x0
    for i, (name, n) in enumerate(parts):
        if i == 2:
            lx, ly = x0, ly + 24
        body += (f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" rx="3" fill="{t["series"][i]}"/>\n'
                 f'<text x="{lx + 18}" y="{ly}" font-size="13" fill="{t["ink"]}">{n} · {escape(name)}</text>\n')
        lx += 430
    return _svg(w, h, t, body, "Second-reading verdicts: " + ", ".join(f"{n} {p}" for p, n in parts))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = stats()
    for mode, t in THEMES.items():
        for name, fn in (("kpis", kpis), ("acts", acts_chart), ("verdicts", verdicts_chart)):
            (OUT / f"{name}-{mode}.svg").write_text(fn(s, t), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: kpis, acts, verdicts (light, dark)")
    print(json.dumps({k: v for k, v in s.items() if k != "acts"}))


if __name__ == "__main__":
    main()
