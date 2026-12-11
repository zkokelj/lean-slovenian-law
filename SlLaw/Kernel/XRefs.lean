import SlLaw.Kernel.Basic

/-!
# References between acts

`XRef` is a reference from an article of one act to an article of another ("14. člena Zakona
o delovnih razmerjih", "(157. člen KZ-1)"). The generator groups them by cited act and writes,
as for internal references (`SlLaw.Kernel.Refs`), the index of each cited article in the
cited act's list, or `none` when no article has the cited id.
-/

namespace SlLaw

structure XRef where
  citingAct : String
  citing : ArtId
  citedAct : String
  cited : ArtId
  citedPar : Option Nat
  deriving Repr

/-- `ts` gives, for each reference, `some i` when `ids[i]` is its cited article and `none`
when `ids` has no such article. -/
def xtargetsOk (ids : List ArtId) : List XRef → List (Option Nat) → Bool
  | [], [] => true
  | r :: rs, some t :: ts => (ids[t]? == some r.cited) && xtargetsOk ids rs ts
  | r :: rs, none :: ts => !ids.contains r.cited && xtargetsOk ids rs ts
  | _, _ => false

/-- The references whose cited article does not exist are exactly those marked `none`. -/
theorem xunresolved_of_targets (ids : List ArtId) :
    ∀ (refs : List XRef) (ts : List (Option Nat)), xtargetsOk ids refs ts = true →
      refs.filter (fun r => !ids.contains r.cited) =
        ((refs.zip ts).filter (fun p => p.2.isNone)).map (·.1)
  | [], [], _ => rfl
  | r :: rs, some t :: ts, h => by
    simp only [xtargetsOk, Bool.and_eq_true, beq_iff_eq] at h
    obtain ⟨h1, h2⟩ := h
    have hm : r.cited ∈ ids := List.mem_of_getElem? h1
    have ih := xunresolved_of_targets ids rs ts h2
    simp only [List.contains, List.elem_eq_mem] at ih
    simp [hm, ih]
  | r :: rs, none :: ts, h => by
    simp only [xtargetsOk, Bool.and_eq_true, Bool.not_eq_true'] at h
    obtain ⟨h1, h2⟩ := h
    have hm : r.cited ∉ ids := by
      intro hm; rw [← List.contains_iff_mem] at hm; simp_all
    have ih := xunresolved_of_targets ids rs ts h2
    simp only [List.contains, List.elem_eq_mem] at ih
    simp [hm, ih]
  | [], _ :: _, h => by simp [xtargetsOk] at h
  | _ :: _, [], h => by simp [xtargetsOk] at h

end SlLaw
