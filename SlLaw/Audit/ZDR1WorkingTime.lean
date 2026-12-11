import SlLaw.Rules.ZDR1.WorkingTime
import SlLaw.Rules.ZDR1.Leave
import SlLaw.Logic.Kernel.Search

/-!
# ZDR-1 working time and leave: audit theorems

Theorems about the **encoding** of ZDR-1 Arts. 142–165 in `SlLaw.Rules.ZDR1.WorkingTime` and
`SlLaw.Rules.ZDR1.Leave` (ZDR-1 NPB 14). They are proved over the encoding: they say what the rules
as encoded do, not what a court would read the text to mean.

Every working-time theorem is stated on `dom`: the situation is well-formed (`WellFormed`) and no
deviation flag is set (`noDeviation`). On a deviation the rule displaced is out of force and what
replaces it is out of model, so nothing is claimed there. The leave theorems quantify over every
input.

## Method

The rules read the situation only through thresholds (every measure is compared with 1). So a
situation `s` and its grid representative `take (repv K s) nSituation` (each measure replaced by 0 or
1) give every rule condition, and `dom`, the same value (`GCond.eval_repv`). A statement about the
limits in force, `P (wtLimits s)`, therefore holds for every `s` in `dom` exactly when it holds on the
`dom` points of the finite grid, which `decide` checks.

The thresholds are taken once each (`Kmeas`), not with the repetitions of `GLaw.consts`, so the grid
has 2¹² = 4096 points, 96 of them in `dom` (`domGrid_length`). For consistency, each quantity is checked on its own (two outcomes clash only
on the same quantity, `outClash_iff`) over the grid of that quantity's rules' thresholds.
-/

namespace SlLaw.ZDR1.WorkingTime.Audit

open Logic Logic.Coupled SlLaw.ZDR1.WorkingTime

set_option maxRecDepth 100000

/-! ## The law on the domain -/

/-- `wtLaw` with `dom` conjoined into every rule's condition: the working-time rules as they apply
to well-formed situations with no deviation. -/
def wtLawOn : GLaw (Nat × Limit) :=
  { wtLaw with rules := wtLaw.rules.map fun r => { r with cond := .both dom r.cond } }

/-- The rules of `wtLawOn` that limit quantity `q`, as a law of their own. -/
def wtLawOnOf (q : Q) : GLaw (Nat × Limit) :=
  { wtLawOn with rules := wtLawOn.rules.filter fun r => r.out.1 == q.idx }

/-! ## General lemmas -/

/-- A law is consistent if the search over the grid of any threshold list `K` holding every
threshold of its rules finds no clash. (`GLaw.consistent_iff` with `K` in place of `L.consts`, so
that repeated thresholds do not multiply the grid.) -/
theorem consistent_of_grid {Out : Type} (L : GLaw Out) (K : List (Nat × Nat))
    (hK : ∀ g ∈ L.rules, ∀ p ∈ g.cond.consts, p ∈ K) (hs : ∀ p ∈ K, p.1 < L.measures)
    (h : L.toDLaw.contradictions (grid K L.measures) = []) : L.toLaw.Consistent := by
  intro x o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hcl
  simp only [GLaw.toLaw, List.mem_map] at m₁ m₂
  obtain ⟨g₁, hg₁, rfl⟩ := m₁
  obtain ⟨g₂, hg₂, rfl⟩ := m₂
  subst y₁; subst y₂
  let v := take (repv K x) L.measures
  have same : ∀ g ∈ L.rules, g.cond.eval (vecFun v) = g.cond.eval x := by
    intro g hg
    exact (g.cond.eval_congr (vecFun v) (repv K x) fun p hp => vecFun_take _ _ _ (hs p (hK g hg p hp))).trans
      (g.cond.eval_repv K (hK g hg) x)
  have : (v, ⟨g₁.cite, fun v => g₁.cond.eval (vecFun v), fun _ => g₁.out⟩,
      ⟨g₂.cite, fun v => g₂.cond.eval (vecFun v), fun _ => g₂.out⟩) ∈ L.toDLaw.contradictions (grid K L.measures) :=
    (L.toDLaw.mem_contradictions).2 ⟨take_repv_mem _ _ _, List.mem_map_of_mem hg₁, List.mem_map_of_mem hg₂,
      (show g₁.cond.eval (vecFun v) = true by rw [same g₁ hg₁]; exact c₁),
      (show g₂.cond.eval (vecFun v) = true by rw [same g₂ hg₂]; exact c₂), hcl⟩
  rw [h] at this
  exact List.not_mem_nil this

