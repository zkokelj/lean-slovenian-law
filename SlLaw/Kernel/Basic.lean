namespace SlLaw

abbrev ArtId := String

inductive Status where
  | inForce
  | repealed
  | struck
  /-- annulled by the Ustavno sodišče, "(razveljavljen)" -/
  | annulled
  deriving DecidableEq, Repr

structure Article where
  id : ArtId
  title : String
  status : Status
  deriving Repr

inductive RefKind where
  | explicit
  | parenthetical
  deriving DecidableEq, Repr

structure Ref where
  citing : ArtId
  cited : ArtId
  citedPar : Option Nat
  kind : RefKind
  deriving Repr

end SlLaw
