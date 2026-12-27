import SlLaw.Gen.OZ.Articles
import SlLaw.Gen.OZ.Refs
import SlLaw.Kernel.Refs

/-!
# OZ audit theorems

Facts about the generated OZ data (NPB 4), checked by the Lean kernel via `decide`
(`decide +kernel` where the elaborator would time out). The body of OZ has no numbered
internal reference ("… člena tega zakonika"); it refers back with "prejšnji člen/odstavek",
which are checked in `SlLaw.Gen.Relative` and `SlLaw.Gen.OZ.Paragraphs`.
-/

namespace SlLaw.OZ

set_option maxRecDepth 20000 in
/-- Arts. 1–1059 and 382.a. The notes at the end quote the original transitional and final
provisions (Arts. 1060–1062) inside »…«; quoted text is not taken for articles. -/
theorem oz_article_count : ozArticles.length = 1060 := by decide +kernel

set_option maxRecDepth 20000 in
theorem oz_lettered_ids :
    ozArticleIds.filter (fun i => i.toList.contains '.') = ["382.a"] := by decide +kernel

set_option maxRecDepth 20000 in
theorem oz_not_in_force_ids : ozNotInForceIds = ["184", "376"] := by decide +kernel

set_option maxRecDepth 20000 in
/-- Art. 184 is annulled ("(razveljavljen)", Ustavno sodišče); Art. 376 is struck. -/
theorem oz_annulled_ids :
    (ozArticles.filter (·.status == .annulled)).map (·.id) = ["184"] := by decide +kernel

set_option maxRecDepth 100000 in
theorem oz_ref_targets_ok : targetsOk ozArticleIds ozRefs ozRefTargets = true := by
  decide +kernel

/-- Every internal reference cites an article that exists in the act. -/
theorem oz_refs_resolve :
    ozRefs.all (fun r => ozArticleIds.contains r.cited) = true :=
  refs_resolve_of_targets _ _ _ oz_ref_targets_ok

/-- The body has no numbered internal reference ("… člena tega zakonika"). -/
theorem oz_refs : ozRefs = [] := by decide

end SlLaw.OZ
