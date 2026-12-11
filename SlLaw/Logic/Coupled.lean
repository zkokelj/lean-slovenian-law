import SlLaw.Logic.Kernel.Comply

/-!
# Coupled limits

The kernel's `Limit` bounds one quantity at a time. Working-time law also couples quantities:
a working day and the daily rest that follows it must fit into 24 hours. This module adds

* `Limits`: floors and ceilings on numbered quantities;
* `Coupling`: a linear bound `Σ k·q i ≤ bound` over several quantities;
* `Coherent`: whatever the employer picks within the limits, the protective floors can still be
  given so that every coupling holds;
* `coherent_iff`: coherence is decided by one vector, `extreme` (each ceiling-limited quantity at
  its least ceiling, every other quantity at its greatest floor).
-/

namespace Logic.Coupled

/-! ## Limits on numbered quantities -/

/-- A list of limits, each paired with the index of the quantity it bounds. -/
abbrev Limits := List (Nat × Limit)

/-- `Limit.sat` is decidable: compare two numbers. -/
instance instDecidableSat (l : Limit) (x : Nat) : Decidable (l.sat x) :=
  match l with
  | .atLeast k => inferInstanceAs (Decidable (k ≤ x))
  | .atMost k => inferInstanceAs (Decidable (x ≤ k))

/-- The choice `q` (a value for each quantity) meets every limit in the list. -/
def meets (ls : Limits) (q : Nat → Nat) : Prop := ∀ p ∈ ls, p.2.sat (q p.1)

/-- Boolean form of `meets`, for computation. -/
def meetsB (ls : Limits) (q : Nat → Nat) : Bool := ls.all fun p => decide (p.2.sat (q p.1))

theorem meetsB_iff (ls : Limits) (q : Nat → Nat) : meetsB ls q = true ↔ meets ls q := by
  simp [meetsB, meets]

instance instDecidableMeets (ls : Limits) (q : Nat → Nat) : Decidable (meets ls q) :=
  decidable_of_iff _ (meetsB_iff ls q)

/-- The least ceiling on quantity `i`, or `none` if `i` has no ceiling. -/
def minCeil : Limits → Nat → Option Nat
  | [], _ => none
  | (j, .atMost k) :: ls, i =>
    if j = i then some (match minCeil ls i with | none => k | some m => min k m) else minCeil ls i
  | _ :: ls, i => minCeil ls i

/-- The greatest floor on quantity `i`, or 0 if `i` has no floor. -/
def maxFloor : Limits → Nat → Nat
  | [], _ => 0
  | (j, .atLeast k) :: ls, i => if j = i then max k (maxFloor ls i) else maxFloor ls i
  | _ :: ls, i => maxFloor ls i

/-- Quantity `i` has at least one ceiling. -/
def hasCeiling (ls : Limits) (i : Nat) : Bool := (minCeil ls i).isSome

/-- The extreme choice: the least ceiling on `i` if any, else the greatest floor on `i`, else 0.
It is the choice that leaves the least room for the protective floors. -/
def extreme (ls : Limits) (i : Nat) : Nat := (minCeil ls i).getD (maxFloor ls i)

theorem minCeil_mem : ∀ {ls : Limits} {i m : Nat}, minCeil ls i = some m → (i, Limit.atMost m) ∈ ls
  | [], _, _, h => by simp [minCeil] at h
  | (j, .atMost k) :: ls, i, m, h => by
    simp only [minCeil] at h
    split at h
    · subst j
      cases hc : minCeil ls i with
      | none => simp [hc] at h; subst h; simp
      | some m' =>
        simp [hc] at h; subst h
        rcases Nat.le_total k m' with hk | hk
        · rw [Nat.min_eq_left hk]; simp
        · rw [Nat.min_eq_right hk]; exact List.mem_cons_of_mem _ (minCeil_mem hc)
    · exact List.mem_cons_of_mem _ (minCeil_mem h)
  | (_, .atLeast _) :: ls, _, _, h => by
    simp only [minCeil] at h; exact List.mem_cons_of_mem _ (minCeil_mem h)

