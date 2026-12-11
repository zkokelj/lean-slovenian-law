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

/-- Like `targetsOk`, for acts with references that do not resolve: `some i` says the
cited article is at index `i`; `none` says no article has the cited id. -/
def targetsOkOpt (ids : List ArtId) : List Ref → List (Option Nat) → Bool
  | [], [] => true
  | r :: rs, some t :: ts => (ids[t]? == some r.cited) && targetsOkOpt ids rs ts
  | r :: rs, none :: ts => !ids.contains r.cited && targetsOkOpt ids rs ts
  | _, _ => false

/-- The references that do not resolve are exactly those marked `none`. -/
theorem unresolved_of_targetsOpt (ids : List ArtId) :
    ∀ (refs : List Ref) (ts : List (Option Nat)), targetsOkOpt ids refs ts = true →
      refs.filter (fun r => !ids.contains r.cited) =
        ((refs.zip ts).filter (fun p => p.2.isNone)).map (·.1)
  | [], [], _ => rfl
  | r :: rs, some t :: ts, h => by
    simp only [targetsOkOpt, Bool.and_eq_true, beq_iff_eq] at h
    obtain ⟨h1, h2⟩ := h
    have hm : r.cited ∈ ids := List.mem_of_getElem? h1
    have ih := unresolved_of_targetsOpt ids rs ts h2
    simp only [List.contains, List.elem_eq_mem] at ih
    simp [hm, ih]
  | r :: rs, none :: ts, h => by
    simp only [targetsOkOpt, Bool.and_eq_true, Bool.not_eq_true'] at h
    obtain ⟨h1, h2⟩ := h
    have hm : r.cited ∉ ids := by
      intro hm; rw [← List.contains_iff_mem] at hm; simp_all
    have ih := unresolved_of_targetsOpt ids rs ts h2
    simp only [List.contains, List.elem_eq_mem] at ih
    simp [hm, ih]
  | [], _ :: _, h => by simp [targetsOkOpt] at h
  | _ :: _, [], h => by simp [targetsOkOpt] at h

end SlLaw
