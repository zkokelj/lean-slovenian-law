"""Numbers, periods, hours and dates in Slovenian contract words.

Used to compare a value read from a contract with the words it was read from. The readers return
every quantity they find, so that a quote with two of them is noticed, and raise `ParseProblem`
where the words are of a kind they know they cannot read ("mesec in pol"). Words they do not know
give no quantity at all; the caller must treat that as a problem too, never as agreement.
"""
import re
from fractions import Fraction


class ParseProblem(ValueError):
    """The words cannot be read as one definite value."""


# --- numbers ----------------------------------------------------------------------------------

_SMALL = {
    1: "en ena eno enega enem enemu enim eni ene", 2: "dva dve dveh dvema", 3: "tri trije treh trem tremi",
    4: "štiri štirje štirih štirim štirimi",
}
_STEMS = {
    5: ("pet", "pet"), 6: ("šest", "šest"), 7: ("sedem", "sedm"), 8: ("osem", "osm"), 9: ("devet", "devet"),
    10: ("deset", "deset"), 11: ("enajst",) * 2, 12: ("dvanajst",) * 2, 13: ("trinajst",) * 2,
    14: ("štirinajst",) * 2, 15: ("petnajst",) * 2, 16: ("šestnajst",) * 2, 17: ("sedemnajst",) * 2,
    18: ("osemnajst",) * 2, 19: ("devetnajst",) * 2, 20: ("dvajset",) * 2, 30: ("trideset",) * 2,
    40: ("štirideset",) * 2, 50: ("petdeset",) * 2, 60: ("šestdeset",) * 2, 70: ("sedemdeset",) * 2,
    80: ("osemdeset",) * 2, 90: ("devetdeset",) * 2, 100: ("sto",) * 2,
}
_ONES = {1: "ena", 2: "dva", 3: "tri", 4: "štiri", 5: "pet", 6: "šest", 7: "sedem", 8: "osem", 9: "devet"}
_PREFIXES = {"eno": 1, "dvo": 2, "tri": 3, "štiri": 4}  # as in "enomesečni"


def number_words() -> dict[str, int]:
    out = {w: n for n, ws in _SMALL.items() for w in ws.split()}
    stems = dict(_STEMS)
    for tens in range(20, 100, 10):
        for one, word in _ONES.items():
            stems[tens + one] = (f"{word}in{_STEMS[tens][0]}",) * 2
    for n, (base, oblique) in stems.items():
        out[base] = n
        for ending in ("ih", "im", "imi"):
            out[oblique + ending] = n
    return out


_WORDS = number_words()
_ALT = "|".join(sorted(_WORDS, key=len, reverse=True))
_WORD = rf"(?:sto\s+(?:{_ALT})|{_ALT})"
_DIGITS = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?"
_NUM = rf"(?<![\w.,-])(?:{_DIGITS}|{_WORD})(?!\w)"
_GLOSS = rf"\s*\(\s*(?:z\s+besedo:?\s*)?(?P<gloss>{_DIGITS}|{_WORD})\s*\)"


def _value(token: str) -> Fraction:
    token = re.sub(r"\s+", " ", token.lower())
    if token[0].isdigit():
        return Fraction(token.replace(".", "").replace(",", "."))
    if token.startswith("sto "):
        return Fraction(100 + _WORDS[token[4:]])
    return Fraction(_WORDS[token])


# --- quantities with a unit ----------------------------------------------------------------------

