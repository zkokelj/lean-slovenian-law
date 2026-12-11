import SlLaw.Gen.ZVPot1.Articles
import SlLaw.Gen.ZVPot1.Refs

/-!
# ZVPot-1 audit theorems

Facts about the generated ZVPot-1 data (NPB 1, in use from 12 Dec 2026), checked by the
Lean kernel via `decide`.
-/

namespace SlLaw.ZVPot1

set_option maxRecDepth 8000 in
theorem zvpot1_article_count : zvpot1Articles.length = 266 := by decide

set_option maxRecDepth 8000 in
theorem zvpot1_lettered_ids :
    zvpot1ArticleIds.filter (fun i => i.toList.contains '.') =
      ["57.a", "98.a", "98.b", "98.c", "98.d", "98.e", "98.f", "98.g", "98.h", "99.a",
       "101.a", "102.a", "138.a", "150.a", "151.a", "151.b", "154.a"] := by decide

set_option maxRecDepth 8000 in
theorem zvpot1_not_in_force_ids : zvpot1NotInForceIds = ["158"] := by decide

set_option maxRecDepth 8000 in
theorem zvpot1_repealed_ids : zvpot1RepealedIds = [] := by decide

set_option maxRecDepth 20000 in
/-- Every internal reference cites an article that exists in the act. -/
theorem zvpot1_refs_resolve :
    zvpot1Refs.all (fun r => zvpot1ArticleIds.contains r.cited) = true := by decide

set_option maxRecDepth 20000 in
/-- No internal reference cites an article that is not in force. -/
theorem zvpot1_refs_to_not_in_force :
    zvpot1Refs.filter (fun r => zvpot1NotInForceIds.contains r.cited) = [] := by decide

set_option maxRecDepth 20000 in
theorem zvpot1_explicit_count :
    (zvpot1Refs.filter (·.kind == .explicit)).length = 437 := by decide

set_option maxRecDepth 20000 in
theorem zvpot1_parenthetical_count :
    (zvpot1Refs.filter (·.kind == .parenthetical)).length = 101 := by decide

end SlLaw.ZVPot1
