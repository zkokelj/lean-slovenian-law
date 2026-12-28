import Lean
import SlLaw

/-!
Every declaration of the `SlLaw` modules may rest only on Lean's standard axioms, and none of
them may be an axiom. Run after `lake build`:

    lake env lean tools/AxiomAudit.lean
-/

open Lean Elab Command

def standardAxioms : List Name := [``propext, ``Quot.sound, ``Classical.choice]

run_cmd liftCoreM do
  let env ← getEnv
  let mut theorems := 0
  let mut bad := 0
  let mut used : NameSet := {}
  for (n, c) in env.constants.map₁.toList do
    let some i := env.getModuleIdxFor? n | continue
    unless (`SlLaw).isPrefixOf env.header.moduleNames[i.toNat]! do continue
    if c matches .thmInfo _ then
      theorems := theorems + 1
    for a in ← collectAxioms n do
      used := used.insert a
      unless standardAxioms.contains a do
        logError m!"{n} rests on the axiom {a}"
        bad := bad + 1
  logInfo m!"{theorems} theorems (with the ones Lean adds); axioms used: {used.toList}"
  if theorems = 0 then
    throwError "no theorems found: is SlLaw built?"
  if bad > 0 then
    throwError "{bad} declarations rest on other axioms"