_UNITS = [
    ("workDays", r"delovn(?:i|a|e|ih|im|imi|ega|em)\s+(?:dnevi|dneva|dneh|dnevih|dni|dnevom|dan)"),
    ("months", r"mesec\s+dni"),
    ("days", r"(?:koledarsk(?:i|a|e|ih|im|imi|ega|em)\s+)?(?:dnevi|dneva|dneh|dnevih|dni|dnevom|dan)"),
    ("weeks", r"(?:tednov|tednih|tednom|tedni|tedna|tedne|tednu|teden)"),
    ("months", r"(?:mesecev|mesecih|meseca|mesece|meseci|mesecem|mesecu|mesec)"),
    ("years", r"(?:letih|letoma|letom|leta|leto|leti|letu|let)"),
    ("hours", r"(?:urah|urami|urama|ure|uri|uro|ura|ur)"),
    ("minutes", r"(?:minutah|minute|minuti|minuto|minuta|minut)"),
]
_ADJECTIVES = {"dnevn": "days", "tedensk": "weeks", "mesečn": "months", "letn": "years", "urn": "hours"}
_HALF = re.compile(r"\bin\s+pol\b|\bpoldrug|\bpol\b|\bpollet", re.I)
_JOIN = rf"(?P<before>{_NUM})\s*(?:do|–|-|—|ali|oziroma|oz\.|in|/|,)\s*$"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def quantities(text: str) -> list[tuple[Fraction, str, int, int]]:
    """Every number with a unit, as (number, unit, start, end), in order of place."""
    t = _clean(text)
    if _HALF.search(t):
        raise ParseProblem("a half is not read")
    found: list[tuple[Fraction, str, int, int]] = []
    taken: list[tuple[int, int]] = []

    def add(value, unit, start, end):
        if any(s < end and start < e for s, e in taken):
            return
        taken.append((start, end))
        found.append((value, unit, start, end))

    for unit, pattern in _UNITS:
        for m in re.finditer(rf"(?P<num>{_NUM})(?:{_GLOSS})?\s*(?:{pattern})(?!\w)", t, re.I):
            value = _value(m["num"])
            if m["gloss"] and _value(m["gloss"]) != value:
                raise ParseProblem(f"the number and the words in brackets differ: {m.group(0)!r}")
            add(value, unit, m.start(), m.end())
    for m in re.finditer(r"(?<!\w)mesec\s+dni(?!\w)", t, re.I):  # "mesec dni" = one month
        add(Fraction(1), "months", m.start(), m.end())
    prefixes = {**_WORDS, **_PREFIXES}
    glued = "|".join(sorted(prefixes, key=len, reverse=True))
    for stem, unit in _ADJECTIVES.items():
        for m in re.finditer(rf"(?<![\w.,-])(?:(?P<d>\d+)\s*-?\s*|(?P<w>{glued}))\s?{stem}\w+", t, re.I):
            if m["d"] and stem == "letn" and "-" not in m.group(0):
                continue  # "20 letnega dopusta" is not twenty years
            value = Fraction(int(m["d"])) if m["d"] else Fraction(prefixes[m["w"].lower()])
            add(value, unit, m.start(), m.end())
    for value, unit, start, _ in list(found):  # "30 do 60 dni": the first number has the same unit
        left, u = start, unit
        while (j := re.search(_JOIN, t[:left], re.I)) and not any(s <= j.start() < e for s, e in taken):
            add(_value(j["before"]), u, j.start(), j.end("before"))
            left = j.start()
    return sorted(found, key=lambda q: q[2])


def durations(text: str) -> list[tuple[int, str]]:
    """The periods in days, working days, weeks, months or years, without repeats."""
    out: list[tuple[int, str]] = []
    t = _clean(text)
    found = quantities(t)
    for m in re.finditer(r"(?<![\w.,-])\d+(?:,\d+)?(?![\w.])", t):  # "30 dni, za delodajalca pa 15"
        if found and not any(s <= m.start() < e for _, _, s, e in found):
            raise ParseProblem(f"the number {m.group(0)} has no unit")
    for value, unit, _, _ in found:
        if unit in ("hours", "minutes"):
            continue
        if value.denominator != 1:
            raise ParseProblem("a period with a fraction is not read")
        if (int(value), unit) not in out:
            out.append((int(value), unit))
    return out


def has_duration(text: str) -> bool:
    """Whether the words hold any period at all, readable or not."""
    try:
        return bool(durations(text))
    except ParseProblem:
        return True


