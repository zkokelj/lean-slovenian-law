import SlLaw.Kernel.Basic

/-!
# Reference resolution by index

For a large act, checking "every cited article exists" with `List.contains` compares each
reference with every article id, which is too slow for `decide`. The generator also
writes, for each reference, the index of its cited article; `targetsOk` checks one
lookup per reference, and `refs_resolve_of_targets` turns that into the usual statement.
-/

namespace SlLaw

/-- `ts` gives, for each reference, the index of its cited article in `ids`. -/
def targetsOk (ids : List ArtId) : List Ref → List Nat → Bool
  | [], [] => true
  | r :: rs, t :: ts => (ids[t]? == some r.cited) && targetsOk ids rs ts
  | _, _ => false

theorem refs_resolve_of_targets (ids : List ArtId) :
    ∀ (refs : List Ref) (ts : List Nat), targetsOk ids refs ts = true →
      refs.all (fun r => ids.contains r.cited) = true
  | [], [], _ => rfl
  | r :: rs, t :: ts, h => by
    simp only [targetsOk, Bool.and_eq_true, beq_iff_eq] at h
    obtain ⟨h1, h2⟩ := h
    simp only [List.all_cons, Bool.and_eq_true]
    refine ⟨?_, refs_resolve_of_targets ids rs ts h2⟩
    rw [List.contains_iff_mem]
    exact List.mem_of_getElem? h1
  | [], _ :: _, h => by simp [targetsOk] at h
  | _ :: _, [], h => by simp [targetsOk] at h

end SlLaw
