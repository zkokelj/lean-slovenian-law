# ZDR-1 Lean audit — design

Date: 2026-12-10. Status: draft for owner approval (second-reading decision included).

## Intent and why

The owner wants to build **one part** of the Slovenian-law-in-Lean idea (not the whole corpus), finish it, and **post the findings** publicly. The reactions decide what the end product becomes. A contract-checker demo (milestone M3 in `CLAUDE.md`) is a likely follow-up, so this work must leave Art. 94 in a form that demo can reuse.

The slice: **ZDR-1 (Zakon o delovnih razmerjih), NPB 14**, covering milestones M0–M2 of `CLAUDE.md`:

1. Every article (incl. lettered ones such as `217.č`) and its status as Lean data, generated from pinned PIS JSON.
2. Every internal cross-reference ("… člena tega zakona") as Lean data, with kernel-checked theorems about them.
3. Art. 94 (minimum notice periods) encoded as a Lean function with boundary tests.
4. A findings write-up that can be posted.

Success = a green `lake build` that anyone can reproduce from the pinned JSON, plus a findings document with each finding labelled by basis (`proved` / `mechanical` / `reading`).

## Goals

- Reproducible pipeline: pinned JSON (sha256) → Python → generated Lean → `lake build`.
- Kernel-checked facts: which references resolve to existing articles, and which point to repealed (`prenehal veljati`) articles. These are stated as exact theorems (e.g. "the list of references to repealed articles is exactly `[("9", "222")]`"), proved by `decide`.
- Art. 94 rule with each case's quoted Slovenian words and `decide` boundary tests.
- Findings report (`results/findings.md` + `results/findings.csv`).

## Non-goals

- Other acts, cross-act references (references into other laws in the genitive), EU law.
- Relative references ("prejšnji odstavek/člen") are **counted and reported**, not resolved into Lean (stretch only).
- An LLM reading layer over the whole act. Only Art. 94 (and any finding we post) gets a manual reading + second reading.
- Contract checker, web UI, LLM extraction (later, option 2).
- Article-specific Uradni list citations for every article. Findings cite ZDR-1 as a whole ("Uradni list RS, št. 21/13 … with amendments"); only **posted** findings get the specific amending act that gave the current wording (*my call*).
- The official PISRS token API (owner may request it; not needed for a pinned snapshot).

## Anti-goals (would make this a failure even if it builds)

- Posting a reading-only finding as "proved", or overstating a finding (e.g. calling Art. 9 → 222 "an error in law" before reading the transitional provisions).
- Dropping `napaka` elements or lettered articles.
- Any `sorry`, custom axiom, `native_decide`, or Mathlib.
- Treating NPB as authoritative: findings cite the Uradni list RS as well.
- Phrasing anything as legal advice.

## Constraints (from `CLAUDE.md`, unchanged)

- Lean 4.36.x, core only. Lean is **not installed** on the owner's Mac yet (`~/.elan` absent): install elan first.
- Python via `uv`.
- Generated Lean lives under `SlLaw/Gen/ZDR1/`, never hand-edited; regenerating from the same JSON is byte-identical.
- Code/docs in English; legal quotes verbatim Slovenian.

## Approaches considered

1. **ZDR-1 Lean audit (chosen).** Base for everything else; findings are about real law.
2. Contract-checker demo on Art. 94 only. Product-like demo, but findings concern an invented contract. Deferred as follow-up.
3. History of ZDR-1 across all 15 NPB versions. Novel but more PIS fetching and parsing risk, less Lean. Not now.

Owner picked 1, with 2 maybe later.

## Design

### Pipeline

```
data/raw/zdr1_npb14.json (+ SHA256SUMS)
  → tools/parse.py      PIS elements → article tree JSON (data/derived/zdr1_tree.json)
  → tools/refs.py       internal references (citing article, paragraph, cited article, cited paragraph?)
  → tools/gen_lean.py   SlLaw/Gen/ZDR1/{Articles,Refs}.lean
  → lake build          kernel theorems
  → tools/report.py     results/findings.{md,csv}
```

Python tools are a `uv` project with `pytest` golden tests.

### Parser rules

- Normalise ` ` to space; strip inline HTML before matching.
- Article header = `clen` element matching `^N(.x)? člen` where `x` may be `a`–`ž` incl. `č`. Following `clen` element in parentheses is the title. `<div>(prenehal veljati)</div>` sets status `repealed`.
- Paragraphs from `odstavek` with `(n)` prefix; unnumbered `odstavek` = single paragraph. `alinea_za_odstavkom` and `stevilcna_tocka` attach to the current paragraph. `napaka` text attaches to the current paragraph (whitespace-only `napaka` is kept in raw but contributes no text).
- Headings (`poglavje`, `oddelek`, `pododdelek`, `odsek`) recorded as hierarchy, not articles.
- Preamble (`opozorilo`, `npb`, amendment list before Art. 1, elements 0–20) is tagged as **not part of ZDR-1's articles**. The JSON ends at Art. 230 (element 1595); it contains **no** transitional provisions of amending acts.
- Note for the Art. 9 finding: Art. 229(2) (element 1589) refers to Arts. 218–223 of the **old** ZDR (Uradni list RS, št. 42/02, 103/07), not to ZDR-1's own Arts. 218–223. It does not explain the Art. 9(3) → 222 reference.

