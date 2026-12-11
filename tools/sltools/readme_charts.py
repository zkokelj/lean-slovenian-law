"""Graphics for README.md: static SVG in English and Slovenian, light and dark (docs/img/).

CLI: uv run python -m sltools.readme_charts

Files: docs/img/<name>-<lang>-<mode>.svg for name in hero, pipeline, kpis, acts, finding, layers,
verdicts, contract; lang in en, sl; mode in light, dark. The numbers come from the pinned data and
the committed results, so the graphics can be regenerated as the corpus grows. Palette: the
validated categorical order (blue, orange, aqua, yellow) with its dark steps; status colours only
with an icon and a label.
"""
import json
from html import escape

from sltools.gen_lean import ACTS, ROOT, cross_refs, extract_relative
from sltools.parse import load_elements, parse_act
from sltools.refs import extract_refs

OUT = ROOT / "docs" / "img"
SANS = 'system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif'
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

THEMES = {
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "base": "#c2c2c2",
              "tile": "#f4f6f9", "tile2": "#e9edf3", "code": "#f6f8fa",
              "series": ["#257de0", "#f47230", "#00b894", "#f2a600"], "other": "#b4b4b4",
              "on": ["#ffffff", "#ffffff", "#ffffff", "#0b0b0b"], "good": "#0aac23", "bad": "#dc3c3d"},
    "dark": {"surface": "#0d1117", "ink": "#efefef", "ink2": "#9c9c9c", "base": "#474747",
             "tile": "#161b22", "tile2": "#1f2630", "code": "#161b22",
             "series": ["#338ced", "#e76624", "#00a888", "#d28e05"], "other": "#5c5c5c",
             "on": ["#ffffff", "#ffffff", "#ffffff", "#0b0b0b"], "good": "#0aac23", "bad": "#dc3c3d"},
}


# --- data ---------------------------------------------------------------------------------

def stats() -> dict:
    acts, rows, elements = {}, [], {}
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
    rows.sort(key=lambda r: -r["articles"])
    return {"acts": rows, "cross": len(found), "relative": relative, "theorems": theorems, "verdicts": verdicts,
            "articles": sum(r["articles"] for r in rows), "paragraphs": sum(r["paragraphs"] for r in rows),
            "refs": sum(r["refs"] for r in rows) + len(found) + relative}


def num(x: int, lang: str) -> str:
    s = f"{x:,}"
    return s.replace(",", ".") if lang == "sl" else s


# --- svg helpers --------------------------------------------------------------------------

def svg(w: int, h: int, t: dict, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}" font-family=\'{SANS}\'>\n'
            f'<title>{escape(title)}</title>\n'
            f'<rect width="{w}" height="{h}" rx="14" fill="{t["surface"]}"/>\n{body}</svg>\n')


def text(x, y, s, size: float = 14, fill="#000", weight=400, anchor="start", family=None, raw=False) -> str:
    fam = f' font-family=\'{family}\'' if family else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{fam}>{s if raw else escape(s)}</text>\n')


def rect(x, y, w, h, fill, rx=10, extra="") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>\n'


def heading(t: dict, title: str, sub: str) -> str:
    return text(28, 40, title, 19, t["ink"], 700) + text(28, 63, sub, 13.5, t["ink2"])


def arrow(x1, y, x2, color) -> str:
    return (f'<line x1="{x1}" y1="{y}" x2="{x2 - 7}" y2="{y}" stroke="{color}" stroke-width="2"/>\n'
            f'<path d="M{x2 - 9},{y - 5} L{x2},{y} L{x2 - 9},{y + 5} z" fill="{color}"/>\n')


def icon(x, y, ok: bool, t: dict) -> str:
    c = t["good"] if ok else t["bad"]
    mark = (f'<path d="M{x - 5},{y} l3.5,3.5 l6.5,-7" stroke="#fff" stroke-width="2.4" fill="none" '
            f'stroke-linecap="round" stroke-linejoin="round"/>' if ok else
            f'<path d="M{x - 4},{y - 4} l8,8 M{x + 4},{y - 4} l-8,8" stroke="#fff" stroke-width="2.4" '
            f'stroke-linecap="round"/>')
    return f'<circle cx="{x}" cy="{y}" r="11" fill="{c}"/>{mark}\n'


