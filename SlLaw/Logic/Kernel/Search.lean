/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Search.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Law

/-!
# Logic.Kernel.Search: finding the faults, with a proof that none is missed

Checking a fault someone found needs a witness. Finding faults needs a search, and a search is only worth trusting if
it is proved to miss nothing. When the cases a law distinguishes can be listed (yes/no features, a handful of
categories), every question of the theory becomes a computation:

* `contradictions` lists every case and pair of rules that clash; `consistent_iff` proves the law consistent exactly
  when the list is empty, and `contradiction_of_mem` turns each entry into a `Contradiction` witness.
* `gaps` lists every case of the domain that no rule covers; `complete_iff` proves the law complete exactly when the
  list is empty.
* `deadRules` lists every rule no case meets; `dead_iff` proves it exact.

So for such laws Lean does not just check faults found by a reading: it finds all of them, and an empty result is a
proof of soundness on that count.
-/

namespace Logic

/-- A rule whose condition is a test that can be run. -/
structure DRule (Case Out : Type) where
  cite : String := ""
  test : Case → Bool
  yields : Case → Out

def DRule.toRule {Case Out : Type} (r : DRule Case Out) : Rule Case Out := ⟨r.cite, fun c => r.test c = true, r.yields⟩

/-- A law whose conditions and clashes can be computed. -/
structure DLaw (Case Out : Type) where
  rules : List (DRule Case Out)
  clash : Out → Out → Bool

namespace DLaw

variable {Case Out : Type} (L : DLaw Case Out)

def toLaw : Law Case Out := ⟨L.rules.map DRule.toRule, fun a b => L.clash a b = true⟩

/-- Every case of `all` and every ordered pair of rules covering it whose outcomes clash. -/
def contradictions (all : List Case) : List (Case × DRule Case Out × DRule Case Out) :=
  all.flatMap fun c => L.rules.flatMap fun r₁ =>
    (L.rules.filter fun r₂ => r₁.test c && r₂.test c && L.clash (r₁.yields c) (r₂.yields c)).map fun r₂ => (c, r₁, r₂)

theorem mem_contradictions {all : List Case} {c : Case} {r₁ r₂ : DRule Case Out} :
    (c, r₁, r₂) ∈ L.contradictions all ↔
      c ∈ all ∧ r₁ ∈ L.rules ∧ r₂ ∈ L.rules ∧ r₁.test c = true ∧ r₂.test c = true ∧
        L.clash (r₁.yields c) (r₂.yields c) = true := by
  simp only [contradictions, List.mem_flatMap, List.mem_map, List.mem_filter, Prod.mk.injEq, Bool.and_eq_true]
  constructor
  · rintro ⟨c', hc', r₁', hr₁', r₂', ⟨hr₂', ⟨⟨t₁, t₂⟩, cl⟩⟩, rfl, rfl, rfl⟩
    exact ⟨hc', hr₁', hr₂', t₁, t₂, cl⟩
  · rintro ⟨hc, hr₁, hr₂, t₁, t₂, cl⟩
    exact ⟨c, hc, r₁, hr₁, r₂, ⟨hr₂, ⟨⟨t₁, t₂⟩, cl⟩⟩, rfl, rfl, rfl⟩

/-- Each entry of the search is a contradiction of the law. -/
def contradiction_of_mem {all : List Case} {c : Case} {r₁ r₂ : DRule Case Out}
    (h : (c, r₁, r₂) ∈ L.contradictions all) : Contradiction L.toLaw :=
  have h := (L.mem_contradictions).1 h
  ⟨c, r₁.toRule, r₂.toRule, List.mem_map_of_mem h.2.1, List.mem_map_of_mem h.2.2.1, h.2.2.2.1, h.2.2.2.2.1,
    h.2.2.2.2.2⟩

/-- Over a list holding every case, the law is consistent exactly when the search finds nothing. -/
theorem consistent_iff (all : List Case) (hall : ∀ c, c ∈ all) : L.toLaw.Consistent ↔ L.contradictions all = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    rintro ⟨c, r₁, r₂⟩ hm
    exact (L.contradiction_of_mem hm).inconsistent h
  · intro h c o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hcl
    simp only [toLaw, List.mem_map] at m₁ m₂
    obtain ⟨d₁, hd₁, rfl⟩ := m₁
    obtain ⟨d₂, hd₂, rfl⟩ := m₂
    subst y₁; subst y₂
    have : (c, d₁, d₂) ∈ L.contradictions all := (L.mem_contradictions).2 ⟨hall c, hd₁, hd₂, c₁, c₂, hcl⟩
    rw [h] at this
    exact List.not_mem_nil this

/-- Every case of the domain that no rule covers. -/
def gaps (all : List Case) (dom : Case → Bool) : List Case :=
  all.filter fun c => dom c && L.rules.all fun r => !r.test c

/-- Over a list holding every case of the domain, the law is complete exactly when the search finds no gap. -/
theorem complete_iff (all : List Case) (dom : Case → Bool) (hall : ∀ c, dom c = true → c ∈ all) :
    L.toLaw.Complete (fun c => dom c = true) ↔ L.gaps all dom = [] := by
  constructor
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    intro c hm
    simp only [gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true'] at hm
    obtain ⟨_, hd, hn⟩ := hm
    obtain ⟨o, r, hr, hc, _⟩ := h c hd
    simp only [toLaw, List.mem_map] at hr
    obtain ⟨d, hd', rfl⟩ := hr
    have := hn d hd'
    simp only [DRule.toRule] at hc
    rw [hc] at this
    exact Bool.noConfusion this
  · intro h c hd
    apply Classical.byContradiction
    intro hn
    have : c ∈ L.gaps all dom := by
      simp only [gaps, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true']
      refine ⟨hall c hd, hd, fun r hr => ?_⟩
      cases ht : r.test c
      · rfl
      · exact absurd ⟨r.yields c, r.toRule, List.mem_map_of_mem hr, ht, rfl⟩ hn
    rw [h] at this
    exact List.not_mem_nil this

/-- Every rule that no case of `all` meets. -/
def deadRules (all : List Case) : List (DRule Case Out) :=
  L.rules.filter fun r => all.all fun c => !r.test c

/-- Over a list holding every case, a rule is dead exactly when the search lists it. -/
theorem dead_iff (all : List Case) (hall : ∀ c, c ∈ all) (r : DRule Case Out) (hr : r ∈ L.rules) :
    r.toRule.Dead ↔ r ∈ L.deadRules all := by
  simp only [deadRules, List.mem_filter, List.all_eq_true, Bool.not_eq_true', Rule.Dead, DRule.toRule]
  constructor
  · intro h
    refine ⟨hr, fun c _ => ?_⟩
    cases ht : r.test c
    · rfl
    · exact absurd ht (h c)
  · rintro ⟨_, h⟩ c hc
    rw [h c (hall c)] at hc
    exact Bool.noConfusion hc

end DLaw

/-- Over a list holding every case, a property holds of every case exactly when it holds of every listed one: so `∀`
over cases can be decided by running down the list. -/
theorem forall_cases {Case : Type} (all : List Case) (hall : ∀ c, c ∈ all) (P : Case → Prop) [DecidablePred P] :
    (∀ c, P c) ↔ all.all (fun c => decide (P c)) = true := by
  simp only [List.all_eq_true, decide_eq_true_eq]
  exact ⟨fun h c _ => h c, fun h c => h c (hall c)⟩

end Logic