# --- hours per period -------------------------------------------------------------------------------

_AFTER = {
    "day": r"na\s+dan|dnevno|v\s+dnevu", "week": r"na\s+teden|tedensko|v\s+tednu|delovni\s+teden",
    "month": r"na\s+mesec|mesečno|v\s+mesecu", "year": r"na\s+leto|letno|v\s+letu",
}
_BEFORE = {"day": r"dnevn\w+", "week": r"tedensk\w+", "month": r"mesečn\w+", "year": r"letn\w+"}


def hours(text: str, period: str) -> set[int]:
    """The numbers of hours per `period` (day, week, month, year), in minutes."""
    t = _clean(text)
    qs = [q for q in quantities(t) if q[1] in ("hours", "minutes")]
    merged: list[tuple[Fraction, int, int]] = []
    for value, unit, start, end in qs:
        if unit == "minutes" and merged and re.fullmatch(r"\s*(?:in|,)?\s*", t[merged[-1][2]:start]):
            total, s, _ = merged.pop()
            merged.append((total + value, s, end))
        else:
            merged.append((value * 60 if unit == "hours" else value, start, end))
    named: list[str | None] = []
    for k, (_, start, end) in enumerate(merged):
        stop = merged[k + 1][1] if k + 1 < len(merged) else len(t)
        after = [(m.start(), p) for p, rx in _AFTER.items()
                 if (m := re.match(rf"\W*(?:{rx})(?!\w)", t[end:stop], re.I))]
        begin = merged[k - 1][2] if k else 0
        before = [(m.start(), p) for p, rx in _BEFORE.items()
                  for m in re.finditer(rf"(?<!\w){rx}", t[begin:start], re.I)]
        named.append(min(after)[1] if after else max(before)[1] if before else None)
    for k in range(len(named) - 2, -1, -1):  # "36 do 40 ur na teden"
        if named[k] is None and re.fullmatch(r"\s*(?:do|–|-|—|ali|oziroma|oz\.|/)\s*", t[merged[k][2]:merged[k + 1][1]]):
            named[k] = named[k + 1]
    out = set()
    for (value, _, _), p in zip(merged, named):
        if p == period:
            if value.denominator != 1:
                raise ParseProblem("hours that are not whole minutes")
            out.add(int(value))
    return out


# --- service, dates, days --------------------------------------------------------------------------

_INEXACT = re.compile(r"(?<!\w)(?:več|manj|nad|pod|preko|prek|najmanj|največ|vsaj|približno|okoli|skoraj|okrog)(?!\w)", re.I)


def service(text: str) -> tuple[int, bool]:
    """Completed years of service, and whether service exceeds them."""
    t = _clean(text)
    if re.search(r"\bše\s+ni(?:sta)?\s+bil[ao]?\s+zaposlen", t, re.I):
        return 0, False
    if _INEXACT.search(t):
        raise ParseProblem("the length of service is not exact")
    qs = durations(t)
    units = [u for _, u in qs]
    if not qs or len(set(units)) != len(units):
        raise ParseProblem("no single length of service")
    d = {u: n for n, u in qs}
    if set(d) - {"years", "months", "days"}:
        raise ParseProblem("service is read only in years, months and days")
    days, months = d.get("days", 0), d.get("months", 0)
    if days >= 28:
        raise ParseProblem("a number of days that may be a month or more")
    total = 12 * d.get("years", 0) + months
    return total // 12, total % 12 > 0 or days > 0


_MONTH_RX = [r"januar\w*", r"februar\w*", r"marec|marca|marcu", r"april\w*", r"maj\w*", r"junij\w*", r"julij\w*",
             r"avgust\w*", r"septemb\w+", r"oktob\w+", r"novemb\w+", r"decemb\w+"]


