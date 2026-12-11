/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Resolution.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Law

/-!
# Logic.Kernel.Resolution: how a law settles its own conflicts and gaps, and when it cannot

Lawyers do not read two clashing rules as a contradiction if a canon settles which prevails: the more specific rule
over the general one (*lex specialis*), the later over the earlier (*lex posterior*), an express exception over the
rule it excepts. And a residual rule ("in any other case ...") closes every gap. This file states both mechanisms for
any law and any order of preference, and proves what they achieve:

* `prevailing_consistent`: if, wherever two covering rules clash, one is preferred to the other, then the law read
  with that preference is consistent. A contradiction survives only between rules the preference cannot order.
* `specific_unordered`: rules that cover exactly the same cases are never ordered by specificity, so a clash between
  them is a contradiction no canon of specificity removes.
* `withDefault_complete`: a residual rule makes the law complete.
* `defs_determined_of_rank`: definitions that never lean on a term of equal or higher rank fix every meaning; a circle
  is the only way a set of definitions can leave a meaning open (`Circular`, in Law.lean, is the witness).

So a contradiction found on a reading is a fault of the text only if it is *genuine*: the preference the law itself
states, or the canons, do not order the two rules. The theory makes the test explicit.
-/

namespace Logic

namespace Law

variable {Case Out : Type}