# --- texts --------------------------------------------------------------------------------

TXT = {
    "en": {
        "hero_l": "ZDR-1, Article 94(2), as published",
        "hero_r": "SlLaw/Rules/ZDR1/Art94.lean",
        "hero_mid": "Lean",
        "hero_theorem": "theorem employee_le_cap : … := by decide",
        "hero_checked": "checked by the Lean kernel",
        "pipe_title": "From the official text to checked findings",
        "pipe_sub": "Five steps, all reproducible from pinned inputs",
        "pipe": [("Pin", "PIS text, pinned", "sha256 + version id"),
                 ("Parse", "articles, paragraphs,", "points, statuses"),
                 ("Extract", "{refs} references,", "three kinds"),
                 ("Prove", "Lean kernel,", "{thm} theorems"),
                 ("Read twice", "two separate readings", "→ findings")],
        "kpis": ["acts in Lean", "articles", "paragraphs", "references checked", "Lean theorems"],
        "acts_title": "Articles per act: the 20 largest of {n}",
        "acts_sub": "Parsed from the pinned PIS consolidated texts; every article, paragraph and status is Lean data",
        "acts_more": "+{n} more", "acts_rest": "{a} articles in {n} smaller acts",
        "verd_title": "Second readings of {n} suspicious references",
        "verd_sub": "Two separate LLM readings per reference; a verdict counts only when both agree",
        "verd": ["Dangling: points at law that no longer exists", "Intended: transitional or time-limited",
                 "Unclear from the text", "The two readings differ"],
        "find_title": "Anatomy of a finding: ZDR-1, Article 88",
        "find_sub": "A provision in force that still points at a paragraph the Constitutional Court annulled",
        "find_annulled": "annulled by the Constitutional Court · Uradni list RS, št. 15/17",
        "find_cites": "cites",
        "find_checks": [("Lean kernel", "88(5) cites 88(4); 88(4) is not in force", "proved"),
                        ("Reading 1", "operative rule, points at annulled text", "dangling"),
                        ("Reading 2", "operative rule, points at annulled text", "dangling")],
        "find_result": "→ Finding to review: two agreeing readings on top of a proof",
        "layers_title": "What is proved, and what is not",
        "layers_sub": "Every finding carries one of three labels",
        "layers": [("mechanical", "Python, tested against golden counts", "the parser read the PIS text correctly"),
                   ("proved", "checked by the Lean kernel", "88(5) cites 88(4), and 88(4) is marked annulled"),
                   ("reading", "two separate readings agree", "this is a drafting leftover, not an intended rule")],
        "contract_title": "Example contract with planted problems: Lean's verdict",
        "contract_sub": "Each check names the contract clause and the paragraph of ZDR-1 it rests on",
        "contract": [(False, "Employee notice is at most 60 days", "7(1): 90 days", "ZDR-1 94(2)"),
                     (False, "Employer notice meets the minimum for 10 years (46 days)", "7(2): 30 days", "ZDR-1 94(3)"),
                     (False, "Clauses agree on the employee's notice", "7(1): 90 · 8(1): 45", "contract"),
                     (True, "Employee notice meets the statutory minimum", "7(1), 8(1)", "ZDR-1 94(2)"),
                     (True, "Pay day is a valid day of the month", "5(1): the 18th", "contract"),
                     (True, "Start date is a valid date", "2(1): 1. 2. 2027", "contract")],
        "fails": "fails", "passes": "passes",
    },
    "sl": {
        "hero_l": "ZDR-1, 94. člen (2), kot je objavljen",
        "hero_r": "SlLaw/Rules/ZDR1/Art94.lean",
        "hero_mid": "Lean",
        "hero_theorem": "theorem employee_le_cap : … := by decide",
        "hero_checked": "preveri jedro Lean",
        "pipe_title": "Od uradnega besedila do preverjenih ugotovitev",
        "pipe_sub": "Pet korakov, vsi ponovljivi iz zaklenjenih vhodnih podatkov",
        "pipe": [("Shrani", "besedilo iz PIS,", "sha256 + oznaka NPB"),
                 ("Razčleni", "členi, odstavki,", "točke, statusi"),
                 ("Poišči sklice", "{refs} sklicev,", "tri vrste"),
                 ("Dokaži", "jedro Lean,", "{thm} izrekov"),
                 ("Dvojno branje", "dve ločeni branji", "→ ugotovitve")],
        "kpis": ["zakonov v Lean", "členov", "odstavkov", "preverjenih sklicev", "izrekov v Lean"],
        "acts_title": "Členi po zakonih: 20 največjih od {n}",
        "acts_sub": "Razčlenjeno iz zaklenjenih prečiščenih besedil PIS; vsak člen, odstavek in status je podatek v Lean",
        "acts_more": "+{n} drugih", "acts_rest": "{a} členov v {n} manjših zakonih",
        "verd_title": "Drugo branje {n} sumljivih sklicev",
        "verd_sub": "Dve ločeni branji LLM za vsak sklic; ocena velja le, če se branji ujemata",
        "verd": ["Viseči: kaže na pravo, ki ne obstaja več", "Namerni: prehodne ali časovno omejene določbe",
                 "Iz besedila ni jasno", "Branji se razlikujeta"],
        "find_title": "Primer ugotovitve: ZDR-1, 88. člen",
        "find_sub": "Veljavna določba se še vedno sklicuje na odstavek, ki ga je razveljavilo Ustavno sodišče",
        "find_annulled": "razveljavilo Ustavno sodišče · Uradni list RS, št. 15/17",
        "find_cites": "sklic",
        "find_checks": [("Jedro Lean", "88(5) se sklicuje na 88(4); 88(4) ne velja", "dokazano"),
                        ("Branje 1", "veljavno pravilo kaže na razveljavljeno besedilo", "viseč"),
                        ("Branje 2", "veljavno pravilo kaže na razveljavljeno besedilo", "viseč")],
        "find_result": "→ Ugotovitev za pregled: dve skladni branji na podlagi dokaza",
        "layers_title": "Kaj je dokazano in kaj ne",
        "layers_sub": "Vsaka ugotovitev nosi eno od treh oznak",
        "layers": [("mehansko", "Python, preverjeno s testi", "razčlenjevalnik je pravilno prebral besedilo PIS"),
                   ("dokazano", "preveri jedro Lean", "88(5) se sklicuje na 88(4), ki je označen kot razveljavljen"),
                   ("branje", "dve ločeni branji se ujemata", "gre za ostanek pri spremembah, ne za namerno pravilo")],
        "contract_title": "Primer pogodbe s podtaknjenimi napakami: odločitev Lean",
        "contract_sub": "Vsaka kontrola navede določbo pogodbe in odstavek ZDR-1, na katerem temelji",
        "contract": [(False, "Odpovedni rok delavca je največ 60 dni", "7(1): 90 dni", "ZDR-1 94(2)"),
                     (False, "Odpovedni rok delodajalca dosega minimum za 10 let (46 dni)", "7(2): 30 dni", "ZDR-1 94(3)"),
                     (False, "Določbe se ujemajo glede odpovednega roka delavca", "7(1): 90 · 8(1): 45", "pogodba"),
                     (True, "Odpovedni rok delavca dosega zakonski minimum", "7(1), 8(1)", "ZDR-1 94(2)"),
                     (True, "Dan izplačila plače je veljaven dan v mesecu", "5(1): 18. dan", "pogodba"),
                     (True, "Datum nastopa dela je veljaven", "2(1): 1. 2. 2027", "pogodba")],
        "fails": "ne ustreza", "passes": "ustreza",
    },
}


