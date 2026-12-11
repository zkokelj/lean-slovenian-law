/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Measure.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Search

/-!
# Logic.Kernel.Measure: thresholds settle every value

Most rules sort by a measure (an amount, a speed, a date, an age) against thresholds the text names. The values of a
measure are endless, yet a law that compares it only with thresholds `k₁, …, kₙ` treats alike all values between two
neighbouring thresholds. So it is enough to look at `0` and the thresholds themselves:

* `rep K x` is the largest of `0, k₁, …, kₙ` not above `x`; `Cond.eval_rep` proves every condition built from the
  thresholds gives the same answer at `x` and at `rep K x`.
* `NLaw.consistent_iff` and `NLaw.complete_iff`: a law over a measure is consistent (complete) for *every* value
  exactly when the search over at most `n + 1` values finds no clash (no gap).

The gap of 33 CFR 207.187(c) at exactly 2 miles an hour, and the soundness of its repair over every speed, follow by
computation (`Logic.Discovery`).
-/

namespace Logic

/-- A condition on a measure, built from thresholds. -/
inductive Cond where
  | under (k : Nat)       -- the measure is less than `k`
  | atLeast (k : Nat)     -- the measure is `k` or more
  | both (a b : Cond)
  | either (a b : Cond)
  | neg (a : Cond)
  | always
  deriving Repr

namespace Cond

def eval (x : Nat) : Cond → Bool
  | under k => decide (x < k)
  | atLeast k => decide (k ≤ x)
  | both a b => a.eval x && b.eval x
  | either a b => a.eval x || b.eval x
  | neg a => !a.eval x
  | always => true

def consts : Cond → List Nat
  | under k | atLeast k => [k]
  | both a b | either a b => a.consts ++ b.consts
  | neg a => a.consts
  | always => []

end Cond

/-- The largest of `0` and the thresholds `K` that is not above `x`. -/
def rep : List Nat → Nat → Nat
  | [], _ => 0
  | k :: ks, x => if k ≤ x then max k (rep ks x) else rep ks x

theorem rep_le (K : List Nat) (x : Nat) : rep K x ≤ x := by
  induction K with
  | nil => exact Nat.zero_le _
  | cons k ks ih =>
    simp only [rep]
    split <;> omega

