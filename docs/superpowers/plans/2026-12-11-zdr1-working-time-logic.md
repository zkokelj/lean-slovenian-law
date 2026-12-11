# ZDR-1 Working-Time Logic Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Encode the numeric rules of ZDR-1 Arts. 142–165 as typed Lean rules on a vendored copy of lean-us-law's logic kernel, and prove consistency, coherence, liveness and completeness over every well-formed situation. Every rule and every fault goes through two readings, and the results land in the findings report.

**Architecture:** lean-us-law's `Logic/Kernel/` is vendored under `SlLaw/Logic/Kernel/` and extended by a small `SlLaw/Logic/Coupled.lean` for limits that couple several quantities. The cluster's rules live in `SlLaw/Rules/ZDR1/WorkingTime.lean` (grid law of `(quantity, Limit)` outcomes over situation measures) and `SlLaw/Rules/ZDR1/Leave.lean` (leave floor function). The theorems are in `SlLaw/Audit/ZDR1WorkingTime.lean`. Readings go in `data/reading/working-time/`, and Python checks quotes and inventory coverage.

**Tech Stack:** Lean 4.36.0 core only (Lake), Python ≥ 3.12 via uv, pytest, `gh` for the one-time vendoring fetch.

**Spec:** `docs/superpowers/specs/2026-12-11-zdr1-working-time-logic-design.md` (and `CLAUDE.md`).

## Global Constraints

- Lean `leanprover/lean4:v4.36.0` core only. No Mathlib, no `sorry`, no custom axioms, no `native_decide`. `#print axioms` on any theorem may show only `propext`, `Classical.choice`, `Quot.sound`.
- Python via `uv` only. Never pip.
- Vendored kernel: `lexifina/lean-us-law` commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc`, CC0. Files `Law`, `Norm`, `Comply`, `Search`, `Measure`, `Grid`, `Resolution`, plus `Sound` only if it compiles cleanly. Namespace stays `Logic`. Edits only to compile on 4.36 (import paths included), each listed in `THIRD_PARTY.md`.
- Source text: `data/raw/zdr1_npb14.json`, sha256 `8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6`. Do not refetch.
- Every theorem in the audit module is stated on the domain `WellFormed ∧ no deviation flag set`.
- A rule's condition reads only situation measures, never a chosen quantity.
- Exceptions are encoded by guarding the general rule with the negated exception condition (144(3) under `consent = 0`, 144(4) under `consent = 1`). `Resolution` is not used for limit rules.
- Units: minutes for daily quantities, hours for weekly, monthly and yearly totals, days for leave.
- Quotes are verbatim Slovenian from NPB 14. Code, docs and identifiers are in English. Findings use basis `proved` / `mechanical` / `reading`, and a theorem about the encoding is labelled `reading`, with "proved over the encoding" in its note. No legal-advice wording.
- Readings: reading-2 runs in a fresh, isolated subagent that the **controller** dispatches, not the implementer. It sees only a neutral question file, never reading-1's notes.
- Commits carry no Claude co-author lines or mentions (owner rule). Branch `ziga/feat/zdr1_working_time_logic`.

## Clarification of the spec (coherence)

Spec §3 states coherence as "for every choice meeting every ceiling and floor, the couplings hold". Read literally, that is false for any floor-only quantity in a coupling. Daily rest has a floor and no ceiling, so a "choice" of 30 h rest breaks day + rest ≤ 24 h. That says nothing about the law.

The spec's own reduction ("each ceiling-limited quantity at its ceiling, each floor-limited quantity at its floor") shows what it intends: **whatever the employer picks within the limits, the protective floors can still be given.** Task 2 states exactly that:

```
Coherent ls cs :=
  ∀ q, meets ls q →
    ∃ r, meets ls r ∧ (∀ i, hasCeiling ls i → r i = q i) ∧ ∀ c ∈ cs, c.holds r