# --- graphics -----------------------------------------------------------------------------

def hero(s: dict, t: dict, L: dict, lang: str) -> str:
    w, h = 900, 262
    acc = t["series"][0]
    body = rect(24, 24, 392, 214, t["tile"]) + text(44, 54, L["hero_l"], 12.5, t["ink2"], 600)
    law = [("V primeru redne odpovedi pogodbe o zaposlitvi", None),
           ("s strani delavca je odpovedni rok:", None),
           ("- do enega leta zaposlitve pri delodajalcu ", "15 dni"),
           ("- od enega leta zaposlitve pri delodajalcu ", "30 dni"),
           ("S pogodbo o zaposlitvi … je lahko dogovorjen", None),
           ("daljši odpovedni rok, vendar ne daljši kot ", "60 dni")]
    for i, (a, b) in enumerate(law):
        mark = f'<tspan font-weight="700" fill="{acc}">{escape(b)}</tspan>' if b else ""
        body += text(44, 84 + i * 22, escape(a) + mark, 13.5, t["ink"], raw=True)
    body += arrow(424, 125, 474, t["ink2"]) + text(449, 113, L["hero_mid"], 12, t["ink2"], 600, "middle")
    body += rect(484, 24, 392, 214, t["code"], extra=f'stroke="{t["tile2"]}"')
    body += text(504, 54, L["hero_r"], 12.5, t["ink2"], 600, family=MONO)

    def hl(x):
        return f'<tspan font-weight="700" fill="{acc}">{x}</tspan>'
    code = ["match r with",
            "| .byEmployee =>",
            f"    if years = 0 then {hl('15')} else {hl('30')}",
            f"def maxAgreedByEmployee : Nat := {hl('60')}",
            "",
            L["hero_theorem"]]
    for i, c in enumerate(code):
        body += text(504, 84 + i * 22, c if "tspan" in c else escape(c), 13, t["ink"], family=MONO,
                     raw=True).replace("<text ", '<text xml:space="preserve" ', 1)
    body += icon(515, 214, True, t) + text(534, 219, L["hero_checked"], 13, t["ink2"])
    return svg(w, h, t, body, f"{L['hero_l']} → {L['hero_r']}")


