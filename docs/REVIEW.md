# Project review, 27 December 2026

> This describes commit `d83a94a`. Several problems below have been fixed since; `docs/STATUS.md` has the current state.

Reviewed at commit `d83a94a` (main). "Verified" means I ran it or compared it with the pinned texts for this review. Estimates and judgements are marked as such. Findings about references are candidates to review, not legal conclusions.

## Verdict

The Lean side is sound and reproducible: the build passes, there are no `sorry`, custom axioms, `native_decide` or Mathlib, and regenerating from the pinned data changes nothing. The weak point is the step before Lean. The Python parser and extractor lose or misread some text, and Lean then proves statements about the wrong data. In one case the published theorems say an article does not exist when it does (problem 1).

The corpus is far ahead of the product. The contract checker, which is the first goal, handles two hand-made contracts, six fields and Art. 94 only. The best next work is to fix the parser problems below, then put the effort into the checker.

## Milestones

| Milestone | Result | Evidence |
|---|---|---|
| M0 Setup, pinned data | Done, except the official API token | `lake build` passes; every file in `SHA256SUMS` matches (test). `docs/STATUS.md` still lists the token as awaited |
| M1 ZDR-1 in Lean | Done | 243 articles; `zdr1_refs_resolve` is proved by `decide`; the Art. 94 `napaka` sentences are kept; regeneration is byte-identical. The count is 229 references, not the 158 first planned; `data/README.md` explains why |
| M2 Art. 94 | Done, with two legal gaps | Function, quotes, boundary examples and a second reading exist. See problem 4 |
| M3 Contract checker | Done as specified, on examples only | The clean contract passes; the planted one fails exactly the three planted checks. Extraction was by hand |
| M4 Wider corpus | Structure largely done; readings barely started | 2,079 acts. 69 reference candidates read twice, 777 waiting. No typed rules outside ZDR-1. No EU layer |

## Counts

I recomputed these from `data/raw/` with the project's parser: 2,079 acts, **63,354 articles**, 177,459 paragraphs, 54,789 internal + 5,298 cross-act + 25,584 relative = 85,671 references. Counting `theorem` lines gives 29,160. All match the README image text and tables.

The README badge (53,100 articles, line 13) is **wrong**. It dates from the 747-act stage (53,086 articles, commit `69d8a81`). The message of `ff0e4a9` says the badges were updated, but its diff does not touch them.

## What the theorems prove

- Most of the 29,160 theorems are generated, and the generator writes both the data and the expected answer (`gen_lean.py`, `render_facts`). The docstring there says so. Counts and "not in force" lists are consistency checks, not independent evidence.
- The resolution theorems do real work: the kernel checks that each extracted reference points at an article in the extracted list, or that none has that id.
- No theorem says that extraction is complete or correct. `results/findings.md` states this clearly; the README does not.
- 16,705 theorems (57%) belong to the 1,285 treaty ratifications, and 1,279 of those acts have no internal reference at all. Their reference theorems are about empty lists. The theorem count is therefore a poor headline number.
- The hand-written lemmas in `SlLaw/Kernel/` and the working-time theorems are genuine proofs. The working-time ones are about the encoding, and are labelled that way.
- An axiom audit over every theorem in the build found only Lean's standard `propext`, `Quot.sound` and `Classical.choice`.

## Confirmed problems, most serious first

### 1. Four real articles are lost, and Lean "proves" one does not exist

`tools/sltools/parse.py:12` does not accept a space before the letter ("25. a člen") or a letter before the dot ("5a. člen"). The header is then treated as a title (`parse.py:213-214`) and the article's text joins the previous article.

| Lost article | Effect |
|---|---|
| ZLPP 25.a | Text merged into Art. 25. `zlpp_refs_unresolved` (`SlLaw/Gen/ZLPP/Facts.lean:26`) lists 23 → 25.a as missing, and `CrossRefs.lean:12549` does the same for ZZLPPO 30 |
| ZZZPB 35.b | Struck article gone; "35. b člen" became the title of Art. 36 (`Articles.lean:72`) |
| ZZZPB 66.a | Text merged into Art. 66; "66. a člen" became the title of Art. 67 (`Articles.lean:125`) |
| ZPOPSR 5.a | Text merged into Art. 5 |

The no-gaps test (`tests/test_parse.py:132`) compares whole numbers only, so it cannot see a lost lettered article.

**Fix:** accept both spellings. Add a test that every unquoted `clen` element that looks like a header becomes an article, and that no title looks like a header.

### 2. A value in the contract data is not checked against its quote

`check_quotes` (`tools/sltools/contract.py:131`) checks that the quote is in the clause, not that the value matches the quote. I changed the planted contract's employee notice from 90 to 45 and kept the quote "… 90 dni". Validation passed, and both the 60-day cap failure and the contradiction disappeared.

