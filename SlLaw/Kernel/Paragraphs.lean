import SlLaw.Kernel.Basic

/-!
# Paragraphs

For each act the generator writes the status of every paragraph of every article, in the
order of the act's article list (`List (List Status)`: entry `t` belongs to article `t`).
A paragraph's status comes from its text: "(črtan)", "(prenehal veljati)",
"(razveljavljen)", otherwise in force.

Two kinds of reference are checked against it, with the article index as certificate:
- explicit references with a paragraph ("tretjega odstavka 59. člena tega zakona"): does
  the cited article have that paragraph, and is it in force;
- relative references to paragraphs ("prejšnjega odstavka"): is there a paragraph before,
  and is it in force.
-/

namespace SlLaw

/-- The status of paragraph `n` (counted from 1) of the article at index `t`. -/
def parStatus (pars : List (List Status)) (t n : Nat) : Option Status :=
  if n = 0 then none else (pars[t]?).bind (·[n - 1]?)

/-- An explicit reference to paragraph `n` of an article in force that has fewer than `n`
paragraphs. `t` is the index of the cited article (`none` if it does not exist). -/
def citesMissingPar (arts : List Article) (pars : List (List Status)) : Ref × Option Nat → Bool
  | (r, some t) =>
    match r.citedPar with
    | some n => (arts[t]?.map (·.status) == some .inForce) && ((pars[t]?.map List.length).getD 0 < n)
    | none => false
  | (_, none) => false

/-- An explicit reference to a paragraph that exists but is not in force. -/
def citesParNotInForce (arts : List Article) (pars : List (List Status)) : Ref × Option Nat → Bool
  | (r, some t) =>
    match r.citedPar with
    | some n => (arts[t]?.map (·.status) == some .inForce) &&
        (match parStatus pars t n with
         | some s => s != .inForce
         | none => false)
    | none => false
  | (_, none) => false

/-- A relative reference to a paragraph: in article `art`, paragraph `citing` (from 1) refers
to paragraph `cited` before it, or to none ("prejšnji odstavek" in a first paragraph). -/
structure RelParRef where
  art : ArtId
  citing : Nat
  cited : Option Nat
  deriving Repr

/-- `ts` gives the index of each reference's article; the check: the article is there, the
citing paragraph exists, the cited one comes before it, and `none` only in paragraph 1. -/
def relParOk (arts : List Article) (pars : List (List Status)) :
    List RelParRef → List Nat → Bool
  | [], [] => true
  | r :: rs, t :: ts =>
    (arts[t]?.map (·.id) == some r.art && decide (1 ≤ r.citing) &&
      decide (r.citing ≤ (pars[t]?.map List.length).getD 0) &&
      (match r.cited with
       | some c => decide (1 ≤ c) && decide (c < r.citing)
       | none => r.citing == 1)) && relParOk arts pars rs ts
  | _, _ => false

/-- The paragraph a relative reference cites is not in force. -/
def relParNotInForce (pars : List (List Status)) : RelParRef × Nat → Bool
  | (r, t) =>
    match r.cited with
    | some c => (match parStatus pars t c with
        | some s => s != .inForce
        | none => false)
    | none => false

theorem relParOk_cited_before (arts : List Article) (pars : List (List Status)) :
    ∀ (refs : List RelParRef) (ts : List Nat), relParOk arts pars refs ts = true →
      ∀ r ∈ refs, ∀ c, r.cited = some c → c < r.citing
  | [], [], _ => by simp
  | r :: rs, t :: ts, h => by
    simp only [relParOk, Bool.and_eq_true] at h
    obtain ⟨⟨⟨⟨_, _⟩, _⟩, h4⟩, h5⟩ := h
    intro q hq c hc
    rcases List.mem_cons.mp hq with rfl | hq
    · rw [hc] at h4
      simp only [Bool.and_eq_true, decide_eq_true_eq] at h4
      exact h4.2
    · exact relParOk_cited_before arts pars rs ts h5 q hq c hc
  | [], _ :: _, h => by simp [relParOk] at h
  | _ :: _, [], h => by simp [relParOk] at h

end SlLaw
