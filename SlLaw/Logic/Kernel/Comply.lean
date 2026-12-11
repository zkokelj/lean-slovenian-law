/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Comply.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Law
import SlLaw.Logic.Kernel.Norm

/-!
# Logic.Kernel.Comply: consistency is the possibility of compliance

What makes two outcomes clash? Not a table drawn up by hand: two outcomes clash when nothing one could do, no value one
could choose, complies with both. This file gives each kind of outcome its meaning (what it asks of conduct or of a
value) and proves, for each, the single idea behind consistency:

**a law is consistent exactly when, in every case, it is possible to comply with everything it says there.**

* `consistent_of_compliable`: for any outcomes whose clash means "no way to comply with both", a law with which compliance
  is always possible is consistent.
* Duties and permissions (`Norm.clash_iff`, `Norm.consistent_iff_compliable`): the four outcomes must, must not, may, need
  not ask which of doing and not doing the act are lawful; two clash exactly when no lawful conduct fits both (the
  square of opposition of deontic logic), and a law of them is consistent exactly when lawful conduct exists in every case.
* Figures (`values_consistent_iff_compliable`): a law fixing values is consistent exactly when some value meets every
  figure it gives.
* Limits (`Limit.clash_iff`, `Limit.consistent_iff_compliable`): floors and ceilings clash only as a floor above a ceiling;
  two ceilings, or two floors, never do. A law of limits is consistent exactly when some value meets every limit in force:
  pairwise agreement is enough (Helly's theorem on the line). This is why two limits that only restrict are no fault.
-/

namespace Logic

/-- What an outcome asks of the world: `sat o w` when the world `w` (a course of conduct, a value) complies with `o`. -/
structure Semantics (Out W : Type) where
  sat : Out → W → Prop

namespace Law

variable {Case Out W : Type}

/-- Compliance is possible: in every case some world complies with every outcome the law gives there. -/
def Compliable (L : Law Case Out) (S : Semantics Out W) : Prop :=
  ∀ c, ∃ w, ∀ o, L.Yields c o → S.sat o w

/-- If two outcomes clash only when no world complies with both, a law with which compliance is always possible is
consistent. -/
theorem consistent_of_compliable (L : Law Case Out) (S : Semantics Out W)
    (hclash : ∀ a b, L.clash a b → ¬ ∃ w, S.sat a w ∧ S.sat b w) (h : L.Compliable S) : L.Consistent := by
  intro c o₁ o₂ h₁ h₂ hcl
  obtain ⟨w, hw⟩ := h c
  exact hclash o₁ o₂ hcl ⟨w, hw o₁ h₁, hw o₂ h₂⟩

end Law

/-! ## Duties and permissions -/

/-- Lawful conduct: whether doing the act is lawful, and whether not doing it is. -/
structure Conduct where
  doing : Bool
  notDoing : Bool

/-- What each norm asks of lawful conduct. -/
def Norm.allows : Norm → Conduct → Bool
  | .must, k => k.doing && !k.notDoing
  | .mustNot, k => !k.doing && k.notDoing
  | .may, k => k.doing
  | .mayNot, k => k.notDoing

abbrev Norm.sat (a : Norm) (k : Conduct) : Prop := a.allows k = true

def Norm.semantics : Semantics Norm Conduct := ⟨Norm.sat⟩

/-- There are four kinds of conduct. -/
theorem exists_conduct (P : Conduct → Prop) :
    (∃ k, P k) ↔ P ⟨false, false⟩ ∨ P ⟨false, true⟩ ∨ P ⟨true, false⟩ ∨ P ⟨true, true⟩ := by
  constructor
  · rintro ⟨⟨d, n⟩, h⟩
    cases d <;> cases n
    · exact Or.inl h
    · exact Or.inr (Or.inl h)
    · exact Or.inr (Or.inr (Or.inl h))
    · exact Or.inr (Or.inr (Or.inr h))
  · rintro (h | h | h | h) <;> exact ⟨_, h⟩

/-- Two norms clash exactly when no lawful conduct fits both. -/
theorem Norm.clash_iff (a b : Norm) : Norm.Clash a b ↔ ¬ ∃ k, a.sat k ∧ b.sat k := by
  rw [exists_conduct]
  cases a <;> cases b <;> decide

/-- A law of duties and permissions is consistent exactly when, in every case, some lawful conduct complies with all it
says there. -/
theorem Norm.consistent_iff_compliable {Case : Type} (L : Law Case Norm) (hclash : L.clash = Norm.Clash) :
    L.Consistent ↔ L.Compliable Norm.semantics := by
  constructor
  · intro h c
    classical
    have nc : ∀ o o', L.Yields c o → L.Yields c o' → ¬ Norm.Clash o o' := fun o o' h₁ h₂ => by
      have := h c o o' h₁ h₂; rwa [hclash] at this
    refine ⟨⟨decide (∃ o, L.Yields c o ∧ (o = .must ∨ o = .may)),
             decide (∃ o, L.Yields c o ∧ (o = .mustNot ∨ o = .mayNot))⟩, ?_⟩
    intro o ho
    show Norm.allows o _ = true
    cases o <;> simp only [Norm.allows, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq, decide_eq_false_iff_not]
    · refine ⟨⟨.must, ho, Or.inl rfl⟩, ?_⟩
      rintro ⟨o', h', rfl | rfl⟩ <;> exact nc _ _ ho h' trivial
    · refine ⟨?_, ⟨.mustNot, ho, Or.inl rfl⟩⟩
      rintro ⟨o', h', rfl | rfl⟩ <;> exact nc _ _ ho h' trivial
    · exact ⟨.may, ho, Or.inr rfl⟩
    · exact ⟨.mayNot, ho, Or.inr rfl⟩
  · exact Law.consistent_of_compliable L Norm.semantics fun a b hcl => by
      rw [hclash] at hcl; exact (Norm.clash_iff a b).1 hcl

/-! ## Figures -/

/-- A figure asks for exactly its value. -/
def exact (V : Type) : Semantics V V := ⟨fun v w => w = v⟩

/-- A law fixing values is consistent exactly when, in every case, one value meets every figure it gives there. -/
theorem values_consistent_iff_compliable {Case V : Type} [Inhabited V] (L : Law Case V)
    (hclash : ∀ a b, L.clash a b ↔ a ≠ b) : L.Consistent ↔ L.Compliable (exact V) := by
  constructor
  · intro h c
    by_cases e : ∃ o, L.Yields c o
    · obtain ⟨o, ho⟩ := e
      refine ⟨o, fun o' h' => ?_⟩
      exact Classical.byContradiction fun ne => h c o o' ho h' ((hclash o o').2 fun eq => ne eq)
    · exact ⟨default, fun o h' => absurd ⟨o, h'⟩ e⟩
  · exact Law.consistent_of_compliable L (exact V) fun a b hcl ⟨w, ha, hb⟩ =>
      (hclash a b).1 hcl (ha.symm.trans hb)

/-! ## Limits -/

/-- A limit on a quantity: a floor or a ceiling. -/
inductive Limit where
  | atLeast (k : Nat)
  | atMost (k : Nat)

def Limit.sat : Limit → Nat → Prop
  | .atLeast k, x => k ≤ x
  | .atMost k, x => x ≤ k

def Limit.semantics : Semantics Limit Nat := ⟨Limit.sat⟩

/-- Limits clash only as a floor above a ceiling. -/
def Limit.Clash : Limit → Limit → Prop
  | .atLeast a, .atMost b => b < a
  | .atMost b, .atLeast a => b < a
  | _, _ => False

/-- Two limits clash exactly when no value meets both: two ceilings or two floors never do. -/
theorem Limit.clash_iff (a b : Limit) : Limit.Clash a b ↔ ¬ ∃ x, a.sat x ∧ b.sat x := by
  cases a <;> cases b <;> simp only [Limit.Clash, Limit.sat]
  · exact ⟨False.elim, fun h => h ⟨_, Nat.le_max_left _ _, Nat.le_max_right _ _⟩⟩
  · rename_i a b
    exact ⟨fun h ⟨x, h₁, h₂⟩ => by omega, fun h => Classical.byContradiction fun n => h ⟨a, Nat.le_refl a, by omega⟩⟩
  · rename_i b a
    exact ⟨fun h ⟨x, h₁, h₂⟩ => by omega, fun h => Classical.byContradiction fun n => h ⟨a, by omega, Nat.le_refl a⟩⟩
  · exact ⟨False.elim, fun h => h ⟨0, Nat.zero_le _, Nat.zero_le _⟩⟩

/-- The largest of a list of numbers (0 for none). -/
def maxl : List Nat → Nat
  | [] => 0
  | x :: xs => max x (maxl xs)

theorem le_maxl {xs : List Nat} {x : Nat} (h : x ∈ xs) : x ≤ maxl xs := by
  induction xs with
  | nil => cases h
  | cons y ys ih =>
    rcases List.mem_cons.1 h with rfl | h
    · exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih h) (Nat.le_max_right _ _)

theorem maxl_zero_or_mem (xs : List Nat) : maxl xs = 0 ∨ maxl xs ∈ xs := by
  induction xs with
  | nil => exact Or.inl rfl
  | cons y ys ih =>
    simp only [maxl]
    rcases Nat.le_total y (maxl ys) with h | h
    · rw [Nat.max_eq_right h]
      rcases ih with h' | h'
      · exact Or.inl h'
      · exact Or.inr (List.mem_cons_of_mem _ h')
    · rw [Nat.max_eq_left h]; exact Or.inr (List.Mem.head _)

/-- **Helly on the line.** A law of floors and ceilings is consistent exactly when, in every case, one value meets every
limit in force there: limits that agree two by two all agree together. -/
theorem Limit.consistent_iff_compliable {Case : Type} (L : Law Case Limit) (hclash : L.clash = Limit.Clash) :
    L.Consistent ↔ L.Compliable Limit.semantics := by
  constructor
  · intro h c
    classical
    let floors := (L.rules.filter fun r => decide (r.covers c)).filterMap fun r =>
      match r.yields c with
      | .atLeast k => some k
      | .atMost _ => none
    have floor_mem : ∀ k, L.Yields c (.atLeast k) → k ∈ floors := by
      intro k ⟨r, hr, hc, hy⟩
      simp only [floors, List.mem_filterMap, List.mem_filter, decide_eq_true_eq]
      exact ⟨r, ⟨hr, hc⟩, by rw [hy]⟩
    have floor_yields : ∀ k ∈ floors, L.Yields c (.atLeast k) := by
      intro k hk
      simp only [floors, List.mem_filterMap, List.mem_filter, decide_eq_true_eq] at hk
      obtain ⟨r, ⟨hr, hc⟩, hy⟩ := hk
      refine ⟨r, hr, hc, ?_⟩
      revert hy
      cases r.yields c <;> simp
    refine ⟨maxl floors, fun o ho => ?_⟩
    cases o with
    | atLeast k => exact le_maxl (floor_mem k ho)
    | atMost b =>
      show maxl floors ≤ b
      rcases maxl_zero_or_mem floors with h0 | hm
      · rw [h0]; exact Nat.zero_le _
      · have nc := h c _ _ (floor_yields _ hm) ho
        rw [hclash] at nc
        exact Nat.le_of_not_lt nc
  · exact Law.consistent_of_compliable L Limit.semantics fun a b hcl => by
      rw [hclash] at hcl; exact (Limit.clash_iff a b).1 hcl

/-! ## Each contradiction, said plainly -/

/-- A contradiction between norms means that, in its case, no lawful conduct complies with the law. -/
theorem Norm.not_compliable {Case : Type} {L : Law Case Norm} (hclash : L.clash = Norm.Clash) (x : Contradiction L) :
    ¬ L.Compliable Norm.semantics :=
  fun h => x.inconsistent ((Norm.consistent_iff_compliable L hclash).2 h)

/-- Two figures for one quantity mean that, in their case, no value complies with the law. -/
theorem values_not_compliable {Case V : Type} {L : Law Case V} (hclash : ∀ a b, L.clash a b → a ≠ b)
    (x : Contradiction L) : ¬ L.Compliable (exact V) :=
  fun h => x.inconsistent (Law.consistent_of_compliable L (exact V)
    (fun a b hcl ⟨_, ha, hb⟩ => hclash a b hcl (ha.symm.trans hb)) h)

end Logic