/-- The law read with an order of preference among its rules: a rule yields in a case only if no other rule that
covers the case is preferred to it. -/
def prevailing (L : Law Case Out) (prefer : Rule Case Out → Rule Case Out → Prop) : Law Case Out where
  rules := L.rules.map fun r => { r with covers := fun c => r.covers c ∧ ∀ r' ∈ L.rules, r'.covers c → ¬ prefer r' r }
  clash := L.clash

/-- If wherever two rules of the law cover a case with clashing outcomes one is preferred to the other, and no
outcome clashes with itself, the law read with the preference is consistent. -/
theorem prevailing_consistent (L : Law Case Out) (prefer : Rule Case Out → Rule Case Out → Prop)
    (irrefl : ∀ o, ¬ L.clash o o)
    (ordered : ∀ c, ∀ r₁ ∈ L.rules, ∀ r₂ ∈ L.rules, r₁.covers c → r₂.covers c →
      L.clash (r₁.yields c) (r₂.yields c) → prefer r₁ r₂ ∨ prefer r₂ r₁) :
    (L.prevailing prefer).Consistent := by
  intro c o₁ o₂ ⟨r₁', h₁, c₁, y₁⟩ ⟨r₂', h₂, c₂, y₂⟩ hclash
  simp only [prevailing, List.mem_map] at h₁ h₂
  obtain ⟨r₁, m₁, rfl⟩ := h₁
  obtain ⟨r₂, m₂, rfl⟩ := h₂
  obtain ⟨cov₁, top₁⟩ := c₁
  obtain ⟨cov₂, top₂⟩ := c₂
  simp only [prevailing] at hclash y₁ y₂
  subst y₁; subst y₂
  rcases ordered c r₁ m₁ r₂ m₂ cov₁ cov₂ hclash with h | h
  · exact top₂ r₁ m₁ cov₁ h
  · exact top₁ r₂ m₂ cov₂ h

/-- Any canon that ranks rules by a number (the level of the source for *lex superior*: constitution over statute over
regulation; the date of enactment for *lex posterior*; a lexicographic mix of the canons is one number too): read with
the higher rank prevailing, the law is consistent as long as no two rules of equal rank clash in a case both cover.
So the contradictions that survive every such canon are exactly the clashes between rules of equal rank. -/
theorem prevailing_by_rank_consistent (L : Law Case Out) (rank : Rule Case Out → Nat) (irrefl : ∀ o, ¬ L.clash o o)
    (distinct : ∀ c, ∀ r₁ ∈ L.rules, ∀ r₂ ∈ L.rules, r₁.covers c → r₂.covers c →
      L.clash (r₁.yields c) (r₂.yields c) → rank r₁ ≠ rank r₂) :
    (L.prevailing fun r₁ r₂ => rank r₂ < rank r₁).Consistent :=
  L.prevailing_consistent _ irrefl fun c r₁ m₁ r₂ m₂ c₁ c₂ h =>
    (Nat.lt_or_gt_of_ne (distinct c r₁ m₁ r₂ m₂ c₁ c₂ h)).elim Or.inr Or.inl

/-- Specificity: `r₁` is strictly more specific than `r₂` when every case `r₁` covers `r₂` covers, and not
conversely. -/
def MoreSpecific (r₁ r₂ : Rule Case Out) : Prop :=
  (∀ c, r₁.covers c → r₂.covers c) ∧ ¬ (∀ c, r₂.covers c → r₁.covers c)

/-- Two rules that cover the same cases are never ordered by specificity. -/
theorem specific_unordered (r₁ r₂ : Rule Case Out) (same : ∀ c, r₁.covers c ↔ r₂.covers c) :
    ¬ MoreSpecific r₁ r₂ ∧ ¬ MoreSpecific r₂ r₁ :=
  ⟨fun h => h.2 fun c hc => (same c).2 hc, fun h => h.2 fun c hc => (same c).1 hc⟩

/-- The law with a residual rule: in any case no rule covers, yield `d`. -/
def withDefault (L : Law Case Out) (d : Out) : Law Case Out where
  rules := L.rules ++ [{ cite := "residual rule", covers := fun c => ∀ r ∈ L.rules, ¬ r.covers c, yields := fun _ => d }]
  clash := L.clash

/-- A residual rule makes the law complete. -/
theorem withDefault_complete (L : Law Case Out) (d : Out) (dom : Case → Prop) : (L.withDefault d).Complete dom := by
  intro c _
  by_cases h : ∃ r ∈ L.rules, r.covers c
  · obtain ⟨r, hr, hc⟩ := h
    exact ⟨r.yields c, r, List.mem_append_left _ hr, hc, rfl⟩
  · refine ⟨d, _, List.mem_append_right _ (List.Mem.head _), ?_, rfl⟩
    intro r hr hc
    exact h ⟨r, hr, hc⟩

/-- With outcomes that clash exactly when they differ, a consistent law gives at most one answer in each case. -/
theorem consistent_unique (L : Law Case Out) (hclash : ∀ a b, L.clash a b ↔ a ≠ b) (h : L.Consistent)
    (c : Case) (o₁ o₂ : Out) (h₁ : L.Yields c o₁) (h₂ : L.Yields c o₂) : o₁ = o₂ :=
  Classical.byContradiction fun ne => h c o₁ o₂ h₁ h₂ ((hclash o₁ o₂).2 ne)

/-- **Two rules, one inside the other.** If every case the second rule covers the first covers too, lex specialis (the
narrower rule prevails) makes the pair consistent: their contradiction is a drafting fault. -/
theorem specialis_pair (r₁ r₂ : Rule Case Out) (clash : Out → Out → Prop) (irrefl : ∀ o, ¬ clash o o)
    (hcite : r₂.cite ≠ r₁.cite) (inside : ∀ c, r₂.covers c → r₁.covers c) :
    ((⟨[r₁, r₂], clash⟩ : Law Case Out).prevailing
      fun a b => a.cite ≠ b.cite ∧ ∀ c, a.covers c → b.covers c).Consistent := by
  apply Law.prevailing_consistent _ _ irrefl
  intro c a ha b hb _ _ hcl
  simp only [List.mem_cons, List.not_mem_nil, or_false] at ha hb
  rcases ha with rfl | rfl <;> rcases hb with rfl | rfl
  · exact absurd hcl (irrefl _)
  · exact Or.inr ⟨hcite, inside⟩
  · exact Or.inl ⟨hcite, inside⟩
  · exact absurd hcl (irrefl _)

/-- The same, with the first rule inside the second. -/
theorem specialis_pair' (r₁ r₂ : Rule Case Out) (clash : Out → Out → Prop) (irrefl : ∀ o, ¬ clash o o)
    (hcite : r₁.cite ≠ r₂.cite) (inside : ∀ c, r₁.covers c → r₂.covers c) :
    ((⟨[r₁, r₂], clash⟩ : Law Case Out).prevailing
      fun a b => a.cite ≠ b.cite ∧ ∀ c, a.covers c → b.covers c).Consistent := by
  apply Law.prevailing_consistent _ _ irrefl
  intro c a ha b hb _ _ hcl
  simp only [List.mem_cons, List.not_mem_nil, or_false] at ha hb
  rcases ha with rfl | rfl <;> rcases hb with rfl | rfl
  · exact absurd hcl (irrefl _)
  · exact Or.inl ⟨hcite, inside⟩
  · exact Or.inr ⟨hcite, inside⟩
  · exact absurd hcl (irrefl _)

/-- **Two rules, neither strictly inside the other**: no canon of specificity orders them, so their contradiction
survives lex specialis. -/
theorem unordered_pair (r₁ r₂ : Rule Case Out)
    (h : ¬ ((∀ c, r₁.covers c → r₂.covers c) ∧ ¬ ∀ c, r₂.covers c → r₁.covers c) ∧
      ¬ ((∀ c, r₂.covers c → r₁.covers c) ∧ ¬ ∀ c, r₁.covers c → r₂.covers c)) :
    ¬ MoreSpecific r₁ r₂ ∧ ¬ MoreSpecific r₂ r₁ := h

end Law

/-- **Plain sense.** Read every term used inside the definitions in a fixed ordinary sense `ord` (as a court reads "a
grant or loan of Federal financial assistance" inside the definition of that very phrase). The definitions then no
longer lean on themselves. -/
def Defs.plain {Term Val : Type} (D : Defs Term Val) (ord : Term → Val) : Defs Term Val := ⟨fun t _ => D.meaning t ord⟩

/-- Read in plain sense, any definitions fix their meaning... -/
theorem Defs.plain_determined {Term Val : Type} (D : Defs Term Val) (ord : Term → Val) : (D.plain ord).Determined :=
  fun m₁ m₂ s₁ s₂ t => (s₁ t).trans (s₂ t).symm

/-- ...and admit one. So a circle the ordinary sense of its words can break is a drafting fault, not a genuine one. -/
theorem Defs.plain_satisfiable {Term Val : Type} (D : Defs Term Val) (ord : Term → Val) : (D.plain ord).Satisfiable :=
  ⟨fun t => D.meaning t ord, fun _ => rfl⟩

/-- Definitions with a rank: each term's meaning depends only on the meanings of terms of lower rank. -/
def Defs.Ranked {Term Val : Type} (D : Defs Term Val) (rank : Term → Nat) : Prop :=
  ∀ t m₁ m₂, (∀ u, rank u < rank t → m₁ u = m₂ u) → D.meaning t m₁ = D.meaning t m₂

/-- Ranked definitions (no circle) fix every meaning: any two assignments that satisfy them agree. -/
theorem defs_determined_of_rank {Term Val : Type} (D : Defs Term Val) (rank : Term → Nat) (h : D.Ranked rank) :
    D.Determined := by
  intro m₁ m₂ s₁ s₂
  have key : ∀ n t, rank t < n → m₁ t = m₂ t := by
    intro n
    induction n with
    | zero => intro t ht; exact absurd ht (Nat.not_lt_zero _)
    | succ n ih =>
      intro t ht
      rw [s₁ t, s₂ t]
      exact h t m₁ m₂ fun u hu => ih u (Nat.lt_of_lt_of_le hu (Nat.le_of_lt_succ ht))
  exact fun t => key (rank t + 1) t (Nat.lt_succ_self _)

end Logic