def pipeline(s: dict, t: dict, L: dict, lang: str) -> str:
    w, h, x0, gap = 900, 210, 28, 16
    bw = (w - 2 * x0 - 4 * gap) / 5
    body = heading(t, L["pipe_title"], L["pipe_sub"])
    for i, (title, a, b) in enumerate(L["pipe"]):
        x = x0 + i * (bw + gap)
        a = a.format(refs=num(s["refs"], lang), thm=num(s["theorems"], lang))
        b = b.format(refs=num(s["refs"], lang), thm=num(s["theorems"], lang))
        body += rect(f"{x:.1f}", 88, f"{bw:.1f}", 96, t["tile"])
        body += f'<circle cx="{x + 24:.1f}" cy="114" r="13" fill="{t["series"][0]}"/>\n'
        body += text(f"{x + 24:.1f}", 119, str(i + 1), 13, "#ffffff", 700, "middle")
        body += text(f"{x + 44:.1f}", 119, title, 14, t["ink"], 700)
        body += text(f"{x + 16:.1f}", 150, a, 12, t["ink2"]) + text(f"{x + 16:.1f}", 168, b, 12, t["ink2"])
        if i < 4:
            body += arrow(x + bw + 3, 136, x + bw + gap - 3, t["base"])
    return svg(w, h, t, body, L["pipe_title"])


def kpis(s: dict, t: dict, L: dict, lang: str) -> str:
    vals = [len(s["acts"]), s["articles"], s["paragraphs"], s["refs"], s["theorems"]]
    w, h, gap, pad = 900, 132, 12, 16
    tw = (w - 2 * pad - gap * 4) / 5
    body = ""
    for i, (v, label) in enumerate(zip(vals, L["kpis"])):
        x = pad + i * (tw + gap)
        body += rect(f"{x:.1f}", pad, f"{tw:.1f}", h - 2 * pad, t["tile"])
        body += text(f"{x + tw / 2:.1f}", pad + 54, num(v, lang), 34, t["ink"], 700, "middle")
        body += text(f"{x + tw / 2:.1f}", pad + 82, label, 14, t["ink2"], 400, "middle")
    return svg(w, h, t, body, ", ".join(f"{num(v, lang)} {l}" for v, l in zip(vals, L["kpis"])))


