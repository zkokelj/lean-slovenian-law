/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Grid.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Measure

/-!
# Logic.Kernel.Grid: several measures, one finite grid

Most rules sort cases by several measures at once (a weight and a date, an amount and a count) and by yes/no features
(a feature is a measure that is 0 or 1). A law that compares measure `i` only with the thresholds it names for `i` cannot
tell apart two values of `i` between neighbouring thresholds. So, measure by measure, it is enough to look at `0` and the
named thresholds: the law is settled for every combination of values by checking a finite grid.

* `GCond.eval_repv`: a condition gives the same answer at `x` and at `repv K x`, where each measure is replaced by the
  largest of `0` and its thresholds not above it.
* `GLaw.consistent_iff`: a law over `n` measures is consistent for every combination of values exactly when the search over
  the grid (at most `∏ (kᵢ + 1)` points) finds no clash.
-/

namespace Logic

/-- A condition on measures `0, 1, …`, built from thresholds. -/
inductive GCond where
  | under (i k : Nat)      -- measure `i` is less than `k`
  | atLeast (i k : Nat)    -- measure `i` is `k` or more
  | both (a b : GCond)
  | either (a b : GCond)
  | neg (a : GCond)
  | always
  deriving Repr

namespace GCond

def eval (x : Nat → Nat) : GCond → Bool
  | under i k => decide (x i < k)
  | atLeast i k => decide (k ≤ x i)
  | both a b => a.eval x && b.eval x
  | either a b => a.eval x || b.eval x
  | neg a => !a.eval x
  | always => true

/-- The (measure, threshold) pairs a condition names. -/
def consts : GCond → List (Nat × Nat)
  | under i k | atLeast i k => [(i, k)]
  | both a b | either a b => a.consts ++ b.consts
  | neg a => a.consts
  | always => []

/-- A condition looks only at the measures it names. -/
theorem eval_congr (c : GCond) (x y : Nat → Nat) (h : ∀ p ∈ c.consts, x p.1 = y p.1) : c.eval x = c.eval y := by
  induction c with
  | under i k => simp only [eval]; rw [h (i, k) (List.Mem.head _)]
  | atLeast i k => simp only [eval]; rw [h (i, k) (List.Mem.head _)]
  | both a b iha ihb =>
    simp only [eval, consts] at *
    rw [iha fun p hp => h p (List.mem_append_left _ hp), ihb fun p hp => h p (List.mem_append_right _ hp)]
  | either a b iha ihb =>
    simp only [eval, consts] at *
    rw [iha fun p hp => h p (List.mem_append_left _ hp), ihb fun p hp => h p (List.mem_append_right _ hp)]
  | neg a ih => simp only [eval, consts] at *; rw [ih h]
  | always => rfl

end GCond

/-- The thresholds named for measure `i`. -/
def thresholdsOn (K : List (Nat × Nat)) (i : Nat) : List Nat :=
  K.filterMap fun p => if p.1 = i then some p.2 else none

theorem mem_thresholdsOn {K : List (Nat × Nat)} {i k : Nat} (h : (i, k) ∈ K) : k ∈ thresholdsOn K i :=
  List.mem_filterMap.2 ⟨(i, k), h, by simp⟩

/-- Each measure replaced by the largest of `0` and its thresholds not above it. -/
def repv (K : List (Nat × Nat)) (x : Nat → Nat) : Nat → Nat := fun i => rep (thresholdsOn K i) (x i)

theorem decide_congr' {p q : Prop} [Decidable p] [Decidable q] (h : p ↔ q) : decide p = decide q := by
  by_cases hp : p
  · rw [decide_eq_true hp, decide_eq_true (h.1 hp)]
  · rw [decide_eq_false hp, decide_eq_false fun hq => hp (h.2 hq)]

/-- A condition built from thresholds in `K` cannot tell `x` from `repv K x`. -/
theorem GCond.eval_repv (c : GCond) (K : List (Nat × Nat)) (hK : ∀ p ∈ c.consts, p ∈ K) (x : Nat → Nat) :
    c.eval (repv K x) = c.eval x := by
  induction c with
  | under i k =>
    have := rep_lt_iff (x := x i) (mem_thresholdsOn (hK (i, k) (List.Mem.head _)))
    exact decide_congr' this
  | atLeast i k =>
    have := rep_lt_iff (x := x i) (mem_thresholdsOn (hK (i, k) (List.Mem.head _)))
    exact decide_congr' (by rw [← Nat.not_lt, ← Nat.not_lt]; exact not_congr this)
  | both a b iha ihb =>
    simp only [GCond.eval, GCond.consts] at *
    rw [iha fun p h => hK p (List.mem_append_left _ h), ihb fun p h => hK p (List.mem_append_right _ h)]
  | either a b iha ihb =>
    simp only [GCond.eval, GCond.consts] at *
    rw [iha fun p h => hK p (List.mem_append_left _ h), ihb fun p h => hK p (List.mem_append_right _ h)]
  | neg a ih =>
    simp only [GCond.eval, GCond.consts] at *
    rw [ih hK]
  | always => rfl

