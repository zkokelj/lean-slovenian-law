import SlLaw.Kernel.Basic

/-!
# Relative references to articles

"prejšnji člen" in an article cites the article right before it in the act ("prejšnjih dveh
členov": the two before it). The generator writes each such reference as a pair (citing,
cited) with a certificate `(t, k)`: the citing article is at index `t` of the act's article
list and the cited one `k ≥ 1` places earlier. `prevOk` checks the certificates and
`cited_before_of_prevOk` states what they mean.
-/

namespace SlLaw

def prevOk (ids : List ArtId) : List (ArtId × ArtId) → List (Nat × Nat) → Bool
  | [], [] => true
  | p :: ps, (t, k) :: ts =>
    (decide (0 < k) && decide (k ≤ t) && ids[t]? == some p.1 && ids[t - k]? == some p.2)
      && prevOk ids ps ts
  | _, _ => false

/-- Every cited article stands before its citing article in `ids`. -/
theorem cited_before_of_prevOk (ids : List ArtId) :
    ∀ (refs : List (ArtId × ArtId)) (ts : List (Nat × Nat)), prevOk ids refs ts = true →
      ∀ p ∈ refs, ∃ t k, 0 < k ∧ k ≤ t ∧ ids[t]? = some p.1 ∧ ids[t - k]? = some p.2
  | [], [], _ => by simp
  | p :: ps, (t, k) :: ts, h => by
    simp only [prevOk, Bool.and_eq_true, decide_eq_true_eq, beq_iff_eq] at h
    obtain ⟨⟨⟨⟨h1, h2⟩, h3⟩, h4⟩, h5⟩ := h
    intro q hq
    rcases List.mem_cons.mp hq with rfl | hq
    · exact ⟨t, k, h1, h2, h3, h4⟩
    · exact cited_before_of_prevOk ids ps ts h5 q hq
  | [], _ :: _, h => by simp [prevOk] at h
  | _ :: _, [], h => by simp [prevOk] at h

end SlLaw