def acts_chart(s: dict, t: dict, L: dict, lang: str, top: int = 20) -> str:
    rows, rest = s["acts"][:top], s["acts"][top:]
    w, row, left, right, y0 = 900, 24, 100, 70, 84
    h = y0 + row * (len(rows) + 1) + 28
    scale = (w - left - right) / rows[0]["articles"]
    body = heading(t, L["acts_title"].format(n=len(s["acts"])), L["acts_sub"])
    for i, r in enumerate(rows):
        y, bw = y0 + i * row, r["articles"] * scale
        body += text(left - 10, y + 15, r["abbr"], 13, t["ink"], anchor="end")
        body += (f'<path d="M{left},{y + 3} h{bw - 4:.1f} a4,4 0 0 1 4,4 v8 a4,4 0 0 1 -4,4 h-{bw - 4:.1f} z" '
                 f'fill="{t["series"][0]}"/>\n')
        body += text(f"{left + bw + 8:.1f}", y + 15, num(r["articles"], lang), 12, t["ink2"])
    y = y0 + len(rows) * row
    body += text(left - 10, y + 15, L["acts_more"].format(n=len(rest)), 13, t["ink2"], anchor="end")
    body += text(left + 8, y + 15, L["acts_rest"].format(a=num(sum(r["articles"] for r in rest), lang),
                                                          n=len(rest)), 13, t["ink2"])
    body += f'<line x1="{left}" y1="{y0 - 4}" x2="{left}" y2="{y - 2}" stroke="{t["base"]}" stroke-width="1"/>\n'
    return svg(w, h, t, body, L["acts_title"].format(n=len(s["acts"])))