def dates(text: str) -> list[tuple[int, int, int]]:
    """Dates as (year, month, day), as written: whether the date exists is for Lean to say."""
    t = _clean(text)
    found = [(m.start(), (int(m[3]), int(m[2]), int(m[1])))
             for m in re.finditer(r"(?<!\d)(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})(?!\d)", t)]
    for n, rx in enumerate(_MONTH_RX, start=1):
        found += [(m.start(), (int(m[2]), n, int(m[1])))
                  for m in re.finditer(rf"(?<!\d)(\d{{1,2}})\.\s*(?:{rx})\s+(\d{{4}})(?!\d)", t, re.I)]
    out = []
    for _, d in sorted(found):
        if d not in out:
            out.append(d)
    return out


def _ordinals() -> dict[str, int]:
    out = {"prvega": 1, "drugega": 2, "tretjega": 3, "četrtega": 4, "petega": 5, "šestega": 6, "sedmega": 7,
           "osmega": 8, "devetega": 9, "desetega": 10}
    for n in [*range(11, 21), 30]:
        out[_STEMS[n][0] + "ega"] = n
    for one, word in _ONES.items():
        out[f"{word}indvajsetega"] = 20 + one
    out["enaintridesetega"] = 31
    return out


_ORDINALS = _ordinals()


def day_of_month(text: str) -> int:
    """The day in "do 18. dne v mesecu"."""
    t = _clean(text)
    words = "|".join(sorted(_ORDINALS, key=len, reverse=True))
    days = {int(m[1]) for m in re.finditer(r"(?<![\d.])(\d{1,2})\.(?!\s*\d)(?!\s*(?:člen|odstav|toč))", t)}
    days |= {_ORDINALS[m[1].lower()] for m in re.finditer(rf"(?<!\w)({words})\s+(?:dne|v\s+mesecu)(?!\w)", t, re.I)}
    if len(days) != 1:
        raise ParseProblem("no single day of the month")
    return days.pop()


def months_after(text: str) -> int | None:
    """0 if pay is due in the month it is for, 1 if in the next one, None if the words do not say."""
    t = _clean(text)
    past = re.search(r"za\s+(?:pretekli|prejšnji|predhodni|minuli)\s+mesec", t, re.I)
    current = re.search(r"za\s+(?:tekoči|isti)\s+mesec", t, re.I)
    nxt = re.search(r"naslednjega\s+meseca|v\s+naslednjem\s+mesecu|prihodnjega\s+meseca", t, re.I)
    if past and nxt or past and current:
        raise ParseProblem("it is not clear for which month the pay is due")
    if past:
        return 1
    if nxt:
        return 1
    return 0 if current else None


_WEEK = ["ponedelj", "tor", "sred", "četrt", "pet", "sobot", "nedelj"]


def weekdays(text: str) -> int:
    """Working days a week."""
    t = _clean(text)
    found = set()
    for value, unit, start, end in quantities(t):
        if unit in ("days", "workDays") and re.match(
                r"\s*(?:na\s+teden|v\s+tednu|tedensko|delovni\s+teden|delovnik)", t[end:], re.I):
            found.add(int(value))
    names = r"(ponedelj\w+|tork\w+|sred\w+|četrt\w+|petk\w+|sobot\w+|nedelj\w+)"
    for m in re.finditer(rf"od\s+{names}\s+do\s+{names}", t, re.I):
        a, b = (next(i for i, s in enumerate(_WEEK) if m[g].lower().startswith(s)) for g in (1, 2))
        found.add((b - a) % 7 + 1)
    if len(found) != 1:
        raise ParseProblem("no single number of working days a week")
    return found.pop()


_REFERENCE = re.compile(r"\bZDR-1\b|\bzakon\w*|\bkolektivn\w+\s+pogodb\w*|\bsplošn\w+\s+akt\w*|\bpravilnik\w*", re.I)


def is_reference(text: str) -> bool:
    """Whether the words name a law, collective agreement or general act of the employer."""
    return bool(_REFERENCE.search(_clean(text)))
