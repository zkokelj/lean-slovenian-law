/- Vendored from lexifina/lean-us-law, commit 07d1dc154aefdea4e156a0fdb794ed8ac71d43cc, Logic/Kernel/Law.lean. License: CC0-1.0. See THIRD_PARTY.md. -/
/-!
# Logic.Kernel.Law: a body of law, what makes it sound, and the six ways it can fail

A **rule** covers some cases and, in each case it covers, yields an outcome: a duty, a permission, an amount, a date,
whether something counts as something. A **body of law** is a list of rules over one kind of case, together with the
pairs of outcomes that cannot both hold (they *clash*).

A body of law is **sound** on a domain of cases when

* in every case of the domain it yields an answer (it is *complete*);
* the answers it yields in one case never clash (it is *consistent*);
* each of its rules can apply to some case, and each duty it lays can be met where it applies (each rule is *live*);
* its definitions fix the meaning of their terms (they are *determined*);
* and it keeps the properties it states of itself, its stated purpose or order (it is *faithful*).

Each kind of logic fault is the failure of exactly one clause, and each fault here is a structure that carries the
witness of that failure: the case, the rules and the facts that show it. A theorem beside each structure turns the
witness into the plain statement that the clause fails. Nothing here mentions any particular law: the same six
definitions serve the US Code, the CFR, a statute of any country, a contract or a by-law.
-/

namespace Logic

/-- A rule of a legal text: the cases it covers and what it yields in each. -/
structure Rule (Case Out : Type) where
  /-- the provision that states the rule, as cited -/
  cite : String := ""
  /-- the cases the rule covers -/
  covers : Case → Prop
  /-- what the rule yields in a case it covers -/
  yields : Case → Out

/-- A body of law: rules over one kind of case, and which outcomes clash. -/
structure Law (Case Out : Type) where
  rules : List (Rule Case Out)
  /-- two outcomes that cannot both hold -/
  clash : Out → Out → Prop

namespace Law

variable {Case Out : Type} (L : Law Case Out)

/-- The law yields `o` in case `c`: one of its rules covers `c` and yields `o` there. -/
def Yields (c : Case) (o : Out) : Prop := ∃ r ∈ L.rules, r.covers c ∧ r.yields c = o

/-- Consistent: in no case does the law yield two clashing outcomes. -/
def Consistent : Prop := ∀ c o₁ o₂, L.Yields c o₁ → L.Yields c o₂ → ¬ L.clash o₁ o₂

/-- Complete on `dom`: in every case of `dom` the law yields some outcome. -/
def Complete (dom : Case → Prop) : Prop := ∀ c, dom c → ∃ o, L.Yields c o

/-- Determinate on `dom`: complete and consistent there, so every case of `dom` has an answer and no two clash. -/
def Determinate (dom : Case → Prop) : Prop := L.Complete dom ∧ ∀ c, dom c → ∀ o₁ o₂, L.Yields c o₁ → L.Yields c o₂ → ¬ L.clash o₁ o₂

theorem determinate_of (dom : Case → Prop) (h₁ : L.Complete dom) (h₂ : L.Consistent) : L.Determinate dom :=
  ⟨h₁, fun c _ => h₂ c⟩

end Law

/-! ## Contradiction: two answers that clash -/

/-- **Contradiction.** Two rules of the law cover the same case and yield outcomes that clash there. -/
structure Contradiction {Case Out : Type} (L : Law Case Out) where
  case : Case
  first : Rule Case Out
  second : Rule Case Out
  first_mem : first ∈ L.rules
  second_mem : second ∈ L.rules
  first_covers : first.covers case
  second_covers : second.covers case
  clash : L.clash (first.yields case) (second.yields case)

/-- A contradiction makes the law inconsistent. -/
theorem Contradiction.inconsistent {Case Out : Type} {L : Law Case Out} (x : Contradiction L) : ¬ L.Consistent :=
  fun h => h x.case _ _ ⟨x.first, x.first_mem, x.first_covers, rfl⟩ ⟨x.second, x.second_mem, x.second_covers, rfl⟩ x.clash

/-! ## Gap: no answer -/

/-- **Gap.** A case the law is meant to settle (it lies in `dom`) that no rule covers. -/
structure Gap {Case Out : Type} (L : Law Case Out) (dom : Case → Prop) where
  case : Case
  in_dom : dom case
  uncovered : ∀ r ∈ L.rules, ¬ r.covers case

/-- A gap makes the law incomplete on its domain. -/
theorem Gap.incomplete {Case Out : Type} {L : Law Case Out} {dom : Case → Prop} (x : Gap L dom) : ¬ L.Complete dom :=
  fun h => by
    obtain ⟨_, r, hr, hc, _⟩ := h x.case x.in_dom
    exact x.uncovered r hr hc

/-! ## Impossible rule: a rule that can never apply, or a duty that can never be met -/

/-- A rule is **dead** when no case satisfies its condition: it can never apply. -/
def Rule.Dead {Case Out : Type} (r : Rule Case Out) : Prop := ∀ c, ¬ r.covers c

/-- A duty: where it applies, and what must be so for it to be met. -/
structure Duty (Case : Type) where
  cite : String := ""
  applies : Case → Prop
  met : Case → Prop