/-- The thresholds of a law, each once. -/
def dedupConsts {Out : Type} (L : GLaw Out) : List (Nat × Nat) := L.consts.eraseDups

theorem mem_dedupConsts {Out : Type} (L : GLaw Out) :
    ∀ g ∈ L.rules, ∀ p ∈ g.cond.consts, p ∈ dedupConsts L :=
  fun g hg _ hp => List.mem_eraseDups.2 (List.mem_flatMap.2 ⟨g, hg, hp⟩)

/-! ## Consistency -/

/-- Every rule of `wtLawOn` limits one of the quantities in `Q.all`. -/
theorem wtLawOn_out_idx : wtLawOn.rules.all (fun g => Q.all.any fun q => g.out.1 == q.idx) = true := by decide

/-- `wtLawOn` names only situation measures. -/
theorem wtLawOn_scoped : wtLawOn.WellScoped := by decide

/-- Per-quantity consistency lifts to the whole law: two outcomes clash only on the same quantity. -/
theorem consistent_of_each (h : ∀ q, (wtLawOnOf q).toLaw.Consistent) : wtLawOn.toLaw.Consistent := by
  intro x o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hcl
  simp only [GLaw.toLaw, List.mem_map] at m₁ m₂
  obtain ⟨g₁, hg₁, rfl⟩ := m₁
  obtain ⟨g₂, hg₂, rfl⟩ := m₂
  subst y₁; subst y₂
  have hsame : g₁.out.1 = g₂.out.1 := ((outClash_iff _ _).1 hcl).1
  obtain ⟨q, -, hq⟩ := List.any_eq_true.1 (List.all_eq_true.1 wtLawOn_out_idx g₁ hg₁)
  have hq : g₁.out.1 = q.idx := beq_iff_eq.1 hq
  have hm₁ : g₁ ∈ (wtLawOnOf q).rules := List.mem_filter.2 ⟨hg₁, beq_iff_eq.2 hq⟩
  have hm₂ : g₂ ∈ (wtLawOnOf q).rules := List.mem_filter.2 ⟨hg₂, beq_iff_eq.2 (hsame ▸ hq)⟩
  exact h q x _ _ ⟨_, List.mem_map_of_mem hm₁, c₁, rfl⟩ ⟨_, List.mem_map_of_mem hm₂, c₂, rfl⟩ hcl

/-- The search over each quantity's grid finds no clash. -/
theorem wt_search_each :
    Q.all.all (fun q => ((wtLawOnOf q).toDLaw.contradictions
      (grid (dedupConsts (wtLawOnOf q)) (wtLawOnOf q).measures)).isEmpty) = true := by decide

/-- **Consistency (proved over the encoding).** In no well-formed, deviation-free situation do two
working-time rules, as encoded, set a floor and a ceiling on the same quantity with the floor above
the ceiling.

In the encoding only full time carries both a floor (143(4), 40 h) and a ceiling (143(1), 40 h)
(`wt_two_sided`); every other quantity has floors only or ceilings only. So this theorem bears on
full time only; the other results are `wt_coherent` and `wt_complete`. -/
theorem wt_consistent : wtLawOn.toLaw.Consistent := by
  apply consistent_of_each
  intro q
  have hq := List.all_eq_true.1 wt_search_each q (Q.mem_all q)
  refine consistent_of_grid _ (dedupConsts (wtLawOnOf q)) (mem_dedupConsts _) ?_ (List.isEmpty_iff.1 hq)
  intro p hp
  obtain ⟨g, hg, hp⟩ := List.mem_flatMap.1 (List.mem_eraseDups.1 hp)
  exact wtLawOn_scoped p (List.mem_flatMap.2 ⟨g, (List.mem_filter.1 hg).1, hp⟩)