/-- The grid for measures `0 … n-1`: every vector whose `i`-th entry is `0` or a threshold named for `i`. -/
def grid (K : List (Nat × Nat)) : Nat → List (List Nat)
  | 0 => [[]]
  | n + 1 => (grid K n).flatMap fun v => (0 :: thresholdsOn K n).map fun k => v ++ [k]

/-- A vector read as values of the measures. -/
def vecFun (v : List Nat) : Nat → Nat := fun i => (v[i]?).getD 0

/-- The first `n` measures of `x`, as a vector. -/
def take (x : Nat → Nat) : Nat → List Nat
  | 0 => []
  | n + 1 => take x n ++ [x n]

theorem take_length (x : Nat → Nat) (n : Nat) : (take x n).length = n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [take, ih]

theorem vecFun_take (x : Nat → Nat) (n i : Nat) (h : i < n) : vecFun (take x n) i = x i := by
  induction n with
  | zero => exact absurd h (Nat.not_lt_zero _)
  | succ n ih =>
    simp only [vecFun, take, List.getElem?_append, take_length]
    by_cases hi : i < n
    · rw [if_pos hi]; exact ih hi
    · have : i = n := by omega
      subst this
      simp

theorem take_repv_mem (K : List (Nat × Nat)) (x : Nat → Nat) (n : Nat) : take (repv K x) n ∈ grid K n := by
  induction n with
  | zero => exact List.Mem.head _
  | succ n ih =>
    simp only [take, grid, List.mem_flatMap, List.mem_map]
    exact ⟨_, ih, repv K x n, rep_mem _ _, rfl⟩

/-- A rule over measures: a condition and a fixed outcome. -/
structure GRule (Out : Type) where
  cite : String := ""
  cond : GCond
  out : Out

/-- A law over measures `0 … n-1`. -/
structure GLaw (Out : Type) where
  measures : Nat
  rules : List (GRule Out)
  clash : Out → Out → Bool

namespace GLaw

variable {Out : Type} (L : GLaw Out)

/-- The law over every combination of values of the measures. -/
def toLaw : Law (Nat → Nat) Out :=
  ⟨L.rules.map fun r => ⟨r.cite, fun x => r.cond.eval x = true, fun _ => r.out⟩, fun a b => L.clash a b = true⟩

/-- The same law over vectors, for the search. -/
def toDLaw : DLaw (List Nat) Out := ⟨L.rules.map fun r => ⟨r.cite, fun v => r.cond.eval (vecFun v), fun _ => r.out⟩, L.clash⟩

def consts : List (Nat × Nat) := L.rules.flatMap fun r => r.cond.consts

/-- The law names only measures below `measures`. -/
def WellScoped : Prop := ∀ p ∈ L.consts, p.1 < L.measures

instance : Decidable L.WellScoped := inferInstanceAs (Decidable (∀ p ∈ L.consts, p.1 < L.measures))

/-- **The grid settles every value.** A law over several measures is consistent for every combination of values exactly
when the search over its grid finds no clash. -/
theorem consistent_iff (hs : L.WellScoped) :
    L.toLaw.Consistent ↔ L.toDLaw.contradictions (grid L.consts L.measures) = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    rintro ⟨v, r₁, r₂⟩ hm
    obtain ⟨_, hr₁, hr₂, t₁, t₂, cl⟩ := (L.toDLaw.mem_contradictions).1 hm
    simp only [toDLaw, List.mem_map] at hr₁ hr₂
    obtain ⟨g₁, hg₁, rfl⟩ := hr₁
    obtain ⟨g₂, hg₂, rfl⟩ := hr₂
    exact h (vecFun v) g₁.out g₂.out ⟨_, List.mem_map_of_mem hg₁, t₁, rfl⟩ ⟨_, List.mem_map_of_mem hg₂, t₂, rfl⟩ cl
  · intro h x o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hcl
    simp only [toLaw, List.mem_map] at m₁ m₂
    obtain ⟨g₁, hg₁, rfl⟩ := m₁
    obtain ⟨g₂, hg₂, rfl⟩ := m₂
    subst y₁; subst y₂
    let v := take (repv L.consts x) L.measures
    have same : ∀ g ∈ L.rules, g.cond.eval (vecFun v) = g.cond.eval x := by
      intro g hg
      have sub : ∀ p ∈ g.cond.consts, p ∈ L.consts := fun p hp => List.mem_flatMap.2 ⟨g, hg, hp⟩
      exact (g.cond.eval_congr (vecFun v) (repv L.consts x) fun p hp => vecFun_take _ _ _ (hs p (sub p hp))).trans
        (g.cond.eval_repv L.consts sub x)
    have : (v, ⟨g₁.cite, fun v => g₁.cond.eval (vecFun v), fun _ => g₁.out⟩,
        ⟨g₂.cite, fun v => g₂.cond.eval (vecFun v), fun _ => g₂.out⟩) ∈ L.toDLaw.contradictions (grid L.consts L.measures) :=
      (L.toDLaw.mem_contradictions).2 ⟨take_repv_mem _ _ _, List.mem_map_of_mem hg₁, List.mem_map_of_mem hg₂,
        (show g₁.cond.eval (vecFun v) = true by rw [same g₁ hg₁]; exact c₁),
        (show g₂.cond.eval (vecFun v) = true by rw [same g₂ hg₂]; exact c₂), hcl⟩
    rw [h] at this
    exact List.not_mem_nil this