/-- A duty is **impossible** when, in every case it applies to, it cannot be met. -/
def Duty.Impossible {Case : Type} (d : Duty Case) : Prop := ∀ c, d.applies c → ¬ d.met c

/-- **Impossible rule.** A rule that can never apply, or a duty that can never be met where it applies. -/
inductive Impossible (Case Out : Type) : Type
  | dead (r : Rule Case Out) (h : r.Dead)
  | unmeetable (d : Duty Case) (h : d.Impossible)

/-! ## Circular definitions: a meaning the definitions do not fix -/

/-- A set of definitions: each term's meaning, given the meanings of all the terms. Meanings are values in `Val`
(for a class of things, `Val` is `Thing → Bool`). -/
structure Defs (Term Val : Type) where
  meaning : Term → (Term → Val) → Val

/-- An assignment of meanings `m` satisfies the definitions: every term means what its definition says, given `m`. -/
def Defs.Satisfied {Term Val : Type} (D : Defs Term Val) (m : Term → Val) : Prop := ∀ t, m t = D.meaning t m

/-- The definitions **determine** their terms: any two assignments that satisfy them agree. -/
def Defs.Determined {Term Val : Type} (D : Defs Term Val) : Prop :=
  ∀ m₁ m₂, D.Satisfied m₁ → D.Satisfied m₂ → ∀ t, m₁ t = m₂ t

/-- **Circularity.** Two assignments of meaning both satisfy the definitions and differ on a term: the definitions,
which run in a circle, leave that term's meaning open. -/
structure Circular {Term Val : Type} (D : Defs Term Val) where
  first : Term → Val
  second : Term → Val
  first_ok : D.Satisfied first
  second_ok : D.Satisfied second
  term : Term
  differ : first term ≠ second term

theorem Circular.undetermined {Term Val : Type} {D : Defs Term Val} (x : Circular D) : ¬ D.Determined :=
  fun h => x.differ (h _ _ x.first_ok x.second_ok x.term)

/-- Some assignment of meanings satisfies the definitions. -/
def Defs.Satisfiable {Term Val : Type} (D : Defs Term Val) : Prop := ∃ m, D.Satisfied m

/-- **Paradox.** No assignment of meanings satisfies the definitions: a term defined, through a circle, as excluding
itself ("a military design motor vehicle is a motor vehicle ...", and "motor vehicle" excludes military design
motor vehicles). The other way a circle fails. -/
structure Paradox {Term Val : Type} (D : Defs Term Val) where
  none_satisfies : ∀ m, ¬ D.Satisfied m

theorem Paradox.unsatisfiable {Term Val : Type} {D : Defs Term Val} (x : Paradox D) : ¬ D.Satisfiable :=
  fun ⟨m, hm⟩ => x.none_satisfies m hm

/-! ## Conflicting definitions: one term, two meanings -/

/-- **Conflicting definitions.** Two definitions of the same term, both in force for a thing, disagree on whether the
thing falls under the term. -/
structure DefinitionConflict (Thing : Type) where
  term : String
  first_cite : String := ""
  second_cite : String := ""
  first : Thing → Prop
  second : Thing → Prop
  thing : Thing
  in_first : first thing
  not_in_second : ¬ second thing

/-- Seen as a body of law that classifies things under the term, conflicting definitions are a contradiction. -/
def DefinitionConflict.law {Thing : Type} (x : DefinitionConflict Thing) : Law Thing Bool where
  rules := [⟨x.first_cite, fun t => x.first t, fun _ => true⟩, ⟨x.second_cite, fun t => ¬ x.second t, fun _ => false⟩]
  clash := fun a b => a ≠ b

def DefinitionConflict.contradiction {Thing : Type} (x : DefinitionConflict Thing) : Contradiction x.law where
  case := x.thing
  first := ⟨x.first_cite, fun t => x.first t, fun _ => true⟩
  second := ⟨x.second_cite, fun t => ¬ x.second t, fun _ => false⟩
  first_mem := List.Mem.head _
  second_mem := List.Mem.tail _ (List.Mem.head _)
  first_covers := x.in_first
  second_covers := x.not_in_second
  clash := fun h => Bool.noConfusion h

/-! ## Inverted rule: the law breaks what it says of itself -/

/-- **Inverted rule.** The law states of a rule an intended outcome (its purpose, its order, the parallel provision it
mirrors), and in a case the rule covers it yields an outcome that the intent rules out. -/
structure Inverted {Case Out : Type} (r : Rule Case Out) (intent : Case → Out → Prop) where
  case : Case
  covers : r.covers case
  breaks : ¬ intent case (r.yields case)

/-- A rule is **faithful** to an intent when it yields an intended outcome in every case it covers. -/
def Rule.Faithful {Case Out : Type} (r : Rule Case Out) (intent : Case → Out → Prop) : Prop :=
  ∀ c, r.covers c → intent c (r.yields c)

theorem Inverted.unfaithful {Case Out : Type} {r : Rule Case Out} {intent : Case → Out → Prop}
    (x : Inverted r intent) : ¬ r.Faithful intent :=
  fun h => x.breaks (h x.case x.covers)

end Logic