/-! ## From every situation to the grid -/

/-- Each situation measure with its one threshold, 1. -/
def Kmeas : List (Nat × Nat) := (List.range nSituation).map fun i => (i, 1)

theorem Kmeas_rules : ∀ r ∈ wtRules, ∀ p ∈ r.cond.consts, p ∈ Kmeas := by decide
theorem Kmeas_dom : ∀ p ∈ dom.consts, p ∈ Kmeas := by decide
theorem Kmeas_scoped : ∀ p ∈ Kmeas, p.1 < nSituation := by decide

/-- The grid points in `dom`: one representative for each well-formed, deviation-free situation. -/
def domGrid : List (List Nat) := (grid Kmeas nSituation).filter fun v => dom.eval (vecFun v)

/-- The five deviation flags are 0 on `dom`, leaving 2⁷ = 128 deviation-free grid points. `WellFormed`
excludes the combination `shorterTimeByRegs = fullTimeWorker = 1`, which is 2⁵ = 32 of them, so
`dom` keeps 128 − 32 = 96 grid points. -/
theorem domGrid_length : domGrid.length = 96 := by decide

/-- The limits in force depend on the situation only through the rule conditions. -/
theorem wtLimits_congr {x y : Nat → Nat} (h : ∀ r ∈ wtRules, r.cond.eval x = r.cond.eval y) :
    wtLimits x = wtLimits y := by
  unfold wtLimits
  rw [List.filter_congr fun r hr => h r hr]

/-- Every situation has a grid representative that gives `dom` and every rule condition the same
value, hence the same limits in force. -/
theorem rep_of (s : Nat → Nat) :
    ∃ v ∈ grid Kmeas nSituation, dom.eval (vecFun v) = dom.eval s ∧ wtLimits (vecFun v) = wtLimits s := by
  let v := take (repv Kmeas s) nSituation
  have back : ∀ c : GCond, (∀ p ∈ c.consts, p ∈ Kmeas) → c.eval (vecFun v) = c.eval s := fun c sub =>
    (c.eval_congr (vecFun v) (repv Kmeas s) fun p hp => vecFun_take _ _ _ (Kmeas_scoped p (sub p hp))).trans
      (c.eval_repv Kmeas sub s)
  exact ⟨v, take_repv_mem _ _ _, back dom Kmeas_dom, wtLimits_congr fun r hr => back r.cond (Kmeas_rules r hr)⟩

/-- A property of the limits in force holds in every `dom` situation if it holds at every point of
`domGrid`. -/
theorem forall_dom (P : Limits → Prop) [DecidablePred P]
    (h : domGrid.all (fun v => decide (P (wtLimits (vecFun v)))) = true) :
    ∀ s, dom.eval s = true → P (wtLimits s) := by
  intro s hs
  obtain ⟨v, hv, hd, hl⟩ := rep_of s
  have := List.all_eq_true.1 h v (List.mem_filter.2 ⟨hv, hd ▸ hs⟩)
  rw [← hl]; exact of_decide_eq_true this

/-- A test on the limits in force passes in some `dom` situation exactly when it passes at some point
of `domGrid`. -/
theorem exists_dom_iff (p : Limits → Bool) :
    (∃ s, dom.eval s = true ∧ p (wtLimits s) = true) ↔ domGrid.any (fun v => p (wtLimits (vecFun v))) = true := by
  constructor
  · rintro ⟨s, hs, hp⟩
    obtain ⟨v, hv, hd, hl⟩ := rep_of s
    exact List.any_eq_true.2 ⟨v, List.mem_filter.2 ⟨hv, hd ▸ hs⟩, hl ▸ hp⟩
  · intro h
    obtain ⟨v, hv, hp⟩ := List.any_eq_true.1 h
    exact ⟨vecFun v, (List.mem_filter.1 hv).2, hp⟩

