# ZDR-1 working-time logic pilot — design

Date: 2026-12-11. Status: draft for owner approval; builder check done, answers marked *my call*.

## Intent and why

The ZDR-1 audit (branch `ziga/feat/zdr1_lean_audit`, PR #1) gave Lean the **structure** of ZDR-1: articles, statuses, references, plus one rule (Art. 94). lean-us-law goes further: it types the **rules** a text states and lets Lean check them against each other, which is where its headline findings (contradictions, gaps, impossible rules) come from.

The owner wants that **depth** on ZDR-1 before breadth (more acts). This pilot does it for one cluster that is dense in numbers and that a contract checker will need: **working time, overtime, breaks, rest and annual leave, Arts. 142–165**.

What the owner gets:

1. Every numeric rule of the cluster as typed Lean data with its verbatim quote and two independent readings.
2. Kernel-checked statements about the cluster as encoded: consistent or not, gaps, rules that can never apply, and coherence: using every limit to its maximum never forces a breach of another rule (for example the 10 h maximum working day still leaves the 12 h minimum rest within 24 h).
3. Any fault found, with its witness case, sent to a second reading and listed as a candidate finding.
4. A rule library shaped so that a contract clause ("overtime up to 250 h a year") can later be checked against the same rules.

Expectation, stated to the owner: ZDR-1 is mature, so the likely result is **few or no genuine contradictions**. A proof that the cluster as encoded is consistent and gap-free on its domain is itself a result. So are the out-of-model list and the rule library.

## Goals

- Port lean-us-law's logic kernel and build it under our constraints.
- Encode the cluster's numeric rules over a **case of totals** (decided with the owner: option A; schedules are out).
- Prove, for **every** combination of values (not a sampled range), using the kernel's grid theorems: consistency, gaps on a stated domain, and dead rules.
- Add one small extension for limits that couple several quantities (sums), with its own soundness theorem.
- Two readings per rule, and a second reading of the rule inventory itself.
- New findings in `results/findings.md` / `.csv` through the existing report tooling.

## Non-goals

- Schedules or rosters, time-of-day windows, and anything stated as an **average over a reference period**. These are listed under Out of model, not encoded.
- Other clusters of ZDR-1, other acts, and the contract checker itself. The rule library is shaped for it, but the checker is not built.
- Re-encoding Art. 94 on the new kernel.
- Porting lean-us-law's corpus tooling, `Amend`, `Time`, `Unify`, `Reading` or `Refine`, unless a ported file needs one to compile.

## Anti-goals

- Presenting "consistent as encoded" as "ZDR-1 is consistent". Every theorem is about the encoding; whether the encoding matches the law is a reading.
- Encoding an open standard as decidable, e.g. 146(1) "če je delo možno opraviti … z ustrezno organizacijo". It is listed as out of model.
- Silently resolving a collective-agreement deviation. Where the law lets a law or collective agreement provide otherwise, the model says so explicitly (see Deviations).
- Calling a clash a fault when the text itself orders the two rules, e.g. an express exception such as 144(4) over 144(3). Such a clash is checked with the kernel's `Resolution` (prevailing rule) before it is reported.
- Any `sorry`, custom axiom, `native_decide` or Mathlib.

## Constraints

- Everything in `CLAUDE.md` still holds: Lean 4.36.x core only, `uv`, English code, verbatim Slovenian quotes, NPB not authoritative, no legal advice.
- Source text: ZDR-1 NPB 14, `data/raw/zdr1_npb14.json`, sha256 `8458c580…f781f54b6`, as in the audit.
- Builds on PR #1's branch. Branch name `ziga/feat/zdr1_working_time_logic`, from `ziga/feat/zdr1_lean_audit` (or from `main` once PR #1 is merged).

## Approaches considered

1. **Port lean-us-law's kernel and extend it (chosen).**
   - Their `Logic/Kernel/` (CC0, Lean 4.35, core only) already has `Rule`, `Law`, `Consistent`, `Duty`, fault witnesses (`Contradiction`, `Gap`, `Impossible`), compliance semantics with `Limit` (floors and ceilings, `Limit.consistent_iff_compliable`), and `Measure` / `Grid`.
   - `Grid` proves that checking 0 and the thresholds the rules name settles every value. A `decide` over a small grid therefore covers all hours and days.
   - Gives comparability with lean-us-law.
   - Gap: grid conditions compare one measure to a constant, so sums across quantities need an extension.
2. Our own "requirement over a case" kernel. Rejected once the real kernel was read: theirs already covers it, and it adds the grid-soundness theorems we would otherwise lack.
3. One hand-written theorem per known interaction, no kernel. Rejected: it finds only clashes we already thought of, and nothing in it is reusable.

## Design

### 1. Vendored kernel

- Copy from `lexifina/lean-us-law` at commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc`, `Logic/Kernel/`, into `SlLaw/Logic/Kernel/`.
- Copy these files: `Law`, `Norm`, `Comply`, `Search`, `Measure`, `Grid`, `Resolution`, and `Sound` if it compiles cleanly. No other files.
- Keep their namespace `Logic`, so names match lean-us-law. Import paths change from `Logic.Kernel.X` to `SlLaw.Logic.Kernel.X`. This is a compile edit and is listed in `THIRD_PARTY.md`. The existing `SlLaw/Kernel/Basic.lean` (audit types) stays as it is, and the two coexist (*my call*).
- Add a header to each file naming the source, the commit and CC0. Add a top-level `THIRD_PARTY.md` entry.
- These files are vendored: they are not generated, and they are not edited except to compile on 4.36. Each such edit is listed in `THIRD_PARTY.md`.
- Must pass: no `sorry`, no `native_decide`, no custom axioms. `#print axioms` on the main theorems may show only `propext`, `Classical.choice` and `Quot.sound`.
- Risk: their proofs use `simp`, `omega`, `rintro` and `obtain`. These are in core Lean, but a 4.35 → 4.36 change can break a proof. Port and build this first. If a proof breaks beyond a small fix, stop and report rather than rewrite their theory.

### 2. Case model (option A: totals)

A **situation** is a vector of measures the rules condition on. It holds what the employer does not choose for the given worker:
- features (0 or 1): written consent to overtime beyond 170 h (144(4)); uneven or temporarily redistributed working time (155(2)); night worker (152); post with a higher risk of injury or damage to health (143(3), 152(2)); full-time vs part-time; part-time at least 4 h a day (154(2)); older worker / invalid / ≥60 % physical impairment / carer of a child needing special care (159(3));
- counts: children under 15 (159(4));
- deviation flags (see Deviations).

The **quantities** the employer chooses are what rules put limits on:
- weekly full-time hours;
- overtime per week, month and year;
- length of the working day;
- daily rest;
- weekly rest;
- break;
- annual leave days;
- length of the longest leave part;
- leave days used by year end;
- complementary work hours per week (147).

**Units:** minutes for daily quantities (break 30 min, rest 11–12 h, day ≤ 10 h), hours for weekly, monthly and yearly totals, days for leave. Leave in days needs the 5-day week reading of 159(2): "four weeks" is 20 days for a 5-day week. The days-per-week count is itself a situation measure, and the reading records how weeks become days.

**Situation versus choice (*my call*).** A rule's condition reads only situation measures, never a quantity the employer chooses.

- Contracted working time (full-time or part-time, the contracted hours per day) is part of the situation, because the contract fixes it, not the day-to-day choice.
- If the inventory finds a rule whose trigger reads a chosen quantity, the controller decides one of two things and records the ruling: the trigger becomes a situation measure, or the rule goes to Out of model.
- This keeps the monotonicity argument of §3 valid.

**Well-formed situations (*my call*).** The grid enumerates every combination of threshold values, including impossible ones, e.g. "part-time ≥ 4 h" together with "full-time".

- A predicate `WellFormed` (a `GCond`) states which situations are real. Each conjunct carries a quote or a stated fact, recorded in the inventory reading.
- Every theorem in §7 is stated on the domain `WellFormed ∧ no deviation flag`.
- The builder picks the mechanism: conjoin the domain into each rule's condition, or filter the grid. Either way, dead-rule and gap results only count well-formed situations.

**Exceptions (*my call*).** Two ceilings never clash, so a later, more permissive limit such as 144(4) (230 h with consent) would have no effect if 144(3) (170 h) also covered the consent case.

- Exceptions are therefore encoded by **guarding** the general rule with the negated exception condition: 144(3) covers `consent = 0`, and 144(4) covers `consent = 1`.
- Each guard cites the words that create the exception.
- `Resolution` is not used for limit rules. It stays vendored for later norm-type rules (must / may).
- The figure test "170 without consent, 230 with it" checks the encoded guard against the quoted text. It is a check of the encoding, not of the law.

**Rules** are lean-us-law grid rules: a condition on the situation (`GCond`) yields a fixed outcome `(Quantity × Limit)`. Two outcomes clash when they limit the same quantity and the floor is above the ceiling. That is `Limit.Clash`, lifted per quantity; the builder writes this small lift.

Rules whose figure depends on a count, such as 159(4) "+1 day per child", don't fit "fixed outcome". Encode the leave floor as a function, like `minNotice`, with `decide` tests (*my call*).

- Leave has floors only, plus the 162 "one part at least two weeks" structure. No leave ceiling exists in the cluster, so no leave clash is possible.
- This is checked mechanically: a test asserts that no rule puts a ceiling on a leave quantity.
- Leave rules are outside the grid law, so `wt_consistent` and `wt_complete` do not cover 159–162.
- What leave gets instead:
  - the floor function's figures by `decide`;
  - a theorem that the floor is at least 20 days, for a 5-day week, for every situation, proved over all child counts (`omega` or induction, not a bounded check);
  - a theorem that the 162 parts fit inside the floor.

### 3. Coupled limits (our extension, `SlLaw/Logic/Coupled.lean`)

Some interactions are sums across quantities, not a limit on one quantity:
- working day + daily rest ≤ 24 h (144(3) with 155);
- full-time + overtime + complementary work per week, read against the weekly rest of 156 and the 7 × 24 h week.

Definition: a **coupling** is `Σ cᵢ·qᵢ ≤ K` with natural coefficients.

**The claim (*my call*).** "Some choice complies" is not the claim: with most quantities at 0, a 0 h working day always fits next to 12 h of rest, so that would be true and empty. The claim is that **using the law to its limit never forces a breach**:

> **Coherent:** in every well-formed situation, for every choice of quantities that meets every ceiling and every floor in force, the couplings hold.

Because couplings are monotone, this reduces to one vector per situation: each ceiling-limited quantity at its ceiling, and each floor-limited quantity at its floor (the binding one, since floors and ceilings on the same quantity are already consistent by `wt_consistent`).

- A quantity with a floor only (rest, break) sits at its floor.
- A quantity with a ceiling only (day length, overtime) sits at its ceiling.
- A quantity with neither is 0 and is listed: such a quantity is also a finding to review, because it is unlimited.

Theorem to prove: **Coherent in a situation iff that extreme vector meets every coupling.**
- "If" uses monotonicity.
- "Only if" holds because the extreme vector is itself a permitted choice.
- Combined with `Grid`, the result follows for every well-formed situation from a finite check. A failing situation is a witness: the law permits X and Y up to their limits, and together they break coupling Z.

`wt_compliable` in §7 is renamed `wt_coherent`. The weak "some choice complies" result is also proved, as `wt_compliable`, but is reported only as a sanity check.

The builder writes the proof. If it cannot be done in core Lean without `sorry`, fall back to: compliable on the grid by `decide`, monotonicity stated as a reading-level argument in the doc, and the result labelled accordingly. Report this before using the fallback.

Which couplings exist is part of the reading, not invented by the builder: each needs a quote or a physical fact (24 h in a day, 168 h in a week) recorded as such.

### 4. Deviations (Arts. 9(3), 143, 158)

- **Art. 9(3)** lets a collective agreement provide otherwise in the cases of Arts. 144 and 158, among others.
- **Art. 143(2)** lets a law or collective agreement set full-time below 40, down to 36 h. **143(3)** allows below 36 for posts with a higher risk of injury or damage to health.
- **Art. 158** allows averaging over longer periods for 152, rest and 148(7), by law or a sector-level collective agreement.

Each becomes an explicit **deviation flag** in the situation. When a flag is set, the rules it opens are not encoded as limits: they cover no case, and the deviation is listed as out of model. Consistency, gaps and dead rules are proved on the domain where every deviation flag is 0, and stated that way. A gap that appears only because a deviation removed a rule is not a finding.

### 5. Readings

**Inventory reading.**
- Reading-1 lists every rule in Arts. 142–165, paragraph by paragraph, as one of:
  - encoded (with kind: floor, ceiling, coupling, exception, definition);
  - out of model (with reason: average, schedule or time window, open standard, procedural duty, deviation);
  - non-numeric.
- An independent reading-2 does the same from the text alone.
- Disagreements are resolved by the controller and recorded. This guards against silently skipping a rule.

**Encoding reading.** For each encoded rule, reading-1 writes the rule with its quote. Reading-2, in a fresh isolated session with only a neutral question file (as in the audit), confirms or disputes it.

**Fault reading.** Every clash, gap or dead rule the search finds goes to a second reading. That reading asks whether the text itself orders the two rules (express exception, lex specialis) and whether the witness situation is a real one. Only then is it listed as a finding, with basis `reading`, never `proved`.

Storage: `data/reading/working-time/*.jsonl` and `data/reading/questions/`, in the same formats as the audit (`tools/sltools/readings.py`).

### 6. Mechanical checks (Python)

- Every quote in the Lean rules appears verbatim in NPB 14's text of the cited paragraph, after normalising ` `. Test in `tests/`.
- Every rule's citation names an article in 142–165 and an existing paragraph.
- The inventory's encoded and out-of-model entries together cover every paragraph of 142–165. Each paragraph appears at least once.

### 7. Theorems (`SlLaw/Audit/ZDR1WorkingTime.lean`)

On the domain with no deviation flag set:
- `wt_consistent`: the cluster's limit law is consistent for every situation, via `GLaw.consistent_iff` and `decide` over the grid. If false, the search output is the witness list instead.
- `wt_coherent`: for every well-formed situation, every choice within the limits meets the couplings, via §3. `wt_compliable` (some lawful choice exists) is proved alongside as a sanity check.
- `wt_no_dead_rules`: every rule applies in some situation (`Search.dead_iff`).
- `wt_complete` on a stated domain, e.g. every full-time worker has a ceiling on overtime, daily rest and leave floors: `GLaw.complete_iff`. The domain is part of the reading.
- Figure checks by `decide`, e.g. the yearly overtime ceiling is 170 without consent and 230 with it.

The axioms check is the same as for the audit.

### 8. Report

`tools/sltools/report.py` gains the new findings:
- `wt-consistent` (or one finding per witness, if not consistent);
- `wt-coherent` (or one finding per witness);
- `wt-out-of-model` (the list, with quotes);
- any fault candidates.

Basis follows the audit's rules. A theorem over the encoding is labelled `reading` when its meaning depends on the encoding being right, with "proved over the encoding" in its basis note. Same status line, same "Before publishing" checklist.

## Out of model (initial list, to be confirmed by the inventory reading)

- **Averages over a period:**
  - 144(3) last sentence;
  - 148;
  - 152(1) (average 8 h over 4 months);
  - 156(3) (weekly rest averaged over 14 days);
  - 158 throughout;
  - 143(2) when set by a collective agreement.
- **Time-of-day windows and schedules:**
  - 150 (night work 23–6, night shift 22–7);
  - 154(4) (break not in the first or last hour);
  - 156(2) (substitute day of weekly rest).
- **Open standards:** 146(1).
- **Procedural duties and information:**
  - 144(2) (written order);
  - 150(2);
  - 151;
  - 153;
  - 162(2).
- **Out-of-cluster or non-numeric:**
  - 142.a (right to disconnect);
  - 145 (disasters);
  - 160 (longer leave by agreement);
  - 163–165 and the rest of 162 except its day figures.

## Left to the builder

- Exact Lean names and the layout of the situation vector and quantity enum.
- How `WellFormed` is applied: conjoined into each rule, or as a filter on the grid.
- How `Limit.Clash` is lifted to per-quantity outcomes.
- The proof of the coupling theorem, or the fallback with a report.
- Task order, as long as the kernel port and its build come first.

## Done when

- `lake build` green, with the vendored kernel, the extension and the cluster rules. No `sorry`, `native_decide` or custom axioms.
- The inventory has two readings, with disagreements resolved and recorded. Every encoded rule has two readings that agree, or its disagreement is resolved and recorded.
- Theorems in §7 hold, or the search output gives witnesses that went through the fault reading.
- Python tests for quotes, citations and inventory coverage pass. All existing tests still pass.
- `results/findings.md` regenerates with the new findings, status `candidate` or `agreed`, pending owner sign-off and the Uradni list RS check.