This matters most once an LLM fills the schema. The README line "Quotes are checked word for word, and Lean decides the rest" hides the gap.

**Fix:** parse the number, unit or date out of the quote (digits and Slovenian number words) and reject a mismatch. If it cannot be parsed, mark the field for human review.

### 3. New hires get no minimum-notice check

A contract that does not state years of service gets `notStated` for both minimum checks. I set both notices to 1 day in the clean contract and removed the service field: **nothing failed**. Most new contracts will not state past service, so this is the normal case. No service length gives a statutory minimum below 15 days for these two cases.

A flat notice that passes at signing can also fall short later. The report says so in general terms but not when.

**Fix:** without stated service, check against the 15-day floor. For a flat employer notice, report the service length at which it stops being enough.

### 4. Two legal assumptions are missing from the checker's report

- **Collective agreements.** ZDR-1 Art. 9(3) lets a collective agreement "določi tudi drugače" in the cases of Art. 94. The model uses a sectoral agreement only above 25 years (`Art94.lean:28`), and neither the rule nor the contract report mentions 9(3). A notice that is lawful under a collective agreement could be reported as a failure. The command line also has no way to pass the `sectoral` value that Lean accepts.
- **The two-day increase.** The model counts completed years beyond the second, so 10 years gives 46 days. The other reading counts every completed year and gives 50. The two differ from just over 2 years up to 16. `Art94.lean:44` says a lawyer should confirm this, but the contract report and README give 46 days with no caveat.

**Fix:** add an "applicable collective agreement" field (stated, none, unknown) and word the result accordingly. Show both figures until a lawyer decides.

### 5. Repealed articles are recorded as in force

An article's status comes only from a marker in the title position that matches one of three exact strings (`parse.py:19`, `:151`). 46 articles are missed: 21 in ZVCP-1, 16 in ZPlaP, 9 elsewhere. The forms are:

- every paragraph is marked repealed (ZVCP-1 32, ZJF 9.č);
- a doubled marker, "(prenehal veljati), (prenehal veljati)" (ZPlaP);
- a variant, "(črta)" (ZDavP-2 150), or a missing bracket (ZS 23).

At least 4 internal and 13 cross-act references to them count as resolved. For example, six budget acts (ZIPRS) cite ZJF 9.č, and none of those references is on the candidate list.

**Fix:** accept the variants, and derive "not in force" when every paragraph is.

### 6. The README overstates how complete the references are

README lines 7, 47 and 146 say "every … cross-reference", "finds every internal reference" and "All 85,671 references extracted".

- 25 of 37,225 references worded "… člen… tega zakon…" are missed because of spacing or typos: "297. a člena", "43.členom", "16. in 18 člena", "tega zakon" (`refs.py:26`, `:34`).
- About 4,800 article mentions name no act and are dropped without a record. In a random sample of 40, I judged about 17 to be internal ("drugega odstavka 161. člena", ZVO-2 170). That suggests roughly 1,300 to 2,800 missed internal references. The rest are mostly amending instructions or lists that belong to another act.

**Fix:** write every unlinked mention to a CSV with a reason, publish the coverage figure, and change the wording to "every reference our patterns recognise".

### 7. Paragraph numbers are positions, not the printed numbers

Lean looks up paragraph *n* by position (`SlLaw/Kernel/Paragraphs.lean:21`); the parser's printed number is dropped. In 156 articles of 95 acts the two differ, because PIS splits a paragraph or prints an unnumbered one. In ZGD-1 Art. 57, printed (2) is the third entry. 141 references point into such articles.

I compared both methods for all internal references. **No published finding is wrong today**, but this is luck, and a contract rule citing a paragraph could hit it.

**Fix:** carry the printed number into Lean and look up by it. Flag articles where the numbers repeat or skip.

### 8. Paragraphs cited in other acts are never checked

`XRef` stores `citedPar` (`SlLaw/Kernel/XRefs.lean:14`), but no theorem uses it. My script found 18 cross-act references to a paragraph that is not there and 35 to one that is not in force. Examples: ZIUOOPE 52 cites ZSV 15(3), but ZSV 15 has one paragraph; ZF 55 cites ZDT-1 52(2), which is repealed. Some will be intentional, as in transitional rules.

In addition, about 2,400 phrases naming several paragraphs ("prvi in tretji odstavek") lose the paragraph numbers.

**Fix:** reuse the internal paragraph check for cross-act references, and store a list of paragraphs per reference.

### 9. No CI, and stale documents