/-! ## Coherence and compliability -/

/-- On every `dom` grid point, no floor is above a ceiling on the same quantity (so the extreme
choice meets the limits) and every coupling holds at the extreme choice. -/
theorem wt_coherent_grid :
    domGrid.all (fun v => decide (meets (wtLimits (vecFun v)) (extreme (wtLimits (vecFun v))) ∧
      coherentB (wtLimits (vecFun v)) wtCouplings = true)) = true := by decide

/-- **Coherence (proved over the encoding).** In every well-formed, deviation-free situation,
whatever the employer picks within the encoded ceilings, the encoded floors on daily rest and weekly
rest can still be given so that the working day and its daily rest fit into 24 hours and the week's
work and rests fit into 7 days (`wtCouplings`). The break floor (154(1)) and the minimum of working
days (148(5)) are met as well (`meets`), but they are in no coupling, so nothing is said about them
fitting.

A quantity with no ceiling and no floor in the situation is set to 0 by `extreme`, so this theorem
does not bound it; `wt_uncapped` lists those quantities. -/
theorem wt_coherent : ∀ s, dom.eval s = true → Coherent (wtLimits s) wtCouplings := by
  intro s hs
  have h := forall_dom (fun ls => meets ls (extreme ls) ∧ coherentB ls wtCouplings = true) wt_coherent_grid s hs
  exact (coherent_iff _ _ h.1).2 h.2

theorem wt_compliable_grid : domGrid.all (fun v => compliableB (wtLimits (vecFun v)) wtCouplings) = true := by
  decide

/-- **Compliability (sanity check, proved over the encoding).** In every well-formed,
deviation-free situation some choice of all quantities meets every encoded limit and every coupling.
Weaker than `wt_coherent`; reported only as a sanity check. -/
theorem wt_compliable : ∀ s, dom.eval s = true →
    ∃ q, meets (wtLimits s) q ∧ ∀ c ∈ wtCouplings, c.holds q = true := by
  intro s hs
  exact compliable_of (forall_dom (fun ls => compliableB ls wtCouplings = true)
    (by simpa using wt_compliable_grid) s hs)

/-! ## Liveness -/

/-- The rules of `wtLawOn` that no grid point meets (`DLaw.deadRules` over the grid). -/
def wtDeadOnGrid : List (GRule (Nat × Limit)) :=
  wtLawOn.rules.filter fun r => (grid Kmeas nSituation).all fun v => !r.cond.eval (vecFun v)

theorem wt_dead_search : wtDeadOnGrid = [] := by decide

/-- **No dead rule (proved over the encoding).** Every working-time rule, as encoded and restricted
to well-formed, deviation-free situations, applies in at least one such situation. -/
theorem wt_no_dead_rules : ∀ r ∈ wtLawOn.toLaw.rules, ¬ r.Dead := by
  intro r hr hdead
  simp only [GLaw.toLaw, List.mem_map] at hr
  obtain ⟨g, hg, rfl⟩ := hr
  have hn : g ∉ wtDeadOnGrid := by rw [wt_dead_search]; exact List.not_mem_nil
  cases h : (grid Kmeas nSituation).all (fun v => !g.cond.eval (vecFun v))
  · obtain ⟨v, -, hv⟩ := List.all_eq_false.1 h
    exact hdead (vecFun v) (by simpa using hv)
  · exact hn (List.mem_filter.2 ⟨hg, h⟩)

/-! ## Completeness -/

/-- The limit is a ceiling. -/
def isCeil : Limit → Bool
  | .atMost _ => true
  | .atLeast _ => false

/-- Some ceiling on quantity `i` is in force. -/
def ceilOn (ls : Limits) (i : Nat) : Bool := ls.any fun p => p.1 == i && isCeil p.2

/-- Some floor on quantity `i` is in force. -/
def floorOn (ls : Limits) (i : Nat) : Bool := ls.any fun p => p.1 == i && !isCeil p.2

