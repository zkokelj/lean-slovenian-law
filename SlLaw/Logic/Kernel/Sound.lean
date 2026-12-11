/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Sound.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Law

/-!
# Logic.Kernel.Sound: a body of law is sound exactly when it has no logic fault

A body of law, as the theory sees it, is its rules, the duties it lays, the definitions of its terms and what it says of
its own purpose. It is **sound** on a domain of cases when its rules are consistent and complete there, every rule can
apply and every duty can be met, its definitions have exactly one meaning, and every rule keeps to the stated purpose.

`Fault` lists the ways a body can fail, each with its witness. The main theorem, `sound_iff_no_fault`, says these are
all the ways: a body is sound if and only if it has no fault. So the six kinds of logic fault (contradiction, gap,
impossible rule, circular definition, conflicting definition and inverted rule) are not a list drawn up by habit but
the complete set of failures of one notion of soundness; conflicting definitions are the contradictions of the rules
that classify things under a term, and a circular definition fails in one of two ways, leaving a meaning open or
admitting none (a paradox).
-/

namespace Logic

/-- A body of law: rules, duties, definitions, and the purpose it states for its rules. -/
structure Body (Case Out Term Val : Type) where
  law : Law Case Out
  duties : List (Duty Case) := []
  defs : Defs Term Val
  intent : Case → Out → Prop := fun _ _ => True

namespace Body

variable {Case Out Term Val : Type} (B : Body Case Out Term Val) (dom : Case → Prop)

/-- **Soundness** on a domain: consistent, complete, live, meetable, defined, determined and faithful. -/
structure Sound : Prop where
  consistent : B.law.Consistent
  complete : B.law.Complete dom
  live : ∀ r ∈ B.law.rules, ¬ r.Dead
  meetable : ∀ d ∈ B.duties, ¬ d.Impossible
  defined : B.defs.Satisfiable
  determined : B.defs.Determined
  faithful : ∀ r ∈ B.law.rules, r.Faithful B.intent

/-- A logic fault of a body of law, with its witness. -/
inductive Fault : Type
  | contradiction (x : Contradiction B.law)
  | gap (x : Gap B.law dom)
  | dead (r : Rule Case Out) (mem : r ∈ B.law.rules) (h : r.Dead)
  | unmeetable (d : Duty Case) (mem : d ∈ B.duties) (h : d.Impossible)
  | circular (x : Circular B.defs)
  | paradox (x : Paradox B.defs)
  | inverted (r : Rule Case Out) (mem : r ∈ B.law.rules) (x : Inverted r B.intent)

/-- Every fault breaks soundness. -/
theorem Fault.unsound {B : Body Case Out Term Val} {dom : Case → Prop} : Fault B dom → ¬ B.Sound dom
  | .contradiction x, h => x.inconsistent h.consistent
  | .gap x, h => x.incomplete h.complete
  | .dead r mem d, h => h.live r mem d
  | .unmeetable d mem i, h => h.meetable d mem i
  | .circular x, h => x.undetermined h.determined
  | .paradox x, h => x.unsatisfiable h.defined
  | .inverted r mem x, h => x.unfaithful (h.faithful r mem)

/-- **The theory is complete**: a body of law is sound exactly when it has no logic fault. -/
theorem sound_iff_no_fault : B.Sound dom ↔ ¬ Nonempty (Fault B dom) := by
  constructor
  · intro h ⟨f⟩
    exact f.unsound h
  · intro h
    refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
    · intro c o₁ o₂ ⟨r₁, m₁, c₁, y₁⟩ ⟨r₂, m₂, c₂, y₂⟩ hclash
      subst y₁; subst y₂
      exact h ⟨.contradiction ⟨c, r₁, r₂, m₁, m₂, c₁, c₂, hclash⟩⟩
    · intro c hc
      exact Classical.byContradiction fun hn =>
        h ⟨.gap ⟨c, hc, fun r hr hcov => hn ⟨r.yields c, r, hr, hcov, rfl⟩⟩⟩
    · intro r hr hdead
      exact h ⟨.dead r hr hdead⟩
    · intro d hd himp
      exact h ⟨.unmeetable d hd himp⟩
    · exact Classical.byContradiction fun hn => h ⟨.paradox ⟨fun m hm => hn ⟨m, hm⟩⟩⟩
    · intro m₁ m₂ s₁ s₂ t
      exact Classical.byContradiction fun hne => h ⟨.circular ⟨m₁, m₂, s₁, s₂, t, hne⟩⟩
    · intro r hr c hc
      exact Classical.byContradiction fun hn => h ⟨.inverted r hr ⟨c, hc, hn⟩⟩

/-- A body made of a law (and its duties and stated intent), with no definitions. -/
def ofLaw (L : Law Case Out) (duties : List (Duty Case) := []) (intent : Case → Out → Prop := fun _ _ => True) :
    Body Case Out Empty Unit where
  law := L
  duties := duties
  defs := ⟨fun t => nomatch t⟩
  intent := intent

/-- A body made of definitions alone. -/
def ofDefs (D : Defs Term Val) : Body Empty Empty Term Val where
  law := ⟨[], fun _ _ => False⟩
  defs := D

/-- A sound body of law settles every case of its domain with one answer: wherever it yields two, they do not clash. -/
theorem Sound.determinate {B : Body Case Out Term Val} {dom : Case → Prop} (h : B.Sound dom) : B.law.Determinate dom :=
  Law.determinate_of B.law dom h.complete h.consistent

end Body

end Logic