theorem minCeil_le : ∀ {ls : Limits} {i m k : Nat}, minCeil ls i = some m →
    (i, Limit.atMost k) ∈ ls → m ≤ k
  | [], _, _, _, _, hk => by simp at hk
  | (j, .atMost k') :: ls, i, m, k, h, hk => by
    simp only [minCeil] at h
    split at h
    · subst j
      have ih : ∀ m', minCeil ls i = some m' → (i, Limit.atMost k) ∈ ls → m' ≤ k :=
        fun m' h' hk' => minCeil_le h' hk'
      cases hc : minCeil ls i with
      | none =>
        simp [hc] at h; subst h
        rcases List.mem_cons.1 hk with e | e
        · cases e; exact Nat.le_refl _
        · exact absurd (minCeil_mem_none hc e) id
      | some m' =>
        simp [hc] at h; subst h
        rcases List.mem_cons.1 hk with e | e
        · cases e; exact Nat.min_le_left _ _
        · exact Nat.le_trans (Nat.min_le_right _ _) (ih m' hc e)
    · rcases List.mem_cons.1 hk with e | e
      · cases e; contradiction
      · exact minCeil_le h e
  | (_, .atLeast _) :: ls, _, _, _, h, hk => by
    simp only [minCeil] at h
    rcases List.mem_cons.1 hk with e | e
    · cases e
    · exact minCeil_le h e
where
  /-- With no ceiling found, no ceiling is in the list. -/
  minCeil_mem_none : ∀ {ls : Limits} {i k : Nat}, minCeil ls i = none →
      (i, Limit.atMost k) ∈ ls → False
    | [], _, _, _, hk => by simp at hk
    | (j, .atMost k') :: ls, i, k, h, hk => by
      simp only [minCeil] at h
      split at h
      · simp at h
      · rcases List.mem_cons.1 hk with e | e
        · cases e; contradiction
        · exact minCeil_mem_none h e
    | (_, .atLeast _) :: ls, _, _, h, hk => by
      simp only [minCeil] at h
      rcases List.mem_cons.1 hk with e | e
      · cases e
      · exact minCeil_mem_none h e

theorem le_maxFloor : ∀ {ls : Limits} {i k : Nat}, (i, Limit.atLeast k) ∈ ls → k ≤ maxFloor ls i
  | [], _, _, hk => by simp at hk
  | (j, .atLeast k') :: ls, i, k, hk => by
    simp only [maxFloor]
    rcases List.mem_cons.1 hk with e | e
    · cases e; simp only; exact Nat.le_max_left _ _
    · have := le_maxFloor e
      split <;> omega
  | (_, .atMost _) :: ls, _, _, hk => by
    simp only [maxFloor]
    rcases List.mem_cons.1 hk with e | e
    · cases e
    · exact le_maxFloor e

theorem maxFloor_le : ∀ {ls : Limits} {i x : Nat}, (∀ k, (i, Limit.atLeast k) ∈ ls → k ≤ x) →
    maxFloor ls i ≤ x
  | [], _, _, _ => by simp [maxFloor]
  | (j, .atLeast k') :: ls, i, x, h => by
    simp only [maxFloor]
    have ih := maxFloor_le (ls := ls) (i := i) (x := x) fun k hk => h k (List.mem_cons_of_mem _ hk)
    split
    · subst j; have := h k' (by simp); omega
    · exact ih
  | (_, .atMost _) :: ls, _, _, h => by
    simp only [maxFloor]
    exact maxFloor_le fun k hk => h k (List.mem_cons_of_mem _ hk)

/-! ## Couplings -/

/-- A coupling `Σ k·q i ≤ bound` between quantities. `coeffs` holds `(i, k)` pairs; `cite` names
the provision the coupling comes from. -/
structure Coupling where
  cite : String
  coeffs : List (Nat × Nat)
  bound : Nat

/-- The weighted sum `Σ k·q i` over `(i, k)` pairs. -/
def weighted : List (Nat × Nat) → (Nat → Nat) → Nat
  | [], _ => 0
  | (i, k) :: cs, q => k * q i + weighted cs q

/-- The choice `q` keeps the coupling's weighted sum within its bound. -/
def Coupling.holds (c : Coupling) (q : Nat → Nat) : Bool := decide (weighted c.coeffs q ≤ c.bound)

theorem weighted_mono : ∀ (cs : List (Nat × Nat)) {q r : Nat → Nat}, (∀ i, q i ≤ r i) →
    weighted cs q ≤ weighted cs r
  | [], _, _, _ => Nat.le_refl _
  | (i, k) :: cs, _, _, h => Nat.add_le_add (Nat.mul_le_mul_left k (h i)) (weighted_mono cs h)

/-- Coefficients are natural, so a pointwise smaller choice keeps every coupling that a larger one keeps. -/
theorem holds_down (c : Coupling) {q r : Nat → Nat} (h : ∀ i, q i ≤ r i) (hr : c.holds r = true) :
    c.holds q = true := by
  simp only [Coupling.holds, decide_eq_true_eq] at *
  exact Nat.le_trans (weighted_mono _ h) hr

/-! ## Coherence -/

/-- Whatever the employer picks within the limits (the ceiling-limited quantities), the remaining
quantities can be chosen within their limits so that every coupling holds. -/
def Coherent (ls : Limits) (cs : List Coupling) : Prop :=
  ∀ q, meets ls q →
    ∃ r, meets ls r ∧ (∀ i, hasCeiling ls i → r i = q i) ∧ ∀ c ∈ cs, c.holds r

/-- Check coherence on the extreme choice only. -/
def coherentB (ls : Limits) (cs : List Coupling) : Bool := cs.all (·.holds (extreme ls))

/-- Coherence holds exactly when every coupling holds at the extreme choice, provided the extreme
choice itself meets the limits (no floor above a ceiling on the same quantity). -/
theorem coherent_iff (ls : Limits) (cs : List Coupling) (hcons : meets ls (extreme ls)) :
    Coherent ls cs ↔ coherentB ls cs = true := by
  simp only [coherentB, List.all_eq_true]
  constructor
  · intro h c hc
    obtain ⟨r, hr, hceil, hcs⟩ := h _ hcons
    refine holds_down c (fun i => ?_) (hcs c hc)
    cases hm : minCeil ls i with
    | some m =>
      have := hceil i (by simp [hasCeiling, hm])
      omega
    | none =>
      simp only [extreme, hm, Option.getD_none]
      exact maxFloor_le fun k hk => hr _ hk
  · intro h q hq
    let r : Nat → Nat := fun i => if hasCeiling ls i then q i else extreme ls i
    refine ⟨r, ?_, fun i hi => by simp [r, hi], fun c hc => holds_down c (fun i => ?_) (h c hc)⟩
    · intro p hp
      obtain ⟨j, l⟩ := p
      by_cases hj : hasCeiling ls j = true
      · simp only [r, hj, ite_true]; exact hq _ hp
      · simp only [r, hj]
        have hn : minCeil ls j = none := by
          simp only [hasCeiling, Option.isSome_iff_ne_none, Decidable.not_not] at hj; exact hj
        cases l with
        | atMost k => exact (minCeil_le.minCeil_mem_none hn hp).elim
        | atLeast k =>
          simp only [Limit.sat, extreme, hn, Option.getD_none]
          exact le_maxFloor hp
    · simp only [r]
      split
      · rename_i hi
        obtain ⟨m, hm⟩ := Option.isSome_iff_exists.1 hi
        have := hq _ (minCeil_mem hm)
        simp only [Limit.sat] at this
        simp only [extreme, hm, Option.getD_some]; exact this
      · exact Nat.le_refl _

/-! ## Compliability -/

/-- Some choice meets every limit and every coupling. The witness tried is the vector of greatest
floors: it is the least choice meeting every floor, so if it fails a ceiling or a coupling, so
does every other choice. -/
def compliableB (ls : Limits) (cs : List Coupling) : Bool :=
  meetsB ls (maxFloor ls) && cs.all (·.holds (maxFloor ls))

theorem compliable_of {ls : Limits} {cs : List Coupling} (h : compliableB ls cs = true) :
    ∃ q, meets ls q ∧ ∀ c ∈ cs, c.holds q := by
  simp only [compliableB, Bool.and_eq_true, List.all_eq_true] at h
  exact ⟨maxFloor ls, (meetsB_iff _ _).1 h.1, h.2⟩

/-! ## Examples -/

/-- A 600 min day plus 720 min rest fits into 1440 min. -/
example : coherentB [(0, .atMost 600), (1, .atLeast 720)] [⟨"24h", [(0,1),(1,1)], 1440⟩] = true := by decide
/-- A 780 min day plus 720 min rest does not. -/
example : coherentB [(0, .atMost 780), (1, .atLeast 720)] [⟨"24h", [(0,1),(1,1)], 1440⟩] = false := by decide
/-- With no ceiling on the day, `extreme` puts it at 0; an unlimited quantity is reported elsewhere. -/
example : extreme [(1, .atLeast 720)] 0 = 0 := by decide
example : coherentB [(1, .atLeast 720)] [⟨"24h", [(0,1),(1,1)], 1440⟩] = true := by decide
/-- `meets` is decidable on concrete lists, so `hcons` can be discharged by `decide`. -/
example : meets [(0, .atMost 600), (1, .atLeast 720)] (extreme [(0, .atMost 600), (1, .atLeast 720)]) := by
  decide
example : compliableB [(0, .atMost 600), (1, .atLeast 720)] [⟨"24h", [(0,1),(1,1)], 1440⟩] = true := by decide

end Logic.Coupled