/-- The domain's thresholds join the law's in the grid for gaps. -/
def gapConsts (dom : GCond) : List (Nat × Nat) := L.consts ++ dom.consts

/-- **No gap anywhere, checked on the grid.** A law over several measures is complete on a domain given by a condition
exactly when the search over the grid of the law's and the domain's thresholds finds no gap. -/
theorem complete_iff (dom : GCond) (hs : ∀ p ∈ L.gapConsts dom, p.1 < L.measures) :
    L.toLaw.Complete (fun x => dom.eval x = true) ↔
      L.toDLaw.gaps (grid (L.gapConsts dom) L.measures) (fun v => dom.eval (vecFun v)) = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    intro v hm
    simp only [DLaw.gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true'] at hm
    obtain ⟨_, hd, hn⟩ := hm
    obtain ⟨o, r, hr, hc, _⟩ := h (vecFun v) hd
    simp only [toLaw, List.mem_map] at hr
    obtain ⟨g, hg, rfl⟩ := hr
    have := hn _ (List.mem_map_of_mem hg)
    simp only at this hc
    rw [hc] at this
    exact Bool.noConfusion this
  · intro h x hd
    apply Classical.byContradiction
    intro hn
    let K := L.gapConsts dom
    let v := take (repv K x) L.measures
    have back : ∀ c : GCond, (∀ p ∈ c.consts, p ∈ K) → c.eval (vecFun v) = c.eval x := fun c sub =>
      (c.eval_congr (vecFun v) (repv K x) fun p hp => vecFun_take _ _ _ (hs p (sub p hp))).trans (c.eval_repv K sub x)
    have : v ∈ L.toDLaw.gaps (grid K L.measures) (fun v => dom.eval (vecFun v)) := by
      simp only [DLaw.gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true']
      refine ⟨take_repv_mem _ _ _, ?_, fun r hr => ?_⟩
      · rw [back dom fun p hp => List.mem_append_right _ hp]; exact hd
      · simp only [toDLaw, List.mem_map] at hr
        obtain ⟨g, hg, rfl⟩ := hr
        show g.cond.eval (vecFun v) = false
        rw [back g.cond fun p hp => List.mem_append_left _ (List.mem_flatMap.2 ⟨g, hg, hp⟩)]
        cases e : g.cond.eval x
        · rfl
        · exact absurd ⟨g.out, _, List.mem_map_of_mem hg, e, rfl⟩ hn
    rw [h] at this
    exact List.not_mem_nil this

end GLaw

/-- **Words against intent, checked on the grid.** Two conditions over `n` measures (the words of a rule and the intent
the law states for it) agree for every combination of values exactly when they agree on the grid of their thresholds.
So whether a rule is inverted is decided by a finite search. -/
theorem GCond.agree_iff (c₁ c₂ : GCond) (n : Nat) (hs : ∀ p ∈ c₁.consts ++ c₂.consts, p.1 < n) :
    (∀ x, c₁.eval x = c₂.eval x) ↔
      (grid (c₁.consts ++ c₂.consts) n).all (fun v => c₁.eval (vecFun v) == c₂.eval (vecFun v)) = true := by
  constructor
  · intro h
    simp only [List.all_eq_true, beq_iff_eq]
    exact fun v _ => h (vecFun v)
  · intro h x
    simp only [List.all_eq_true, beq_iff_eq] at h
    let K := c₁.consts ++ c₂.consts
    let v := take (repv K x) n
    have back : ∀ c : GCond, (∀ p ∈ c.consts, p ∈ K) → c.eval (vecFun v) = c.eval x := fun c sub =>
      (c.eval_congr (vecFun v) (repv K x) fun p hp => vecFun_take _ _ _ (hs p (sub p hp))).trans (c.eval_repv K sub x)
    rw [← back c₁ fun p hp => List.mem_append_left _ hp, ← back c₂ fun p hp => List.mem_append_right _ hp]
    exact h v (take_repv_mem _ _ _)

end Logic