theorem rep_mem (K : List Nat) (x : Nat) : rep K x ∈ 0 :: K := by
  induction K with
  | nil => exact List.Mem.head _
  | cons k ks ih =>
    simp only [rep]
    split
    · rcases Nat.le_total k (rep ks x) with h | h
      · rw [Nat.max_eq_right h]
        rcases List.mem_cons.1 ih with h' | h'
        · exact List.mem_cons.2 (Or.inl h')
        · exact List.mem_cons.2 (Or.inr (List.mem_cons.2 (Or.inr h')))
      · rw [Nat.max_eq_left h]; exact List.mem_cons.2 (Or.inr (List.Mem.head _))
    · rcases List.mem_cons.1 ih with h' | h'
      · exact List.mem_cons.2 (Or.inl h')
      · exact List.mem_cons.2 (Or.inr (List.mem_cons.2 (Or.inr h')))

theorem le_rep {K : List Nat} {x k : Nat} (hk : k ∈ K) (hx : k ≤ x) : k ≤ rep K x := by
  induction K with
  | nil => cases hk
  | cons j js ih =>
    simp only [rep]
    rcases List.mem_cons.1 hk with rfl | h
    · rw [if_pos hx]; exact Nat.le_max_left _ _
    · split
      · exact Nat.le_trans (ih h) (Nat.le_max_right _ _)
      · exact ih h

theorem rep_lt_iff {K : List Nat} {x k : Nat} (hk : k ∈ K) : rep K x < k ↔ x < k :=
  ⟨fun h => Nat.lt_of_not_le fun hx => Nat.not_le_of_lt h (le_rep hk hx),
   fun h => Nat.lt_of_le_of_lt (rep_le K x) h⟩

/-- A condition built from thresholds in `K` cannot tell `x` from `rep K x`. -/
theorem Cond.eval_rep (c : Cond) (K : List Nat) (hK : ∀ k ∈ c.consts, k ∈ K) (x : Nat) :
    c.eval (rep K x) = c.eval x := by
  induction c with
  | under k =>
    have := rep_lt_iff (x := x) (hK k (List.Mem.head _))
    simp only [Cond.eval]
    by_cases h : x < k
    · rw [decide_eq_true h, decide_eq_true (this.2 h)]
    · rw [decide_eq_false h, decide_eq_false (fun h' => h (this.1 h'))]
  | atLeast k =>
    have := rep_lt_iff (x := x) (hK k (List.Mem.head _))
    simp only [Cond.eval]
    by_cases h : k ≤ x
    · rw [decide_eq_true h, decide_eq_true (Nat.le_of_not_lt fun h' => Nat.not_le_of_lt (this.1 h') h)]
    · rw [decide_eq_false h, decide_eq_false (fun h' => h (Nat.le_of_not_lt fun h'' => Nat.not_le_of_lt (this.2 h'') h'))]
  | both a b iha ihb =>
    simp only [Cond.eval, Cond.consts] at *
    rw [iha fun k h => hK k (List.mem_append_left _ h), ihb fun k h => hK k (List.mem_append_right _ h)]
  | either a b iha ihb =>
    simp only [Cond.eval, Cond.consts] at *
    rw [iha fun k h => hK k (List.mem_append_left _ h), ihb fun k h => hK k (List.mem_append_right _ h)]
  | neg a ih =>
    simp only [Cond.eval, Cond.consts] at *
    rw [ih hK]
  | always => rfl

/-- A rule over a measure: a condition on the measure and a fixed outcome. -/
structure NRule (Out : Type) where
  cite : String := ""
  cond : Cond
  out : Out

/-- A law over a measure. -/
structure NLaw (Out : Type) where
  rules : List (NRule Out)
  clash : Out → Out → Bool

namespace NLaw

variable {Out : Type} (L : NLaw Out)

def toDLaw : DLaw Nat Out := ⟨L.rules.map fun r => ⟨r.cite, r.cond.eval, fun _ => r.out⟩, L.clash⟩

/-- Every threshold the law names. -/
def consts : List Nat := L.rules.flatMap fun r => r.cond.consts

/-- The values worth looking at: `0` and the thresholds. -/
def points (extra : List Nat := []) : List Nat := 0 :: (L.consts ++ extra)

theorem test_rep (extra : List Nat) (r : DRule Nat Out) (hr : r ∈ L.toDLaw.rules) (x : Nat) :
    r.test (rep (L.consts ++ extra) x) = r.test x := by
  simp only [toDLaw, List.mem_map] at hr
  obtain ⟨n, hn, rfl⟩ := hr
  exact n.cond.eval_rep _ (fun k hk => List.mem_append_left _ (List.mem_flatMap.2 ⟨n, hn, hk⟩)) x

theorem yields_const (r : DRule Nat Out) (hr : r ∈ L.toDLaw.rules) (x y : Nat) : r.yields x = r.yields y := by
  simp only [toDLaw, List.mem_map] at hr
  obtain ⟨n, _, rfl⟩ := hr
  rfl

/-- A law over a measure is consistent for every value exactly when the search over its thresholds finds no clash. -/
theorem consistent_iff : L.toDLaw.toLaw.Consistent ↔ L.toDLaw.contradictions L.points = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    rintro ⟨c, r₁, r₂⟩ hm
    exact (L.toDLaw.contradiction_of_mem hm).inconsistent h
  · intro h c o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hcl
    simp only [DLaw.toLaw, List.mem_map] at m₁ m₂
    obtain ⟨d₁, hd₁, rfl⟩ := m₁
    obtain ⟨d₂, hd₂, rfl⟩ := m₂
    subst y₁; subst y₂
    have hp : rep (L.consts ++ []) c ∈ L.points := rep_mem _ _
    have : (rep (L.consts ++ []) c, d₁, d₂) ∈ L.toDLaw.contradictions L.points := by
      refine (L.toDLaw.mem_contradictions).2 ⟨hp, hd₁, hd₂, ?_, ?_, ?_⟩
      · rw [L.test_rep [] d₁ hd₁]; exact c₁
      · rw [L.test_rep [] d₂ hd₂]; exact c₂
      · rw [L.yields_const d₁ hd₁ _ c, L.yields_const d₂ hd₂ _ c]; exact hcl
    rw [h] at this
    exact List.not_mem_nil this

/-- A law over a measure is complete on a domain given by a condition exactly when the search over the thresholds of
the law and of the domain finds no gap. -/
theorem complete_iff (dom : Cond) :
    L.toDLaw.toLaw.Complete (fun x => dom.eval x = true) ↔ L.toDLaw.gaps (L.points dom.consts) dom.eval = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    intro c hm
    simp only [DLaw.gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true'] at hm
    obtain ⟨_, hd, hn⟩ := hm
    obtain ⟨o, r, hr, hc, _⟩ := h c hd
    simp only [DLaw.toLaw, List.mem_map] at hr
    obtain ⟨d, hd', rfl⟩ := hr
    have := hn d hd'
    simp only [DRule.toRule] at hc
    rw [hc] at this
    exact Bool.noConfusion this
  · intro h c hd
    apply Classical.byContradiction
    intro hn
    let K := L.consts ++ dom.consts
    have hdr : dom.eval (rep K c) = true := by
      rw [dom.eval_rep K (fun k hk => List.mem_append_right _ hk)]; exact hd
    have : rep K c ∈ L.toDLaw.gaps (L.points dom.consts) dom.eval := by
      simp only [DLaw.gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true']
      refine ⟨rep_mem _ _, hdr, fun r hr => ?_⟩
      have ht : r.test (rep K c) = r.test c := by
        simp only [toDLaw, List.mem_map] at hr
        obtain ⟨n, hn, rfl⟩ := hr
        exact n.cond.eval_rep K (fun k hk => List.mem_append_left _ (List.mem_flatMap.2 ⟨n, hn, hk⟩)) c
      rw [ht]
      cases ht' : r.test c
      · rfl
      · exact absurd ⟨r.yields c, r.toRule, List.mem_map_of_mem hr, ht', rfl⟩ hn
    rw [h] at this
    exact List.not_mem_nil this

end NLaw

end Logic
