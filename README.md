# Slovenian law in Lean 4 — project starter

Starter kit for a project that (1) formalises Slovenian law in Lean 4, in the spirit of `lexifina/lean-us-law`, and (2) builds a contract-to-Lean checker that tests a contract's invariants against the law and against itself.

Status: research and raw data only. **No implementation code yet; nothing has been compiled.**

## Contents

```
CLAUDE.md              project brief: goals, decisions, data quirks, milestones, what not to do
docs/
  research.md          prior projects, SI data sources, architecture, plans, business, risks, sources
  lean-sketches.md     illustrative Lean snippets (UNCOMPILED)
  NOTES.md             short research notes (PIS endpoints, ZDR-1 stats)
data/
  README.md            what each raw file is, how it was fetched, NPB ids
  raw/
    zdr1_register.json ZDR-1 register entry from PIS (lists NPB versions)
    zdr1_npb14.json    ZDR-1 NPB 14 consolidated text as PIS JSON elements
    SHA256SUMS         checksums of the pinned inputs
```

Copies of third-party READMEs used during research (lexifina, lean-turkish-law, lean-canadian-law, Legalese) are not tracked; see the source links in `data/README.md` and `docs/research.md` §11.

## Milestones at a glance

- **M0** Setup, pin data.
- **M1** Ingest ZDR-1 NPB 14 into Lean; theorem that all 158 internal references resolve (243 article headers).
- **M2** Encode ZDR-1 Art. 94 notice periods.
- **M3** Contract checker on a sample employment contract (clean and planted-problem variants).
- **M4+** Cross-act references, core acts, full corpus, "errors in law" report, EU layer.