```

The theorem `coherent_iff` reduces it to the extreme vector, as the spec says.

## Review Focus

1. **Exception swallowed by a ceiling.** If 144(3) (170 h) also covered the consent case, the 230 h of 144(4) would be dead in effect without any clash. A test in Task 5 checks each guarded pair: the general rule's condition is false wherever the exception's is true.
2. **Unreal grid situations** producing fake witnesses or keeping a rule "alive" only in an impossible case. In Task 6, the dead-rule and gap theorems run on `WellFormed`, and a test in Task 5 confirms that each `WellFormed` conjunct rules out at least one grid point.
3. **Floor-only quantity in a coupling** (rest). Coherence must not fail just because rest could be chosen above its floor. This is covered by the definition and theorem in Task 2 and an example test there.
4. **A quote drifting from the source:** a typo, a normalised space, or a sentence cut from a `napaka` element. The Python test in Task 5 matches every quote verbatim in NPB 14's paragraph text, `napaka` trailing text included.
5. **A paragraph silently missing from the inventory.** The coverage test in Task 3 requires every paragraph of 142–165 (lettered 142.a included) to appear at least once.

---

## File Structure

```
THIRD_PARTY.md                              vendored-code notice (new)
SlLaw/Logic/Kernel/{Law,Norm,Comply,Search,Measure,Grid,Resolution[,Sound]}.lean   vendored
SlLaw/Logic/Coupled.lean                    coupling extension + coherent_iff
SlLaw/Rules/ZDR1/WorkingTime.lean           situation measures, quantities, WellFormed, rules, quotes, couplings
SlLaw/Rules/ZDR1/Leave.lean                 leave floor function + figures
SlLaw/Audit/ZDR1WorkingTime.lean            wt_* theorems
SlLaw.lean                                  imports the above
tools/sltools/inventory.py                  inventory load + paragraph coverage
tools/sltools/lean_quotes.py                read wtQuotes / leaveQuotes tables out of the Lean files
tools/sltools/report.py                     new findings
tests/test_vendor.py, test_inventory.py, test_lean_quotes.py, test_report.py (extended)
data/reading/working-time/inventory.jsonl   inventory readings
data/reading/working-time/rules.jsonl       per-rule readings
data/reading/working-time/faults.jsonl      fault readings (if any)
data/reading/questions/wt-*.md              neutral question files for reading-2
results/findings.md, results/findings.csv   regenerated
```

---

### Task 1: Vendor lean-us-law's kernel

**Files:**
- Create: `SlLaw/Logic/Kernel/*.lean`, `THIRD_PARTY.md`, `tests/test_vendor.py`
- Modify: `SlLaw.lean`

**Interfaces:**
- Produces, in namespace `Logic`:
  - `Rule`, `Law`, `Law.Consistent`, `Law.Complete`, `Contradiction`, `Gap`, `Duty`, `Rule.Dead`;
  - `Limit` (`.atLeast k` / `.atMost k`), `Limit.sat`, `Limit.Clash`, `Limit.clash_iff`, `Limit.consistent_iff_compliable`;
  - `GCond` (`under i k`, `atLeast i k`, `both`, `either`, `neg`, `always`), `GCond.eval`, `GCond.consts`;
  - `GRule`, `GLaw`, `GLaw.consistent_iff`, `GLaw.complete_iff`, `repv`, `GCond.eval_repv`, `grid`;
  - `DRule`, `DLaw`, `DLaw.contradictions`, `DLaw.deadRules`, `forall_cases`.

- [ ] **Step 1: Write the failing test.** In `tests/test_vendor.py`:
  - `test_vendored_headers`: every `SlLaw/Logic/Kernel/*.lean` starts with a comment naming `lexifina/lean-us-law`, commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc` and `CC0-1.0`.
  - `test_third_party_lists_files`: `THIRD_PARTY.md` names each vendored file with its upstream git blob sha.
  - `test_no_forbidden`: no `sorry`, `native_decide` or `axiom ` declaration anywhere under `SlLaw/`.
- [ ] **Step 2:** Run `uv run pytest tests/test_vendor.py -v`. Expected: FAIL (files missing).
- [ ] **Step 3: Fetch and place the files.** Use `gh api repos/lexifina/lean-us-law/contents/Logic/Kernel/<F>.lean?ref=07d1dc154aefdea4e156a0fdb794ed8ac71d43cc`, with content base64-decoded and blob `sha` recorded. Rewrite `import Logic.Kernel.X` → `import SlLaw.Logic.Kernel.X`. Prepend the header. Add each file to `SlLaw.lean`.
- [ ] **Step 4:** `source ~/.elan/env && lake build`. Expected: `Build completed successfully`. On a 4.35 → 4.36 break, make the smallest fix and list it in `THIRD_PARTY.md`. If a proof needs more than a small local fix, stop and report BLOCKED with the error. Do not rewrite their theory. If `Sound` fails, drop it and note that.
- [ ] **Step 5:** In a scratch file (not committed), `#print axioms Logic.GLaw.consistent_iff` and `Logic.Limit.consistent_iff_compliable`. Expected: only standard axioms. Record the output in the task report.
- [ ] **Step 6:** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 7:** Commit `chore: vendor lean-us-law logic kernel (CC0)`.

### Task 2: Coupled limits extension

**Files:**
- Create: `SlLaw/Logic/Coupled.lean`
- Modify: `SlLaw.lean`

**Interfaces:**
- Consumes: `Logic.Limit`, `Limit.sat`.
- Produces, in namespace `Logic.Coupled`:
  - `abbrev Limits := List (Nat × Limit)`: `(quantity index, limit)`.
  - `structure Coupling where cite : String; coeffs : List (Nat × Nat); bound : Nat`: `Σ k·q i ≤ bound`, with `coeffs` holding `(i, k)` pairs.
  - `def Coupling.holds (c : Coupling) (q : Nat → Nat) : Bool`.
  - `def meets (ls : Limits) (q : Nat → Nat) : Prop := ∀ p ∈ ls, p.2.sat (q p.1)`, decidable.
  - `def hasCeiling (ls : Limits) (i : Nat) : Bool`.
  - `def extreme (ls : Limits) : Nat → Nat`: the least ceiling on `i` if any, else the greatest floor on `i`, else 0.
  - `def Coherent (ls : Limits) (cs : List Coupling) : Prop`, as in *Clarification* above.
  - `def coherentB (ls) (cs) : Bool := cs.all (·.holds (extreme ls))`.
  - `theorem coherent_iff (ls cs) (hcons : meets ls (extreme ls)) : Coherent ls cs ↔ coherentB ls cs = true`.
  - `def compliableB (ls) (cs) : Bool`: some choice meets all limits and couplings. Its witness is the vector of greatest floors, so `compliableB := meetsB ls f && cs.all (·.holds f)`. Also `theorem compliable_of (h : compliableB ls cs = true) : ∃ q, meets ls q ∧ ∀ c ∈ cs, c.holds q`.

- [ ] **Step 1: Write failing examples** at the bottom of `Coupled.lean`, under a section of `example`s proved by `decide`:
  - `ls := [(0, .atMost 600), (1, .atLeast 720)]` with `cs := [⟨"24h", [(0,1),(1,1)], 1440⟩]` gives `coherentB = true`: a 600 min day plus 720 min rest is ≤ 1440.
  - Same with `(0, .atMost 780)` gives `coherentB = false`.
  - With `ls := [(1, .atLeast 720)]` only (no ceiling on the day), `extreme` gives 0 for the day and `coherentB = true`. Coherence is about what the limits permit, and an unlimited quantity is reported separately, not here.
- [ ] **Step 2:** `lake build`. Expected: FAIL (definitions missing).
- [ ] **Step 3: Implement the definitions and prove `coherent_iff`.**
  - Key lemma `holds_down`: if `q ≤ r` pointwise and `c.holds r`, then `c.holds q`. Coefficients are natural, so a smaller vector gives a smaller sum.
  - (→) instantiate with `q := extreme ls` (it `meets` by `hcons`) and get a witness `r`. Then `extreme ls ≤ r` pointwise: on ceiling quantities `r i = extreme i`, and elsewhere `r i ≥` its greatest floor `= extreme i`. Apply `holds_down`.
  - (←) given `q`, take `r i := if hasCeiling ls i then q i else extreme ls i`. Then `r ≤ extreme ls` pointwise (`q` meets the least ceiling), so the couplings hold by `holds_down`. `r` meets every limit: on ceiling quantities because `q` does, elsewhere because the greatest floor meets every floor.
  - Prove `compliable_of`.
  - Use `omega`, `simp` and list induction. If a step cannot be done without `sorry`, report DONE_WITH_CONCERNS describing the stuck lemma; do not use the spec's fallback without the controller's ruling.
- [ ] **Step 4:** `lake build`. Expected: green, examples pass. `#print axioms Logic.Coupled.coherent_iff` gives standard axioms only (scratch, not committed).
- [ ] **Step 5:** Commit `feat: coupled limits and coherence theorem`.

### Task 3: Inventory reading-1 and coverage check

**Files:**
- Create: `data/reading/working-time/inventory.jsonl`, `tools/sltools/inventory.py`, `tests/test_inventory.py`, `data/reading/questions/wt-inventory.md`

**Interfaces:**
- Consumes: `sltools.parse.load_elements`, `parse_act` (articles with `.paragraphs`, each with `num`, `text`, `items`, `trailing`).
- Produces:
  - `paragraph_sites(act, lo: int, hi: int) -> list[str]`: every site `"<art>(<num>)"` (`"<art>"` for single-paragraph articles), articles `lo..hi` by leading number, lettered included, in document order.
  - `load_inventory(path) -> dict[str, list[dict]]`: entries per reader.
  - `uncovered(sites, entries) -> list[str]`.
  - Entry schema: `{"site": "144(3)", "kind": "floor"|"ceiling"|"coupling"|"exception"|"definition"|"out-of-model"|"non-numeric", "reason": str, "quote": str}`. `reason` is required for `out-of-model` and is one of `average`, `schedule`, `open-standard`, `procedural`, `deviation`, `other:<text>`.
  - One JSONL line per reader: `{"finding": "wt-inventory", "reader": "reading-1", "entries": [...]}`.

- [ ] **Step 1: Write failing tests.**
  - `test_paragraph_sites_range`: includes `"142.a(1)"`, `"144(3)"`, `"155(2)"`, `"165"`. Excludes `"141.a(1)"` and anything from 166.
  - `test_inventory_covers_all`: `uncovered(paragraph_sites(act, 142, 165), reading1_entries) == []`.
  - `test_out_of_model_has_reason`.
  - `test_quotes_verbatim`: each entry's `quote` is a substring of the normalised text of its site's paragraph, items and trailing (`napaka`) text included.
- [ ] **Step 2:** `uv run pytest tests/test_inventory.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement `inventory.py`.
- [ ] **Step 4: Write reading-1.** Go through 142–165 paragraph by paragraph and classify each, using the spec's "Out of model" list as the starting point. One entry per rule. A paragraph with two rules (144(3): week, month, year and day caps) gets one entry per rule. Mark every exception with the words that create it.
- [ ] **Step 5:** Write `data/reading/questions/wt-inventory.md`. It contains the task, the kinds and reasons schema, the site list, and the pinned source path, with **no** reading-1 content.
- [ ] **Step 6:** Tests pass. Commit `docs: working-time inventory reading-1`.

### Task 4: Inventory reading-2 and reconciliation (controller)

**Files:**
- Modify: `data/reading/working-time/inventory.jsonl`, `.superpowers` ledger (rulings)

- [ ] **Step 1:** The controller dispatches a fresh subagent with only `wt-inventory.md` and the source path. It returns the same entry schema, appended as `reader: "reading-2"`.
- [ ] **Step 2:** `uv run pytest tests/test_inventory.py` with reading-2 entries checked by the same coverage and quote tests (parametrise over readers).
- [ ] **Step 3:** Diff the two readings by site and kind. For each disagreement the controller rules (ledger `Ruling:` line). It appends a `{"finding": "wt-inventory", "reader": "reconciled", "entries": [...]}` line, which is the inventory used downstream, plus `{"finding":"wt-inventory","reader":"reading-2","verdict":"agree"|"disagree"}` so `agreed()` works.
- [ ] **Step 4:** If more than a quarter of sites disagree on kind, stop and bring both readings to the owner.
- [ ] **Step 5:** Commit `docs: working-time inventory reading-2 and reconciliation`.

### Task 5: Encode the working-time rules

**Files:**
- Create: `SlLaw/Rules/ZDR1/WorkingTime.lean`, `SlLaw/Rules/ZDR1/Leave.lean`, `tools/sltools/lean_quotes.py`, `tests/test_lean_quotes.py`, `data/reading/working-time/rules.jsonl`
- Modify: `SlLaw.lean`

**Interfaces:**
- Consumes: `Logic.GCond`, `GRule`, `GLaw`, `Limit`, `Logic.Coupled.Coupling`, and the reconciled inventory from Task 4.
- Produces, in namespace `SlLaw.ZDR1.WorkingTime`:
  - situation measure indices as `def` constants (e.g. `consent : Nat := 0`, …) and `nSituation : Nat`;
  - `inductive Q` (quantities) with `Q.idx : Q → Nat`, `nQ`;
  - `def WellFormed : GCond`;
  - `def noDeviation : GCond`;
  - `def dom : GCond := .both WellFormed noDeviation`;
  - `def wtLaw : GLaw (Nat × Limit)`, with clash = same quantity ∧ `Limit.Clash`, and rule `cite` = rule id;
  - `def wtLimits (s : Nat → Nat) : Logic.Coupled.Limits`: outcomes of the rules whose condition holds at `s`;
  - `def wtCouplings : List Logic.Coupled.Coupling`;
  - `def wtQuotes : List (String × String × String)`: `(rule id, site, verbatim quote)`, one per rule, guard and `WellFormed` conjunct, and coupling (physical facts get site `"fact"` and quote `""` with the fact stated in the id's reading).
- Produces, in namespace `SlLaw.ZDR1.Leave`:
  - `def minLeaveDays (daysPerWeek : Nat) (category : Bool) (children : Nat) : Nat`;
  - `leaveQuotes` in the same shape.
- Python: `lean_quotes.read_table(path, name) -> list[tuple[str,str,str]]`, which parses the string table out of the Lean source.

- [ ] **Step 1: Write failing tests** in `tests/test_lean_quotes.py`:
  - `test_quotes_verbatim`: every non-fact quote in `wtQuotes` and `leaveQuotes` is a substring of its site's normalised paragraph text (as in Task 3).
  - `test_sites_in_range`: every site is in 142–165 or `"fact"`.
  - `test_every_encoded_inventory_entry_has_rule`: every reconciled-inventory entry of kind floor, ceiling, coupling, exception or definition has at least one rule id in `wtQuotes` or `leaveQuotes` with the same site.
  - `test_no_leave_ceiling`: no `wtLaw` rule puts `.atMost` on a leave quantity.
  - `test_rules_have_reading1`: every rule id appears in `rules.jsonl` with `reader: "reading-1"`.
- [ ] **Step 2: Write failing Lean `example`s** (by `decide`) in `WorkingTime.lean`:
  - With every situation measure 0 except full-time, `wtLimits` contains ceilings of 8 (overtime per week, hours), 20 (per month), 170 (per year), 600 (day, minutes) and 40 (full-time per week), plus floors of 720 (daily rest), 1440 (weekly rest, minutes) and 30 (break, minutes).
  - With consent = 1, the yearly overtime ceiling is 230 and 170 is absent (guard check, Review Focus 1).
  - With uneven = 1, the daily rest floor is 660.
  - With night worker and risky post = 1, the day ceiling includes 480.
  - In `Leave.lean`: `minLeaveDays 5 false 0 = 20`, `minLeaveDays 5 true 2 = 25`, `minLeaveDays 6 false 0 = 24`.
  
  Each figure comes from the quoted text. If the reconciled inventory reads a figure differently, the inventory wins: change the example and record it in the task report.
- [ ] **Step 3: Implement** both files from the reconciled inventory. Each guard pair is written explicitly. `WellFormed` gets one conjunct per real-world constraint (e.g. part-time ≥ 4 h implies not full-time), each with a `wtQuotes` entry. Add a Lean `example` per conjunct showing a grid point it excludes (Review Focus 2).
- [ ] **Step 4:** Write `rules.jsonl` reading-1, one line per rule id: `{"finding": "<rule id>", "reader": "reading-1", "site", "quote", "encoding": "<the rule in words>", "notes"}`. Write `data/reading/questions/wt-rules.md`, which gives, per rule id, the site, the verbatim quote and the encoding stated neutrally, and asks for agree or disagree with reasons.
- [ ] **Step 5:** `lake build` and `uv run pytest -q`. Expected: green.
- [ ] **Step 6:** Commit `feat: encode ZDR-1 working-time and leave rules`.

### Task 6: Audit theorems

**Files:**
- Create: `SlLaw/Audit/ZDR1WorkingTime.lean`
- Modify: `SlLaw.lean`

**Interfaces:**
- Consumes: everything from Tasks 1, 2 and 5.
- Produces:
  - `def wtLawOn : GLaw (Nat × Limit)`: `wtLaw` with `dom` conjoined into every rule's condition, so it covers only well-formed, deviation-free situations;
  - `theorem wt_consistent : wtLawOn.toLaw.Consistent`, via `GLaw.consistent_iff` and `decide` on the search;
  - `theorem wt_coherent : ∀ s, dom.eval s = true → Logic.Coupled.Coherent (wtLimits s) wtCouplings`, via `coherent_iff` plus a `decide` over the grid of `dom`'s and the rules' thresholds, lifted with `GCond.eval_repv`;
  - `theorem wt_compliable : ∀ s, dom.eval s = true → ∃ q, …` (sanity);
  - `theorem wt_no_dead_rules`: no rule of `wtLawOn` is dead, via `Search.dead_iff` over the grid;
  - `theorem wt_complete`: on `dom`, every situation has a ceiling on overtime per year and on the day, and floors on daily and weekly rest. The domain is stated in the docstring with its inventory justification;
  - `theorem leave_floor_ge_20 : ∀ c k, minLeaveDays 5 c k ≥ 20` (all `k`, by `omega` or `simp`);
  - `theorem leave_parts_fit : ∀ c k, 10 ≤ minLeaveDays 5 c k` (one part ≥ two weeks fits; 162(1)).

- [ ] **Step 1:** Write each statement with `by decide` or the planned proof.
- [ ] **Step 2:** `lake build`.
  - If a statement is **false**, do not weaken it. Replace the theorem with a `#eval`-free `theorem wt_<x>_witnesses : <search> = [<exact list>] := by decide` naming the witnesses, and report DONE_WITH_CONCERNS listing them. They go to Task 7's fault reading.
  - If `decide` is too slow (over 2 minutes), reduce the grid by proving per-quantity independence with a short lemma, or report.
- [ ] **Step 3:** In a scratch file, `#print axioms` on each `wt_*` and `leave_*` theorem. Expected: standard axioms only.
- [ ] **Step 4:** Commit `feat: prove working-time consistency, coherence and liveness`.

### Task 7: Rule reading-2 and fault reading (controller)

**Files:**
- Modify: `data/reading/working-time/rules.jsonl`
- Create: `data/reading/working-time/faults.jsonl` and `data/reading/questions/wt-fault-*.md` if needed

- [ ] **Step 1:** The controller dispatches a fresh subagent with `wt-rules.md` and the source path. It returns `[{finding, verdict, notes}]`, appended as `reader: "reading-2"`.
- [ ] **Step 2:** On any `disagree`, the controller rules. If the reading changes an encoding, resume Task 5's implementer to fix it and re-run Task 6. If it is a genuine interpretive split, record both readings and list it as a caveat. More than three changed encodings → stop and bring them to the owner.
- [ ] **Step 3:** For every witness from Task 6, an unlimited quantity in a coupling, or a gap, the implementer writes `wt-fault-<n>.md`: the witness situation, the two quoted rules, and the questions "is this situation real?" and "does the text itself order these rules?". The controller dispatches reading-2 per fault, and results go to `faults.jsonl`.
- [ ] **Step 4:** Commit `docs: second readings for working-time rules and faults`.

### Task 8: Findings report and docs

**Files:**
- Modify: `tools/sltools/report.py`, `tests/test_report.py`, `results/findings.md`, `results/findings.csv`, `README.md`, `data/README.md`

**Interfaces:**
- Consumes: `load_readings(Path("data/reading/working-time"))`, `agreed()`, `lean_quotes.read_table`.
- Produces new `Finding`s:
  - `wt-consistent`, or `wt-clash-<n>` per witness;
  - `wt-coherent`, or `wt-incoherent-<n>`;
  - `wt-out-of-model`, whose body lists every out-of-model site with its reason and quote, from the reconciled inventory;
  - `wt-unlimited`, listing quantities in a coupling with no ceiling, if any;
  - `wt-leave-floor`.
  
  The basis is `reading`, with basis note "proved over the encoding; the encoding is a reading". Status is `agreed` only when every rule it rests on is `agreed()`.

- [ ] **Step 1: Write failing tests:**
  - `test_wt_findings_present`;
  - `test_wt_basis_is_reading`;
  - `test_wt_status_requires_all_rules_agreed` (with a fixture where one rule lacks reading-2, giving `candidate`);
  - `test_out_of_model_lists_sites`.
- [ ] **Step 2:** Implement and regenerate with `uv run python -m sltools.report`.
- [ ] **Step 3:** Update `README.md` (what the pilot adds, the vendored kernel credit) and `data/README.md` (the working-time readings).
- [ ] **Step 4:** `lake build` and `uv run pytest -q`. Expected: green.
- [ ] **Step 5:** Commit `feat: working-time findings in report`.
