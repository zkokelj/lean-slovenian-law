import SlLaw.Kernel.Basic
import SlLaw.Kernel.Refs
import SlLaw.Kernel.Paragraphs

/-!
# EU acts

An EU act cites its own provisions down to points ("točke (m)(ii) člena 4(2)"), so its articles
carry their nested units. A unit has a position (its place among its siblings, at each level) and
an address (the printed labels). The two are kept apart because labels can repeat: the Slovenian
GDPR prints "(c)" twice in Art. 14(2).

Articles and numbered paragraphs reuse `SlLaw.Kernel.Refs` and `SlLaw.Kernel.Paragraphs` through
`EuArticle.toArticle`, `IntRef.toRef` and `paragraphStatuses`; this file adds the check of whole
addresses. A theorem over this data says something about the text as the Python tools read it, not
that the reading is right.
-/

namespace SlLaw.EuActs

/-- One step of an address. -/
inductive Step where
  /-- numbered paragraph: "2." is `par 2`, "2a." is `par 2 "a"` -/
  | par (n : Nat) (suffix : String := "")
  /-- the `n`-th unnumbered subparagraph, only where there are several -/
  | sub (n : Nat)
  /-- point with its label without brackets: "(ii)" is `point "ii"` -/
  | point (label : String)
  /-- the `n`-th list item without a label -/
  | indent (n : Nat)
  deriving DecidableEq, Repr

abbrev Path := List Step

/-- A unit below an article: position from 1 at each level, and address. -/
structure Node where
  pos : List Nat
  addr : Path
  deriving DecidableEq, Repr

/-- An article with its units in document order. `status` comes from the text of this version of
the act ("in force" here only means that the text does not mark the article as deleted). -/
structure EuArticle extends Article where
  nodes : List Node
  deriving Repr

/-- A chapter (level 1) or a section in it (level 2, ...), with the articles in it. -/
structure Division where
  level : Nat
  label : String
  title : String
  articles : List ArtId
  deriving Repr

structure Annex where
  label : String
  title : String
  deriving Repr

/-- The act and the edition its data was generated from. -/
structure ActInfo where
  celex : String
  title : String
  /-- Official Journal citation -/
  oj : String
  language : String
  deriving Repr

inductive RefForm where
  /-- names the article: "člena 4(2)" -/
  | absolute
  /-- names only units, so of the citing article: "odstavka 1" -/
  | relative
  /-- "tega člena", "ta odstavek" -/
  | self
  deriving DecidableEq, Repr

/-- A reference to a unit of the same act, from the unit `src` of article `citing`. An empty path
is the article itself. -/
structure IntRef where
  citing : ArtId
  src : Path
  cited : ArtId
  path : Path
  form : RefForm
  deriving DecidableEq, Repr

/-- A reference to a chapter of the same act ("poglavje II"). -/
structure ChapterRef where
  citing : ArtId
  src : Path
  cited : String
  deriving DecidableEq, Repr

/-- Where a reference to another act stands. -/
inductive Place where
  /-- the `n`-th "ob upoštevanju ..." of the preamble -/
  | citation (n : Nat)
  | recital (num : String)
  | article (id : ArtId) (src : Path)
  deriving DecidableEq, Repr

/-- A reference to another act by its CELEX number (`""` if the text does not identify the act),
with the cited article if one is named. Not checked against the other act. -/
structure OtherActRef where
  place : Place
  celex : String
  article : Option ArtId
  path : Path
  deriving DecidableEq, Repr

/-! ## Addresses -/

def Step.isSub : Step → Bool
  | .sub _ => true
  | _ => false