theorem ceilOn_iff (ls : Limits) (i : Nat) : ceilOn ls i = true ↔ ∃ k, (i, Limit.atMost k) ∈ ls := by
  constructor
  · intro h
    obtain ⟨⟨j, l⟩, hm, hb⟩ := List.any_eq_true.1 h
    cases l with
    | atMost k => simp [isCeil] at hb; exact ⟨k, hb ▸ hm⟩
    | atLeast k => simp [isCeil] at hb
  · rintro ⟨k, hk⟩
    exact List.any_eq_true.2 ⟨_, hk, by simp [isCeil]⟩

theorem floorOn_iff (ls : Limits) (i : Nat) : floorOn ls i = true ↔ ∃ k, (i, Limit.atLeast k) ∈ ls := by
  constructor
  · intro h
    obtain ⟨⟨j, l⟩, hm, hb⟩ := List.any_eq_true.1 h
    cases l with
    | atMost k => simp [isCeil] at hb
    | atLeast k => simp [isCeil] at hb; exact ⟨k, hb ▸ hm⟩
  · rintro ⟨k, hk⟩
    exact List.any_eq_true.2 ⟨_, hk, by simp [isCeil]⟩

theorem wt_complete_grid :
    domGrid.all (fun v => let ls := wtLimits (vecFun v)
      ceilOn ls Q.otYear.idx && ceilOn ls Q.day.idx && floorOn ls Q.dailyRest.idx &&
        floorOn ls Q.weeklyRest.idx) = true := by
  decide

/-- **Completeness on the stated domain (proved over the encoding).** In every well-formed situation
with no deviation flag set, the encoded rules put in force a ceiling on yearly overtime (144(3) 170 h,
or 144(4) 230 h with consent, or 0 under 146(2)), a ceiling on the working day (144(3) 600 min), a
floor on daily rest (155(1) 720 min, or 155(2) 660 min under uneven working time) and a floor on
weekly rest (156(1) 1440 min).

The domain is `dom`. `WellFormed` excludes only a worker under the sixth case of 146(2) who works
full time ("dela krajši delovni čas"). `devAverage`, `devDailyRest`, `devWeeklyRest` and
`devContract` each displace one of these rules: `devAverage` the day ceiling (144(3), third
sentence), `devDailyRest` the daily rest floors and `devWeeklyRest` the weekly rest floor (158(2),
158(3)), `devContract` all of them (157). `devFullTime` is excluded with the other flags for a
uniform domain; it displaces 143(4), which is not among these rules. What a deviation puts in their
place is out of model. -/
theorem wt_complete : ∀ s, dom.eval s = true →
    (∃ k, (Q.otYear.idx, Limit.atMost k) ∈ wtLimits s) ∧ (∃ k, (Q.day.idx, Limit.atMost k) ∈ wtLimits s) ∧
    (∃ k, (Q.dailyRest.idx, Limit.atLeast k) ∈ wtLimits s) ∧
    (∃ k, (Q.weeklyRest.idx, Limit.atLeast k) ∈ wtLimits s) := by
  intro s hs
  have h := forall_dom (fun ls => (ceilOn ls Q.otYear.idx && ceilOn ls Q.day.idx && floorOn ls Q.dailyRest.idx &&
    floorOn ls Q.weeklyRest.idx) = true) (by simpa using wt_complete_grid) s hs
  simp only [Bool.and_eq_true] at h
  exact ⟨(ceilOn_iff _ _).1 h.1.1.1, (ceilOn_iff _ _).1 h.1.1.2, (floorOn_iff _ _).1 h.1.2,
    (floorOn_iff _ _).1 h.2⟩

/-! ## Two-sided quantities -/

/-- The quantities on which some rule of `wtLawOn` sets a floor and some rule sets a ceiling, in
`Q.all` order. Only on such a quantity can a floor be above a ceiling. -/
def twoSidedQs : List Q :=
  Q.all.filter fun q => (wtLawOnOf q).rules.any (fun r => !isCeil r.out.2) &&
    (wtLawOnOf q).rules.any (fun r => isCeil r.out.2)