- There is no `.github/` folder. Nothing runs the tests or build on a pull request.
- README lines 141 and 341 say reading real contracts with two LLMs is "in progress". PR #9 was closed and the work is parked.
- `docs/STATUS.md:5` describes 61 further acts, and line 213 says 16 dangling references. The reviewed number is 14.
- `SlLaw/Audit/OZ.lean:11` says relative references "are not extracted yet". They are.

### 10. `private/` is not in `.gitignore`

The ignore rule for `private/` and `.env` exists only on the parked extraction branch. On main, a real contract saved there would be picked up by `git add -A` in a public repository. Nothing is tracked there now.

**Fix:** add both lines to `.gitignore` on main today.

## Rules checked against the text

- **Art. 94:** all branches and boundaries (0, 1, 2, 3, 17, 25 and just over 25 years) match the quoted text, apart from the points in problem 4.
- **Working time:** I compared the encoded rules for Arts. 143, 144, 155 and 156 with the pinned text and found no wrong figure.
- **Weekly rest (Art. 156):** the strict weekly floor is an owner decision. It is harmless in the pilot. Revisit it before the checker uses it, because 156(3) allows a 14-day average and the strict rule would flag lawful schedules.
- **Not connected:** the working-time and leave rules are not used by the contract checker. Probation length is extracted, but the six-month limit in Art. 125(2) is not checked.

## Build, size, tests

| Item | Result |
|---|---|
| Python tests | 187 passed in 159 s, in a clean clone |
| `lake build`, existing cache | Passed, 16,686 jobs, 11 s |
| `lake build`, clean clone | Passed, 16,686 jobs, 9 min 27 s, while other checks were running (`STATUS.md` says about 5 minutes) |
| Regeneration | No differences after `gen_lean` and `contract` |
| Size | 255 MB tracked (223 MB raw JSON), 64 MB `.git`, 1.7 GB `.lake` |

The code is readable, with small modules and good comments on odd source texts. Weak spots:

- The "up to date" tests rerun the same parser, so they catch stale files but not parsing errors.
- `min_notice` exists in both Python and Lean. The kernel catches a difference only for the contracts it is given; the Python test compares a handful of values.
- The contract reader accepts only Markdown with `## N. člen` and one-line `(1) …` paragraphs. Notice must be a whole number of days, so "en mesec" or "v skladu z ZDR-1" does not fit.

## Improvements in priority order

Size: S is up to a day, M a few days, L more than a week, for one person.

| # | Improvement | Size | Why |
|---|---|---|---|
| 1 | Fix problems 1, 5 and 10, the badge and stale text; regenerate | S | Removes false published statements and a privacy risk |
| 2 | Add CI: tests on every PR, cached `lake build`, a check for `sorry` and axioms | S | Protects what already works |
| 3 | Make the checker useful for a normal contract: value-against-quote check, 15-day floor, collective agreement field, months and "per ZDR-1" notice | M | Closes problems 2 to 4; this is the first product goal |
| 4 | Connect rules that already exist or are simple: probation (125), weekly hours (143), leave (159), pay day (134) | M | Most of the reading is done; more checks per contract |
| 5 | Have a lawyer confirm the Art. 94 readings and the 14 dangling references, against the Uradni list | S for us | Nothing has had legal review; needed before users or publicity |
| 6 | Reopen LLM extraction after 3 and 4, tested on 10 to 20 anonymised contracts with known answers | L | Without it the checker cannot take a real contract. Parking it was reasonable while the schema was this small |
| 7 | Report unlinked mentions and coverage; add cross-act paragraph checks and printed paragraph numbers | M | Closes problems 6 to 8 and gives new candidates |
| 8 | Read the 777 waiting candidates, operative provisions first and transitional ones last | L | Turns the corpus into the "errors in law" report |
| 9 | Independent parser check: compare a sample of acts with the OPSI XML or lexifina/slovenia-law | M | Only a second source can catch what the parser misses |

Hold off on adding more acts, such as decrees, until 1, 7 and 9 are done. An EU layer is a possible later step; it was not researched here.

## Not checked

- Nothing was compared with the Uradni list RS or fetched from PIS, so I cannot confirm that the pinned texts are current. In the local PIS index, all but 14 of 2,093 acts are in the corpus: 11 official consolidated texts and 3 with no text, as `STATUS.md` says.
- I did not redo the 69 double readings, or read the 777 waiting candidates.
- I did not check the remaining working-time articles or the vendored logic kernel line by line, or the parked extraction code.
- I searched all non-ratification acts for lost headers, within each act's own number range. For the 1,285 ratifications I checked counts only.
- The estimate in problem 6 rests on 40 samples judged by one reader. The lists in problem 8 come from a review script and have not been read.
- This is not a legal review.
