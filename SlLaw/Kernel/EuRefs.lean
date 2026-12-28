import SlLaw.Kernel.Basic

/-!
# References to EU acts

`EuAct` is an act of the European Union as the pinned Cellar snapshot gives it; `EuRef` is a
citation of one in a Slovenian act ("6. člena Uredbe (EU) 2016/679 … z dne 27. aprila 2016").
Three things are checked against the snapshot:

- `euKnown`: an act with the cited CELEX number is in the snapshot;
- `euLists`: the cited article is in the act's article list, or no list is held for the act;
- `euDated`: the date written after the number is the act's date.

Each search over the whole snapshot is replaced, as in `SlLaw.Kernel.Refs`, by a certificate
that the generator writes: the index of the cited act and of each cited article, or a mark that
the check fails. `euCertsOk` checks the certificates; the theorems below turn that into
statements about the checks themselves, so a wrong certificate cannot hide a reference.
Being in force is data of the snapshot, not a check: an act that repeals another usually
redirects the references to it.
-/

namespace SlLaw

/-- Kind of EU act, from the letter in its CELEX number. -/
inductive EuKind where
  | regulation
  | directive
  | decision
  | frameworkDecision
  | recommendation
  /-- common positions and joint actions under the former second and third pillars -/
  | cfsp
  deriving DecidableEq, Repr

structure EuAct where
  celex : String
  kind : EuKind
  /-- Slovenian title; empty when Cellar has none -/
  title : String
  /-- date of the document, ISO; then the date in the Slovenian title where that differs -/
  dates : List String
  /-- Cellar's in-force flag; `none` when Cellar gives none -/
  inForce : Option Bool
  repealedBy : List String
  /-- articles ("6", "10a") of the act and of the consolidated versions read; `none`: no list held -/
  articles : Option (List String)
  deriving Repr

/-- What a citation does in its sentence. -/
inductive EuRole where
  /-- an ordinary citation -/
  | cite
  /-- the definition of a short name: "(v nadaljnjem besedilu: Uredba 2016/679/EU)" -/
  | shortDef
  /-- the act that last amended the cited one: "zadnjič spremenjena z …" -/
  | amendTail
  /-- inside another EU act's title: "… o razveljavitvi Direktive 95/46/ES" -/
  | inTitle
  /-- a directive the act says it transposes or is in accordance with -/
  | transposed
  deriving DecidableEq, Repr

structure EuRef where
  citing : ArtId
  /-- number of the citing paragraph; 0: the article's title -/
  citingPar : Nat
  celex : String
  /-- cited articles of the EU act; empty when it is cited as a whole -/
  arts : List String
  role : EuRole
  /-- date written after the number, ISO -/
  date : Option String
  quote : String
  deriving Repr

/-- An act with this CELEX number is in the snapshot. -/
def euKnown (acts : List EuAct) (r : EuRef) : Bool :=
  acts.any fun x => x.celex == r.celex

/-- The act lists article `a`, or no article list is held for it. -/
def EuAct.lists (x : EuAct) (a : String) : Bool :=
  match x.articles with
  | none => true
  | some l => l.contains a

/-- Article `a` of the cited act is in its article list, if one is held. -/
def euLists (acts : List EuAct) (celex a : String) : Bool :=
  acts.any fun x => x.celex == celex && x.lists a

/-- The cited date, if there is one, is one of the act's. -/
def euDated (acts : List EuAct) (r : EuRef) : Bool :=
  match r.date with
  | none => true
  | some d => acts.any fun x => x.celex == r.celex && x.dates.contains d

/-- The cited articles that the act does not have. -/
def euMissingArts (acts : List EuAct) (r : EuRef) : List String :=
  r.arts.filter fun a => !euLists acts r.celex a

/-- Certificate for one citation of an act in the snapshot: the act's index, for each cited article
its index in the act's list (`none`: not there), and whether the date agrees. -/
structure EuCert where
  act : Nat
  arts : List (Option Nat)
  dated : Bool

def euArtOk (x : EuAct) (a : String) (j : Nat) : Bool :=
  match x.articles with
  | none => true
  | some l => l[j]? == some a

def euArtsOk (acts : List EuAct) (x : EuAct) : List String → List (Option Nat) → Bool
  | [], [] => true
  | a :: as, some j :: js => euArtOk x a j && euArtsOk acts x as js
  | a :: as, none :: js => !euLists acts x.celex a && euArtsOk acts x as js
  | _, _ => false

def euDateOk (acts : List EuAct) (x : EuAct) (r : EuRef) (dated : Bool) : Bool :=
  if dated then
    match r.date with
    | none => true
    | some d => x.dates.contains d
  else !euDated acts r