def verdicts_chart(s: dict, t: dict, L: dict, lang: str) -> str:
    v = s["verdicts"]
    counts = [v["dangling"], v["intended"], v["unclear"] + v["extraction_error"], v["differ"]]
    total = sum(counts)
    w, h, x0, y, bh = 900, 220, 28, 84, 56
    bar = w - 2 * x0
    body = heading(t, L["verd_title"].format(n=total), L["verd_sub"])
    x = x0
    for i, n in enumerate(counts):
        pw = bar * n / total
        body += rect(f"{x:.1f}", y, f"{max(pw - (2 if i < 3 else 0), 1):.1f}", bh, t["series"][i], rx=4)
        if pw > 40:
            body += text(f"{x + pw / 2:.1f}", y + bh / 2 + 7, str(n), 20, t["on"][i], 700, "middle")
        x += pw
    for i, (n, name) in enumerate(zip(counts, L["verd"])):
        lx, ly = x0 + (i % 2) * 430, y + bh + 30 + (i // 2) * 24
        body += rect(lx, ly - 11, 12, 12, t["series"][i], rx=3)
        body += text(lx + 18, ly, f"{n} · {name}", 13, t["ink"])
    return svg(w, h, t, body, L["verd_title"].format(n=total))


def finding(s: dict, t: dict, L: dict, lang: str) -> str:
    w, h = 900, 344
    acc = t["series"][1]
    body = heading(t, L["find_title"], L["find_sub"])
    # 88(4), annulled
    body += rect(56, 88, 470, 56, t["tile"])
    body += text(76, 112, "(4) (razveljavljen)", 14, t["ink2"], 600)
    body += text(76, 132, L["find_annulled"], 12, t["ink2"])
    # 88(5)
    body += rect(56, 160, 470, 140, t["tile"])
    hl = lambda x: f'<tspan font-weight="700" fill="{acc}">{escape(x)}</tspan>'  # noqa: E731
    lines = [escape("(5) Če delavec nima stalnega ali začasnega prebivališča"),
             escape("v Republiki Sloveniji oziroma delavec na ") + hl("naslovu iz"),
             hl("prejšnjega odstavka") + escape(" ni znan, se odpoved pogodbe o"),
             escape("zaposlitvi v zaprti ovojnici nabije na oglasno mesto …"),
             escape("Če delodajalec na ") + hl("naslovu iz prejšnjega odstavka") + escape(" ni znan …")]
    for i, ln in enumerate(lines):
        body += text(76, 188 + i * 22, ln, 13.5, t["ink"], raw=True)
    # the arrow from 88(5) back to 88(4)
    body += (f'<path d="M56,215 C24,215 24,116 48,116" stroke="{acc}" stroke-width="2" fill="none"/>\n'
             f'<path d="M45,111 L55,116 L45,121 z" fill="{acc}"/>\n')
    body += f'<text x="20" y="170" font-size="11.5" fill="{t["ink2"]}" transform="rotate(-90 20 170)" text-anchor="middle">{escape(L["find_cites"])}</text>\n'
    # the three checks
    for i, (who, what, tag) in enumerate(L["find_checks"]):
        y = 88 + i * 64
        body += rect(552, y, 324, 54, t["tile"])
        body += f'<circle cx="572" cy="{y + 20}" r="5" fill="{t["series"][0] if i == 0 else acc}"/>\n'
        body += text(584, y + 25, who, 13.5, t["ink"], 700) + text(866, y + 25, tag, 12.5, t["ink"], 700, "end")
        body += text(572, y + 44, what, 12, t["ink2"])
    body += text(56, 326, L["find_result"], 13, t["ink"], 600)
    return svg(w, h, t, body, L["find_title"])


def layers(s: dict, t: dict, L: dict, lang: str) -> str:
    w, h = 900, 250
    colors = [t["series"][2], t["series"][0], t["series"][1]]
    body = heading(t, L["layers_title"], L["layers_sub"])
    for i, (tag, how, example) in enumerate(L["layers"]):
        y = 86 + i * 52
        body += rect(28, y, 844, 44, t["tile"])
        body += rect(28, y, 6, 44, colors[i], rx=3)
        body += text(50, y + 27, tag, 14, t["ink"], 700) + text(170, y + 27, how, 13, t["ink2"])
        body += text(500, y + 27, "„" + example + "“" if lang == "sl" else f"“{example}”", 13, t["ink"])
    return svg(w, h, t, body, L["layers_title"])


def contract(s: dict, t: dict, L: dict, lang: str) -> str:
    rows = L["contract"]
    w, h = 900, 96 + 44 * len(rows) + 8
    body = heading(t, L["contract_title"], L["contract_sub"])
    for i, (ok, what, clause, basis) in enumerate(rows):
        y = 84 + i * 44
        body += rect(28, y, 844, 38, t["tile"] if ok else t["tile2"])
        body += icon(50, y + 19, ok, t)
        body += text(70, y + 24, L["passes"] if ok else L["fails"], 12, t["ink2"], 600)
        body += text(160, y + 24, what, 13.5, t["ink"], 600 if not ok else 400)
        body += text(612, y + 24, clause, 12.5, t["ink2"], family=MONO)
        body += text(862, y + 24, basis, 12.5, t["ink2"], anchor="end")
    return svg(w, h, t, body, L["contract_title"])


GRAPHICS = {"hero": hero, "pipeline": pipeline, "kpis": kpis, "acts": acts_chart, "finding": finding,
            "layers": layers, "verdicts": verdicts_chart, "contract": contract}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    s = stats()
    for lang, L in TXT.items():
        for mode, t in THEMES.items():
            for name, fn in GRAPHICS.items():
                (OUT / f"{name}-{lang}-{mode}.svg").write_text(fn(s, t, L, lang), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {', '.join(GRAPHICS)} × en, sl × light, dark")
    print(json.dumps({k: v for k, v in s.items() if k != "acts"}))


if __name__ == "__main__":
    main()