/-- An address as a point is normally cited, without the subparagraph it stands in ("točka (a)
člena 6(1)"). The address of a subparagraph itself stays as it is. -/
def short (p : Path) : Path :=
  match p.getLast? with
  | some (.sub _) => p
  | _ => p.filter (!·.isSub)

/-- The unit is what `p` names, in full or without subparagraphs. -/
def Node.named (n : Node) (p : Path) : Bool := n.addr == p || short n.addr == p

/-- How many units of article `id` the path `p` can name. -/
def countNamed (arts : List EuArticle) (id : ArtId) (p : Path) : Nat :=
  match arts.find? (·.id == id) with
  | none => 0
  | some a => if p.isEmpty then 1 else (a.nodes.filter (·.named p)).length

/-- The cited unit exists, and its label names only one unit. -/
def IntRef.resolves (arts : List EuArticle) (r : IntRef) : Bool :=
  countNamed arts r.cited r.path == 1

/-- The unit the reference stands in exists. -/
def IntRef.placed (arts : List EuArticle) (r : IntRef) : Bool :=
  match arts.find? (·.id == r.citing) with
  | none => false
  | some a => r.src.isEmpty || a.nodes.any (·.addr == r.src)

/-- What `countNamed ≠ 0` means: the act has the article, and the article the named unit. -/
theorem exists_of_countNamed {arts : List EuArticle} {id : ArtId} {p : Path}
    (h : countNamed arts id p ≠ 0) :
    ∃ a ∈ arts, a.id = id ∧ (p = [] ∨ ∃ n ∈ a.nodes, n.addr = p ∨ short n.addr = p) := by
  unfold countNamed at h
  split at h
  · exact absurd rfl h
  · rename_i a ha
    refine ⟨a, List.mem_of_find?_eq_some ha, by simpa using List.find?_some ha, ?_⟩
    split at h
    · rename_i hp
      exact Or.inl (List.isEmpty_iff.mp hp)
    · obtain ⟨n, hn⟩ := List.exists_mem_of_length_pos (Nat.pos_of_ne_zero h)
      obtain ⟨hm, hq⟩ := List.mem_filter.mp hn
      exact Or.inr ⟨n, hm, by simpa [Node.named] using hq⟩

theorem exists_of_resolves {arts : List EuArticle} {r : IntRef} (h : r.resolves arts = true) :
    ∃ a ∈ arts, a.id = r.cited ∧ (r.path = [] ∨ ∃ n ∈ a.nodes, n.addr = r.path ∨ short n.addr = r.path) := by
  apply exists_of_countNamed
  simp only [IntRef.resolves, beq_iff_eq] at h
  omega

/-! ## Structure -/

/-- Units in document order: each comes under the unit its position says, right after its earlier
siblings, and its address is its parent's address and one step. `seen` holds earlier units. -/
def orderedFrom (seen : List Node) : List Node → Bool
  | [] => true
  | n :: ns =>
    (n.addr.length == n.pos.length && !n.pos.isEmpty &&
      (n.pos.dropLast.isEmpty || seen.any (fun m => m.pos == n.pos.dropLast && m.addr == n.addr.dropLast)) &&
      n.pos.getLast? == some (1 + (seen.filter (fun m =>
        m.pos.length == n.pos.length && m.pos.dropLast == n.pos.dropLast)).length)) &&
    orderedFrom (n :: seen) ns

/-- Addresses that name more than one unit of the article: labels printed twice. -/
def repeated (a : EuArticle) : List Path :=
  (a.nodes.map (·.addr)).filter (fun p => (a.nodes.filter (·.addr == p)).length > 1)

/-- The labels of the numbered paragraphs, in order. -/
def parLabels (a : EuArticle) : List Step :=
  a.nodes.filterMap (fun n => match n.addr with
    | [.par k s] => some (.par k s)
    | _ => none)

/-- The numbered paragraphs are 1, 2, 3, ... (or there are none), so that counting paragraphs, as
`SlLaw.Kernel.Paragraphs` does, agrees with their labels. -/
def parsConsecutive (a : EuArticle) : Bool :=
  parLabels a == (List.range (parLabels a).length).map (fun i => .par (i + 1))

/-! ## Reuse of the checks for Slovenian acts -/

/-- Paragraph statuses as `SlLaw.Kernel.Paragraphs` takes them; numbered paragraphs only. -/
def paragraphStatuses (arts : List EuArticle) : List (List Status) :=
  arts.map (fun a => (parLabels a).map (fun _ => .inForce))

/-- The reference cut down to article and paragraph. -/
def IntRef.toRef (r : IntRef) : Ref :=
  { citing := r.citing, cited := r.cited, kind := .explicit,
    citedPar := match r.path with
      | .par n "" :: _ => some n
      | _ => none }

end SlLaw.EuActs