def euCertOk (acts : List EuAct) (r : EuRef) : Option EuCert → Bool
  | none => !euKnown acts r
  | some c =>
    match acts[c.act]? with
    | none => false
    | some x => x.celex == r.celex && (euArtsOk acts x r.arts c.arts && euDateOk acts x r c.dated)

/-- One certificate per citation; `none` for an act that is not in the snapshot. -/
def euCertsOk (acts : List EuAct) : List EuRef → List (Option EuCert) → Bool
  | [], [] => true
  | r :: rs, c :: cs => euCertOk acts r c && euCertsOk acts rs cs
  | _, _ => false

/-- The cited articles a certificate marks as missing. -/
def EuCert.missing (c : EuCert) (r : EuRef) : List String :=
  ((r.arts.zip c.arts).filter (·.2.isNone)).map (·.1)

theorem euKnown_of_index {acts : List EuAct} {i : Nat} {x : EuAct} (h : acts[i]? = some x)
    {r : EuRef} (hc : x.celex = r.celex) : euKnown acts r = true := by
  simp only [euKnown, List.any_eq_true]
  exact ⟨x, List.mem_of_getElem? h, by simp [hc]⟩

theorem euLists_of_index {acts : List EuAct} {i : Nat} {x : EuAct} (h : acts[i]? = some x)
    {a : String} (ha : x.lists a = true) : euLists acts x.celex a = true := by
  simp only [euLists, List.any_eq_true]
  exact ⟨x, List.mem_of_getElem? h, by simp [ha]⟩

theorem lists_of_euArtOk {x : EuAct} {a : String} {j : Nat} (h : euArtOk x a j = true) :
    x.lists a = true := by
  unfold euArtOk at h
  unfold EuAct.lists
  cases hl : x.articles with
  | none => rfl
  | some l =>
    simp only [hl, beq_iff_eq] at h
    simp only [List.contains_iff_mem]
    exact List.mem_of_getElem? h

