import SlLaw.Gen.ZPP.Articles
import SlLaw.Gen.ZPP.Refs
import SlLaw.Kernel.Refs

/-!
# ZPP audit theorems

Facts about the generated ZPP data (NPB 30), checked by the Lean kernel via `decide`
(`decide +kernel` where the elaborator would time out). Resolution goes through the
generated index list `zppRefTargets` and `refs_resolve_of_targets`.
-/

namespace SlLaw.ZPP

set_option maxRecDepth 20000 in
theorem zpp_article_count : zppArticles.length = 554 := by decide

set_option maxRecDepth 20000 in
theorem zpp_lettered_count :
    (zppArticleIds.filter (fun i => i.toList.contains '.')).length = 51 := by decide +kernel

set_option maxRecDepth 20000 in
theorem zpp_not_in_force_count : zppNotInForceIds.length = 62 := by decide +kernel

set_option maxRecDepth 20000 in
theorem zpp_repealed_count : zppRepealedIds.length = 43 := by decide +kernel

set_option maxRecDepth 100000 in
/-- The generated indices point at the cited articles (one lookup per reference). -/
theorem zpp_ref_targets_ok : targetsOk zppArticleIds zppRefs zppRefTargets = true := by
  decide +kernel

/-- Every internal reference cites an article that exists in the act. -/
theorem zpp_refs_resolve :
    zppRefs.all (fun r => zppArticleIds.contains r.cited) = true :=
  refs_resolve_of_targets _ _ _ zpp_ref_targets_ok

set_option maxRecDepth 100000 in
/-- No internal reference cites an article that is not in force. -/
theorem zpp_refs_to_not_in_force :
    zppRefs.filter (fun r => zppNotInForceIds.contains r.cited) = [] := by decide +kernel

set_option maxRecDepth 100000 in
theorem zpp_explicit_count :
    (zppRefs.filter (·.kind == .explicit)).length = 214 := by decide +kernel

set_option maxRecDepth 100000 in
theorem zpp_parenthetical_count :
    (zppRefs.filter (·.kind == .parenthetical)).length = 87 := by decide +kernel

end SlLaw.ZPP
