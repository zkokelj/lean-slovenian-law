import SlLaw.Gen.ZGD1.Articles
import SlLaw.Gen.ZGD1.Refs
import SlLaw.Kernel.Refs

/-!
# ZGD-1 audit theorems

Facts about the generated ZGD-1 data (NPB 24), checked by the Lean kernel via `decide`.
The reference theorems use `decide +kernel`: the kernel evaluates the decision procedure
directly, without the elaborator's `whnf`, which times out on 1,582 references. No
compiled code is trusted. Resolution goes through the generated
index list `zgd1RefTargets` and `refs_resolve_of_targets` (`SlLaw/Kernel/Refs.lean`).
-/

namespace SlLaw.ZGD1

set_option maxRecDepth 20000 in
theorem zgd1_article_count : zgd1Articles.length = 843 := by decide

set_option maxRecDepth 20000 in
theorem zgd1_lettered_count :
    (zgd1ArticleIds.filter (fun i => i.toList.contains '.')).length = 134 := by decide

set_option maxRecDepth 20000 in
theorem zgd1_repealed_ids : zgd1RepealedIds = ["49", "703"] := by decide

set_option maxRecDepth 20000 in
theorem zgd1_not_in_force_ids :
    zgd1NotInForceIds =
      ["10.b", "40", "49", "158", "159", "160", "161", "162", "163", "164", "165", "166",
       "167", "179", "180", "243", "244", "245", "246", "302", "579.a", "678", "687.a",
       "703"] := by decide

set_option maxRecDepth 100000 in
/-- The generated indices point at the cited articles (one lookup per reference). -/
theorem zgd1_ref_targets_ok : targetsOk zgd1ArticleIds zgd1Refs zgd1RefTargets = true := by
  decide +kernel

/-- Every internal reference cites an article that exists in the act. -/
theorem zgd1_refs_resolve :
    zgd1Refs.all (fun r => zgd1ArticleIds.contains r.cited) = true :=
  refs_resolve_of_targets _ _ _ zgd1_ref_targets_ok

set_option maxRecDepth 100000 in
/-- The internal references to an article not in force. Art. 281.b reaches 579.a (struck)
only through the range "579. do 673.a"; Art. 695 cites Art. 244 (struck) directly. -/
theorem zgd1_refs_to_not_in_force :
    (zgd1Refs.filter (fun r => zgd1NotInForceIds.contains r.cited)).map
      (fun r => (r.citing, r.cited)) = [("281.b", "579.a"), ("695", "244")] := by decide +kernel

set_option maxRecDepth 100000 in
theorem zgd1_explicit_count :
    (zgd1Refs.filter (·.kind == .explicit)).length = 1419 := by decide +kernel

set_option maxRecDepth 100000 in
theorem zgd1_parenthetical_count :
    (zgd1Refs.filter (·.kind == .parenthetical)).length = 163 := by decide +kernel

end SlLaw.ZGD1