theorem missing_of_euArtsOk {acts : List EuAct} {i : Nat} {x : EuAct} (hx : acts[i]? = some x) :
    ∀ (as : List String) (js : List (Option Nat)), euArtsOk acts x as js = true →
      as.filter (fun a => !euLists acts x.celex a) = ((as.zip js).filter (·.2.isNone)).map (·.1)
  | [], [], _ => rfl
  | a :: as, some j :: js, h => by
    simp only [euArtsOk, Bool.and_eq_true] at h
    have ha := euLists_of_index hx (lists_of_euArtOk h.1)
    simp [ha, missing_of_euArtsOk hx as js h.2]
  | a :: as, none :: js, h => by
    simp only [euArtsOk, Bool.and_eq_true, Bool.not_eq_true'] at h
    simp [h.1, missing_of_euArtsOk hx as js h.2]
  | [], _ :: _, h => by simp [euArtsOk] at h
  | _ :: _, [], h => by simp [euArtsOk] at h

theorem euDated_of_euDateOk {acts : List EuAct} {i : Nat} {x : EuAct} (hx : acts[i]? = some x)
    {r : EuRef} (hc : x.celex = r.celex) {b : Bool} (h : euDateOk acts x r b = true) :
    euDated acts r = b := by
  cases b with
  | false => simpa [euDateOk] using h
  | true =>
    simp only [euDateOk, ite_true] at h
    unfold euDated
    split at h
    · rfl
    · next d hd =>
      simp only [List.any_eq_true]
      exact ⟨x, List.mem_of_getElem? hx, by simp only [hc, beq_self_eq_true, Bool.true_and]; exact h⟩

/-- What a correct certificate says about its citation. -/
theorem euCert_spec {acts : List EuAct} {r : EuRef} {c : EuCert} (h : euCertOk acts r (some c) = true) :
    euKnown acts r = true ∧ euMissingArts acts r = c.missing r ∧ euDated acts r = c.dated := by
  simp only [euCertOk] at h
  split at h
  · simp at h
  · next x hx =>
    simp only [Bool.and_eq_true, beq_iff_eq] at h
    obtain ⟨hc, ha, hd⟩ := h
    refine ⟨euKnown_of_index hx hc, ?_, euDated_of_euDateOk hx hc hd⟩
    have := missing_of_euArtsOk hx r.arts c.arts ha
    rw [hc] at this
    exact this

/-- The citations of an act that is not in the snapshot are exactly those with no certificate. -/
theorem euUnknown_of_certs (acts : List EuAct) :
    ∀ (rs : List EuRef) (cs : List (Option EuCert)), euCertsOk acts rs cs = true →
      rs.filter (fun r => !euKnown acts r) = ((rs.zip cs).filter (·.2.isNone)).map (·.1)
  | [], [], _ => rfl
  | r :: rs, none :: cs, h => by
    simp only [euCertsOk, euCertOk, Bool.and_eq_true, Bool.not_eq_true'] at h
    simp [h.1, euUnknown_of_certs acts rs cs h.2]
  | r :: rs, some c :: cs, h => by
    simp only [euCertsOk, Bool.and_eq_true] at h
    simp [(euCert_spec h.1).1, euUnknown_of_certs acts rs cs h.2]
  | [], _ :: _, h => by simp [euCertsOk] at h
  | _ :: _, [], h => by simp [euCertsOk] at h

/-- Cited articles missing from the act's article list, as (citation, articles), read off the
certificates; citations of an act not in the snapshot are left out. -/
def euCertMissing : List EuRef → List (Option EuCert) → List (EuRef × List String)
  | r :: rs, some c :: cs =>
    if (c.missing r).isEmpty then euCertMissing rs cs else (r, c.missing r) :: euCertMissing rs cs
  | _ :: rs, none :: cs => euCertMissing rs cs
  | _, _ => []

theorem euMissing_of_certs (acts : List EuAct) :
    ∀ (rs : List EuRef) (cs : List (Option EuCert)), euCertsOk acts rs cs = true →
      (rs.filter (fun r => euKnown acts r && !(euMissingArts acts r).isEmpty)).map
        (fun r => (r, euMissingArts acts r)) = euCertMissing rs cs
  | [], [], _ => rfl
  | r :: rs, none :: cs, h => by
    simp only [euCertsOk, euCertOk, Bool.and_eq_true, Bool.not_eq_true'] at h
    have ih := euMissing_of_certs acts rs cs h.2
    simp only [List.filter_cons, h.1, Bool.false_and, euCertMissing]
    exact ih
  | r :: rs, some c :: cs, h => by
    simp only [euCertsOk, Bool.and_eq_true] at h
    obtain ⟨hk, hm, _⟩ := euCert_spec h.1
    have ih := euMissing_of_certs acts rs cs h.2
    simp only [List.filter_cons, hk, hm, Bool.true_and, euCertMissing]
    cases he : (c.missing r).isEmpty
    · simp only [Bool.not_false, ite_true, List.map_cons, hm, ih, Bool.false_eq_true, ite_false]
    · simpa using ih
  | [], _ :: _, h => by simp [euCertsOk] at h
  | _ :: _, [], h => by simp [euCertsOk] at h

/-- `euMissing_of_certs` for the citing article, the act and its missing articles. -/
theorem euMissing_of_certs' (acts : List EuAct) (rs : List EuRef) (cs : List (Option EuCert))
    (h : euCertsOk acts rs cs = true) :
    (rs.filter (fun r => euKnown acts r && !(euMissingArts acts r).isEmpty)).map
        (fun r => (r.citing, r.celex, euMissingArts acts r))
      = (euCertMissing rs cs).map (fun p => (p.1.citing, p.1.celex, p.2)) := by
  rw [← euMissing_of_certs acts rs cs h, List.map_map]; rfl

/-- Citations whose date is not the act's, read off the certificates. -/
def euCertUndated (rs : List EuRef) (cs : List (Option EuCert)) : List EuRef :=
  ((rs.zip cs).filter fun p => p.2.any (!·.dated)).map (·.1)

theorem euUndated_of_certs (acts : List EuAct) :
    ∀ (rs : List EuRef) (cs : List (Option EuCert)), euCertsOk acts rs cs = true →
      (rs.filter (euKnown acts)).filter (fun r => !euDated acts r) = euCertUndated rs cs
  | [], [], _ => rfl
  | r :: rs, none :: cs, h => by
    simp only [euCertsOk, euCertOk, Bool.and_eq_true, Bool.not_eq_true'] at h
    have ih := euUndated_of_certs acts rs cs h.2
    simp only [euCertUndated] at ih ⊢
    simp [h.1, ih]
  | r :: rs, some c :: cs, h => by
    simp only [euCertsOk, Bool.and_eq_true] at h
    obtain ⟨hk, _, hd⟩ := euCert_spec h.1
    have ih := euUndated_of_certs acts rs cs h.2
    simp only [euCertUndated] at ih ⊢
    cases hb : c.dated <;> simp [hk, hd, hb, ih]
  | [], _ :: _, h => by simp [euCertsOk] at h
  | _ :: _, [], h => by simp [euCertsOk] at h

/-- `euUndated_of_certs` with one filter. -/
theorem euUndated_of_certs' (acts : List EuAct) (rs : List EuRef) (cs : List (Option EuCert))
    (h : euCertsOk acts rs cs = true) :
    rs.filter (fun r => euKnown acts r && !euDated acts r) = euCertUndated rs cs := by
  rw [← euUndated_of_certs acts rs cs h, List.filter_filter]
  congr 1; funext r; exact Bool.and_comm _ _

end SlLaw
