# Slovenian law in Lean 4 — project starter

Starter kit for a project that (1) formalises Slovenian law in Lean 4, in the spirit of `lexifina/lean-us-law`, and (2) builds a contract-to-Lean checker that tests a contract's invariants against the law and against itself.

Status: implementation done for the ZDR-1 NPB 14 audit (milestones M0–M2) and for a pilot on ZDR-1 Arts. 142–165 (working time, rest and leave). The findings in `results/findings.md` are candidates pending owner review and a check against the Uradni list RS; none has been reviewed by a lawyer.

## Contents

```
CLAUDE.md              project brief: goals, decisions, data quirks, milestones
tools/sltools/         Python: parse PIS JSON, extract references, generate Lean, build the report
SlLaw/                 Lean 4: generated ZDR-1 data (Gen/), audit theorems (Audit/), Art. 94 and
                       working-time/leave rules (Rules/), vendored logic kernel and coupled limits (Logic/)
tests/                 pytest suite for the Python tooling and the committed outputs
results/               findings.md and findings.csv (generated)
data/
  README.md            what each raw file is, how it was fetched, counting rules
  raw/zdr1_npb14.json  ZDR-1 NPB 14 consolidated text as PIS JSON elements (pinned input)
  raw/npb/             earlier consolidated texts (Osnovni, NPB 1–13) for the history check
  raw/SHA256SUMS       checksums of the pinned inputs
  reading/             independent reading records per finding; working-time/ for the pilot
docs/                  research notes, Lean sketches, design and plan
THIRD_PARTY.md         vendored code and its licence
```

Counts (NPB 14): 243 article headers; 229 internal references (198 explicit + 31 parenthetical), all resolving to existing articles.

## Working-time pilot (ZDR-1 Arts. 142–165)

The pilot encodes the working-time, rest and leave articles as typed rules and proves facts about that encoding:

- `SlLaw/Rules/ZDR1/WorkingTime.lean`: 18 rules (floors and ceilings on full time, overtime, the working day, breaks, daily and weekly rest, complementary work, working days a week, working time in a week), with guards for exceptions and deviation flags, and three couplings that make the working day and its rest fit into 24 hours and the week's work and rests into 7 days. Each rule, guard and measure quotes its Slovenian words (`wtQuotes`).
- `SlLaw/Rules/ZDR1/Leave.lean`: annual leave and paid personal absence as functions in working days (`leaveQuotes`).
- `SlLaw/Audit/ZDR1WorkingTime.lean`: on well-formed situations with no deviation flag set, the encoded rules never put a floor above a ceiling (`wt_consistent`), every rule applies somewhere (`wt_no_dead_rules`), the rest floors always fit the couplings (`wt_coherent`), the core limits are always in force (`wt_complete`), and exactly two coupling quantities can be unlimited (`wt_uncapped`); for leave, `leave_floor_ge_20` and `leave_parts_fit`. In the encoding only full time carries both a floor and a ceiling (`wt_two_sided`), so `wt_consistent` bears on that quantity only; the other results are `wt_coherent` and `wt_complete`.
- `data/reading/working-time/`: the inventory of every paragraph of Arts. 142–165, the reading of each encoded row and the readings of candidate interactions (see `data/README.md`).

These theorems are about the encoding, and the encoding is a reading of the text. The report lists them as `wt-*` findings with basis `reading`. Rules the encoding leaves out (averages, deviations, schedules, open standards, procedural duties) are listed in `wt-out-of-model`.

The pilot builds on the logic kernel of [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law) (`Logic/Kernel/`, CC0-1.0), vendored under `SlLaw/Logic/Kernel/` from commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc` with only a provenance comment added and import paths rewritten; see `THIRD_PARTY.md`. `SlLaw/Logic/Coupled.lean` (limits on sums of quantities) is this project's extension.

## Reproduce

```
uv run python -m sltools.gen_lean
source ~/.elan/env && lake build
uv run pytest -q
uv run python -m sltools.report
```

## Milestones at a glance

- **M0** Setup, pin data.
- **M1** Ingest ZDR-1 NPB 14 into Lean; theorem that all extracted internal references resolve (243 article headers).
- **M2** Encode ZDR-1 Art. 94 notice periods.
- **M3** Contract checker on a sample employment contract (clean and planted-problem variants).
- **M4+** Cross-act references, core acts, full corpus, "errors in law" report, EU layer.
