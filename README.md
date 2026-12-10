# Slovenian law in Lean 4 — project starter

Starter kit for a project that (1) formalises Slovenian law in Lean 4, in the spirit of `lexifina/lean-us-law`, and (2) builds a contract-to-Lean checker that tests a contract's invariants against the law and against itself.

Status: implementation done for the ZDR-1 NPB 14 audit (milestones M0–M2). The findings in `results/findings.md` are candidates pending owner review and a check against the Uradni list RS; none has been reviewed by a lawyer.

## Contents

```
CLAUDE.md              project brief: goals, decisions, data quirks, milestones
tools/sltools/         Python: parse PIS JSON, extract references, generate Lean, build the report
SlLaw/                 Lean 4: generated ZDR-1 data (Gen/), audit theorems (Audit/), Art. 94 rules (Rules/)
tests/                 pytest suite for the Python tooling and the committed outputs
results/               findings.md and findings.csv (generated)
data/
  README.md            what each raw file is, how it was fetched, counting rules
  raw/zdr1_npb14.json  ZDR-1 NPB 14 consolidated text as PIS JSON elements (pinned input)
  raw/npb/             earlier consolidated texts (Osnovni, NPB 1–13) for the history check
  raw/SHA256SUMS       checksums of the pinned inputs
  reading/             independent reading records per finding
docs/                  research notes, Lean sketches, design and plan
```

Counts (NPB 14): 243 article headers; 229 internal references (198 explicit + 31 parenthetical), all resolving to existing articles.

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