### Reference extraction

- Must expand **lists**: "v primerih iz 33., 54., 59., 94., … in 222. člena tega zakona" yields one reference per number. A naive regex catches only the last; the brief's "158" was likely from that and is **not** the golden number. The new golden count is whatever the list-aware extractor finds, verified by a manual spot check of ~20 references.
- Captures cited paragraph when present ("prvega odstavka 31. člena tega zakona").
- Must expand **ranges**: "126. do 130., 133. do 135. in 137. člena tega zakona" (element 296) yields 126–130, 133–135, 137. Lettered articles inside a range (e.g. a `.a` between endpoints) are not added implicitly; record this rule.
- Internal references come in two kinds, kept as separate lists and theorems (*my call*, so the headline number is unambiguous):
  - `explicit`: followed by "tega zakona".
  - `penalty`: references in the penalty articles' parenthesised citations without "tega zakona", e.g. "(151. in 152. člen)", "(tretji odstavek 66. člena, 159. člen, …)" (elements ~1500–1521). Internal by context.
  The headline finding reports both counts separately.
- References naming another act are external. References naming another act are counted and listed separately, not resolved.
- Relative references counted per article.

### Lean

```
SlLaw/Kernel/Basic.lean      ArtId, Status, Article, Ref (hand-written, small)
SlLaw/Gen/ZDR1/Articles.lean zdr1Articles : List Article  (id, title, status)
SlLaw/Gen/ZDR1/Refs.lean     zdr1Refs : List Ref
SlLaw/Audit/ZDR1.lean        theorems by decide:
  - zdr1_refs_resolve       every ref names an existing article
  - zdr1_refs_to_repealed   the list of refs to repealed articles = exact list
  - zdr1_article_count      count = golden number
SlLaw/Rules/ZDR1/Art94.lean  minNotice, maxAgreedByEmployee, quoted words, boundary tests
```

If `decide` hits recursion/heartbeat limits on lists of this size, use `decide` on a `Bool` function with `by rfl`/`Nat.decEq` style evaluation, or split the list. No `native_decide`.

### Art. 94

As in `docs/lean-sketches.md` §4, with:
- Sectoral collective agreement over 25 years as an **explicit parameter** (`Option Nat`, clamped to ≥ 60), not a hidden default.
- Completed years as `Nat`; boundaries tested at 0, 1, 2, 3, 16, 17, 24, 25, 26.
- The "nad 25 let" boundary (does 25 completed years give 60 or 80?) decided by reading the wording, recorded with a second reading.
- Each case carries its quoted Slovenian sentence, including the two `napaka` sentences.

### Findings report

Candidate findings (each with basis, citation incl. Uradni list RS, quote):

| Finding | Basis |
|---|---|
| All internal references resolve to existing articles (count N) | proved |
| Art. 9(3) lists Art. 222, which is marked `prenehal veljati` | proved (that the ref exists and the target is repealed); its *meaning* is reading, after reading the amending act that repealed Art. 222 (likely PZ-F, Uradni list RS, št. 33/16). That act is fetched once from PIS and pinned with its sha256 in `data/raw/` (*my call*: one extra polite fetch) |
| PIS tags operative law text in Art. 94(2)/(3) (incl. the 60-day cap) as `napaka` | mechanical |
| Art. 94(3) notice curve: plateau at 60 days from ~17 years, jump to 80 after 25 | proved (from the encoded function) + reading (the encoding matches the text) |
| Counts: articles, lettered articles, repealed articles, relative refs, external refs | mechanical |

Whatever else the extraction surfaces goes in the same table. A finding with no second reading is not posted.

Second reading (owner decision): reading 1 is written in this session; reading 2 is done by a **fresh Claude session** (subagent) that gets only the finding's question, the quoted law text and pinned sources, never reading 1's verdict. A finding is a posting candidate only if both readings agree; the **owner signs off** each finding before it is posted. Every posted finding is also checked against the Uradni list RS text, since NPB is unofficial. Readings are recorded in `data/reading/*.jsonl` (one line per reading: finding id, reader, quoted text, verdict, notes).

Output: `results/findings.md` (postable prose + table) and `results/findings.csv`. Where/how to post is the owner's call afterwards.

## Left to the builder

- Exact Lean data representation and module splitting for build speed.
- Python module boundaries, test layout.
- Whether to extract paragraph-level refs into Lean now or keep them in JSON only (article-level is required).
