import SlLaw.Gen.ZDR1.Articles
import SlLaw.Gen.ZDR1.Refs

/-!
# ZDR-1 audit theorems

Facts about the generated ZDR-1 data (NPB 14), checked by the Lean kernel via `decide`.
-/

namespace SlLaw.ZDR1

set_option maxRecDepth 4000 in
theorem zdr1_article_count : zdr1Articles.length = 243 := by decide

theorem zdr1_repealed_ids :
    zdr1RepealedIds = ["218", "219", "220", "221", "222", "223"] := by decide

theorem zdr1_struck_ids :
    (zdr1Articles.filter (·.status == .struck)).map (·.id) = ["181"] := by decide

theorem zdr1_not_in_force_ids :
    zdr1NotInForceIds = ["181", "218", "219", "220", "221", "222", "223"] := by decide

set_option maxRecDepth 4000 in
/-- Every internal reference cites an article that exists in the act. -/
theorem zdr1_refs_resolve :
    zdr1Refs.all (fun r => zdr1ArticleIds.contains r.cited) = true := by decide

/-- The only internal reference to a repealed article: Art. 9 cites Art. 222. -/
theorem zdr1_refs_to_repealed :
    (zdr1Refs.filter (fun r => zdr1RepealedIds.contains r.cited)).map
      (fun r => (r.citing, r.cited)) = [("9", "222")] := by decide

/-- The only internal reference to an article not in force (repealed or struck). -/
theorem zdr1_refs_to_not_in_force :
    (zdr1Refs.filter (fun r => zdr1NotInForceIds.contains r.cited)).map
      (fun r => (r.citing, r.cited)) = [("9", "222")] := by decide

set_option maxRecDepth 4000 in
theorem zdr1_explicit_count :
    (zdr1Refs.filter (·.kind == .explicit)).length = 198 := by decide

theorem zdr1_parenthetical_count :
    (zdr1Refs.filter (·.kind == .parenthetical)).length = 31 := by decide

end SlLaw.ZDR1
