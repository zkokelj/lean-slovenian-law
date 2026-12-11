/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Norm.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
import SlLaw.Logic.Kernel.Law

/-!
# Logic.Kernel.Norm: duties and permissions, and when they clash

Most rules say what someone must, must not, may or need not do. Four outcomes cover them: `must` (a duty to act),
`mustNot` (a prohibition), `may` (a permission to act) and `mayNot` (a permission not to act, an exemption). A duty
clashes with a prohibition and with an exemption; a prohibition clashes with a permission. Permission and exemption
together do not clash (the act is optional), nor do two equal outcomes.
-/

namespace Logic

inductive Norm where
  | must | mustNot | may | mayNot
  deriving DecidableEq, Repr

namespace Norm

/-- Two outcomes that cannot both hold of the same act in the same case. -/
def Clash : Norm → Norm → Prop
  | must, mustNot | mustNot, must => True
  | must, mayNot | mayNot, must => True
  | mustNot, may | may, mustNot => True
  | _, _ => False

instance : DecidableRel Clash := fun a b => by cases a <;> cases b <;> simp [Clash] <;> infer_instance

theorem clash_symm {a b : Norm} : Clash a b → Clash b a := by cases a <;> cases b <;> simp [Clash]

theorem clash_irrefl (a : Norm) : ¬ Clash a a := by cases a <;> simp [Clash]

end Norm

/-- The clash of values: two different values for one quantity (an amount, a date, a number) clash. -/
def Differ {V : Type} (a b : V) : Prop := a ≠ b

end Logic