/-- **Two-sided quantities (proved over the encoding).** Full time is the only quantity that the
encoded rules give both a floor (143(4)) and a ceiling (143(1)); every other quantity has floors only
or ceilings only. So `wt_consistent` can only bite on full time. -/
theorem wt_two_sided : twoSidedQs = [Q.fullTime] := by decide

/-! ## Unlimited quantities in the couplings -/

/-- The quantities that appear in some coupling, in `Q.all` order. -/
def couplingQs : List Q := Q.all.filter fun q => wtCouplings.any fun c => c.coeffs.any (·.1 == q.idx)

theorem couplingQs_eq :
    couplingQs = [.fullTime, .otWeek, .day, .dailyRest, .weeklyRest, .complementary, .weekWork] := by decide

/-- No limit of any kind on quantity `i` is in force. -/
def unlimitedOn (ls : Limits) (i : Nat) : Bool := ls.all fun p => p.1 != i

/-- **Unlimited coupling quantities (proved over the encoding).** Exactly two quantities that enter a
coupling have, in some well-formed, deviation-free situation, neither a ceiling nor a floor in force:

* `complementary` (147(1) complementary work for another employer): only capped (8 h) for a worker
  who works full time, so unlimited for a part-time worker (`fullTimeWorker = 0`);
* `weekWork` (148(6) working time in a week): only capped (56 h) under uneven or redistributed
  working time, so unlimited when `uneven = 0`.

`extreme` puts such a quantity at 0, so `wt_coherent` checks the weekly couplings without it in those
situations. This is a statement about the encoding; whether it reflects the law is for the fault
reading. -/
theorem wt_uncapped :
    couplingQs.filter (fun q => domGrid.any fun v => unlimitedOn (wtLimits (vecFun v)) q.idx) =
      [.complementary, .weekWork] := by
  decide

/-- `wt_uncapped` over every situation: a coupling quantity is unlimited in some `dom` situation
exactly when it is `complementary` or `weekWork`. -/
theorem wt_uncapped_iff (q : Q) :
    (q ∈ couplingQs ∧ ∃ s, dom.eval s = true ∧ unlimitedOn (wtLimits s) q.idx = true) ↔
      q ∈ [Q.complementary, Q.weekWork] := by
  rw [← wt_uncapped, List.mem_filter, exists_dom_iff (fun ls => unlimitedOn ls q.idx)]

/-- The literal reading of "no ceiling": coupling quantities with no ceiling in some `dom`
situation. Beside the two unlimited quantities of `wt_uncapped`, these are the two rest quantities,
which carry only floors (155, 156) by design: they are what the worker is guaranteed, and `extreme`
sets them at their floor. -/
theorem wt_no_ceiling_somewhere :
    couplingQs.filter (fun q => domGrid.any fun v => !ceilOn (wtLimits (vecFun v)) q.idx) =
      [.dailyRest, .weeklyRest, .complementary, .weekWork] := by
  decide

end SlLaw.ZDR1.WorkingTime.Audit

namespace SlLaw.ZDR1.Leave.Audit

open SlLaw.ZDR1.Leave

/-- **Leave floor (proved over the encoding).** For a worker with a 5-day week, the encoded minimum
annual leave is at least 20 working days (159(2): four weeks), whatever the 159(3) category and the
number of children under 15 (159(4)). -/
theorem leave_floor_ge_20 : ∀ c k, minLeaveDays 5 c k ≥ 20 := by
  intro c k
  simp only [minLeaveDays, weeksToDays]
  cases c <;> simp <;> omega

/-- **Leave parts fit (proved over the encoding).** For a worker with a 5-day week, the encoded
minimum annual leave always has room for one part of at least two weeks, 10 working days
(162(1), `minLongestPartDays 5 = 10`), whatever the category and the number of children. -/
theorem leave_parts_fit : ∀ c k, 10 ≤ minLeaveDays 5 c k := by
  intro c k
  simp only [minLeaveDays, weeksToDays]
  cases c <;> simp <;> omega

end SlLaw.ZDR1.Leave.Audit
