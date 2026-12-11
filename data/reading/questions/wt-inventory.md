# ZDR-1 Arts. 142–165: rule inventory

**Task:** Read ZDR-1 Arts. 142 to 165 (including lettered articles such as 142.a) paragraph by paragraph and list every rule each paragraph states. Classify each rule with one of the kinds below. Every site in the list must appear in at least one entry. A paragraph that states more than one rule gets one entry per rule. Where a rule is an exception to another rule, say which rule, and quote the words that create the exception.

Work from the source text only.

## Kinds

- `floor`: a minimum on a quantity (hours, minutes, days, weeks).
- `ceiling`: a maximum on a quantity.
- `coupling`: a limit on a sum of several quantities (for example, quantities that must fit together inside a fixed period).
- `exception`: a rule that replaces or lifts another rule in a stated case.
- `definition`: a definition or a counting rule that other rules depend on.
- `out-of-model`: a rule that cannot be stated as a fixed limit on totals over a case. Give `reason`, one of:
  - `average`: stated as an average over a reference period;
  - `schedule`: depends on a schedule, roster or time-of-day window;
  - `open-standard`: depends on an open-textured standard;
  - `procedural`: a procedural or information duty;
  - `deviation`: lets a law, collective agreement or contract provide otherwise;
  - `other:<text>`: any other reason, explained.
- `non-numeric`: a rule with no quantity.

## Output

One JSON line:

```
{"finding": "wt-inventory", "reader": "reading-2", "entries": [{"site": "...", "kind": "...", "reason": "...", "quote": "...", "notes": "..."}, ...]}
```

- `site`: `"<article>(<paragraph>)"`, or `"<article>"` for an article with a single paragraph, exactly as in the site list.
- `quote`: verbatim Slovenian words from that site's text (the paragraph, its indents, and any text that follows the indents).
- `reason`: required for `out-of-model`; otherwise leave it out.
- `notes`: optional, in English: the quantity, its figure and unit, the condition under which the rule applies, and anything ambiguous.

## Sites (85)

- 142(1)
- 142(2)
- 142(3)
- 142.a(1)
- 142.a(2)
- 142.a(3)
- 142.a(4)
- 142.a(5)
- 142.a(6)
- 143(1)
- 143(2)
- 143(3)
- 143(4)
- 144(1)
- 144(2)
- 144(3)
- 144(4)
- 144(5)
- 145
- 146(1)
- 146(2)
- 147(1)
- 147(2)
- 147(3)
- 148(1)
- 148(2)
- 148(3)
- 148(4)
- 148(5)
- 148(6)
- 148(7)
- 148(8)
- 148(9)
- 149(1)
- 149(2)
- 150(1)
- 150(2)
- 151(1)
- 151(2)
- 151(3)
- 151(4)
- 151(5)
- 152(1)
- 152(2)
- 153
- 154(1)
- 154(2)
- 154(3)
- 154(4)
- 154(5)
- 155(1)
- 155(2)
- 156(1)
- 156(2)
- 156(3)
- 157
- 158(1)
- 158(2)
- 158(3)
- 158(4)
- 158(5)
- 159(1)
- 159(2)
- 159(3)
- 159(4)
- 160(1)
- 160(2)
- 160(3)
- 160(4)
- 160(5)
- 161(1)
- 161(2)
- 161(3)
- 162(1)
- 162(2)
- 162(3)
- 162(4)
- 162(5)
- 162(6)
- 163(1)
- 163(2)
- 163(3)
- 163(4)
- 164
- 165

## Source

`data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14, sha256 `8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6`). Paragraphs, indents and trailing text are elements in document order; elements tagged `napaka` hold real text that belongs to the preceding paragraph.
