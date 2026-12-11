import SlLaw.Logic.Kernel.Grid
import SlLaw.Logic.Coupled

/-!
# ZDR-1 Arts. 142–158: working time, overtime, breaks and rest as grid rules

Source: ZDR-1 NPB 14 (`data/raw/zdr1_npb14.json`), read through the reconciled inventory
`data/reading/working-time/inventory.jsonl` (reader `"reconciled"`). Every rule, guard,
`WellFormed` conjunct, situation measure and coupling has a row in `wtQuotes` with its verbatim
Slovenian words; `tests/test_lean_quotes.py` checks each quote against the paragraph text.

The encoding is a reading of the text. Theorems about `wtLaw` are theorems about this encoding.

## Model (option A: totals)

* A **situation** `s : Nat → Nat` gives the facts of the case the employer does not choose
  (indices below, each 0 or 1). A rule's condition reads only situation measures.
* A **quantity** (`Q`) is what the employer chooses and the rules limit.
* A **rule** is a `GRule`: a condition on the situation and a fixed outcome `(Q.idx, Limit)`.
  Two outcomes clash when they limit the same quantity and a floor is above a ceiling.
* **Exceptions are guards.** Where the text makes an exception that changes a figure, the general
  rule is guarded by the negated exception condition (144(3) 170 h under `consent = 0`, 144(4)
  230 h under `consent = 1`; 155(1) 720 min under `uneven = 0`, 155(2) 660 min under `uneven = 1`).
* **Deviation flags** (`devFullTime`, `devAverage`, `devDailyRest`, `devWeeklyRest`,
  `devContract`) mark a case where a law, collective agreement or contract uses a deviation the
  text allows. A rule the deviation displaces is guarded by its flag being 0. What the deviation puts in its place is out of model.

## Units

Minutes for daily quantities (`day`, `break`, `dailyRest`) and for `weeklyRest` (156(1) states
24 h as one unbroken stretch; it is carried in minutes like the daily rest). Hours for weekly,
monthly and yearly totals (`fullTime`, `otWeek`, `otMonth`, `otYear`, `complementary`,
`weekWork`). Days for `workDays`. Every coupling is stated in **minutes**: an hour quantity
enters a coupling with coefficient 60.
-/

namespace SlLaw.ZDR1.WorkingTime

open Logic

deriving instance DecidableEq for Logic.Limit
deriving instance Repr for Logic.Limit

/-! ## Situation measures -/

/-- 1 iff the worker has given consent to overtime beyond the yearly limit (144(4)). -/
def consent : Nat := 0
/-- 1 iff working time is unevenly distributed or temporarily redistributed (148(6), 155(2)). -/
def uneven : Nat := 1
/-- 1 iff the worker is a night worker ("nočni delavec", 151(1)). -/
def nightWorker : Nat := 2
/-- 1 iff the risk assessment shows a higher risk of injury or damage to health at the post (152(2)). -/
def riskyPost : Nat := 3
/-- 1 iff the worker works full time ("delavec, ki dela polni delovni čas", 154(1), 147(1)). -/
def fullTimeWorker : Nat := 4
/-- 1 iff the worker is in one of the first five cases of 146(2) **and** the conditions under which
the provision that case cites bars overtime are met (ruling T7-2). The cases: protection of
pregnancy and parenthood (185: e.g. no prior written consent where 185 asks for it, or pregnancy or
breastfeeding with a risk shown), older worker (199: no written consent of the older worker), under
18, written occupational-medicine opinion, full time below 36 h on a post with higher risks under
143(3). The measure is a fact of the case; the encoding does not model the conditions of 185 or 199.
All five give the same outcome, so they share one measure. -/
def overtimeBan : Nat := 5
/-- 1 iff the worker works shorter hours under pension, disability, health insurance or other
regulations (the sixth case of 146(2)). Kept apart from `overtimeBan` because it implies part time
(`WellFormed`). -/
def shorterTimeByRegs : Nat := 6
/-- Deviation flag: a law, other regulation or collective agreement sets the full time (143(2),
143(3)). Displaces the 40 h default of 143(4). -/
def devFullTime : Nat := 7
/-- Deviation flag: the daily, weekly and monthly limits of 144(3) are taken as averages over a
period set by law or collective agreement (144(3), third sentence). Displaces the day, overtime
week and overtime month ceilings. -/
def devAverage : Nat := 8
/-- Deviation flag: a law or sector-level collective agreement lets the **daily** rest be given as
an average over a longer period (158(2), shift work, daily and weekly rest; 158(3), daily or weekly
rest). Displaces the daily rest floors of 155(1) and 155(2). Split from the weekly flag by ruling
T7-1, because 158(3) allows averaging either one. -/
def devDailyRest : Nat := 9
/-- Deviation flag: a law or sector-level collective agreement lets the **weekly** rest be given as
an average over a longer period (158(2), 158(3)). Displaces the weekly rest floor of 156(1). -/
def devWeeklyRest : Nat := 10
/-- Deviation flag: a contract under 157 (managers, procurators, executive staff, home workers)
arranges working time, night work, break and rest otherwise. Displaces every rule of 143–156 here
except 147(1), which concerns a separate contract with another employer. -/
def devContract : Nat := 11

/-- Number of situation measures. -/
def nSituation : Nat := 12

/-! ## Quantities -/

/-- Quantities the rules limit. No leave quantity is here: leave lives in `Leave.lean` (ruling R3). -/
inductive Q where
  | fullTime       -- full time in force, hours per week (143)
  | otWeek         -- overtime, hours per week (144(3))
  | otMonth        -- overtime, hours per month (144(3))
  | otYear         -- overtime, hours per year (144(3), 144(4))
  | day            -- length of the working day, minutes, overtime and break included (144(3), 142(1), 154(5))
  | dailyRest      -- unbroken rest in a 24 h period, minutes (155)
  | weeklyRest     -- unbroken rest in a 7-day period, beside the daily rest, minutes (156(1))
  | breakTime      -- break during daily work, minutes (154(1))
  | complementary  -- complementary work for another employer, hours per week (147(1))
  | workDays       -- days per week over which full time is distributed (148(5))
  | weekWork       -- working time in a week, overtime included, hours (148(6))
  deriving DecidableEq, Repr

def Q.idx : Q → Nat
  | .fullTime => 0
  | .otWeek => 1
  | .otMonth => 2
  | .otYear => 3
  | .day => 4
  | .dailyRest => 5
  | .weeklyRest => 6
  | .breakTime => 7
  | .complementary => 8
  | .workDays => 9
  | .weekWork => 10

def Q.unit : Q → String
  | .day | .dailyRest | .weeklyRest | .breakTime => "min"
  | .workDays => "days"
  | _ => "h"

/-- Every quantity, in index order. -/
def Q.all : List Q :=
  [.fullTime, .otWeek, .otMonth, .otYear, .day, .dailyRest, .weeklyRest, .breakTime, .complementary,
   .workDays, .weekWork]

/-- Number of quantities. -/
def nQ : Nat := 11

theorem Q.all_idx : Q.all.map Q.idx = List.range nQ := by decide
theorem Q.mem_all (q : Q) : q ∈ Q.all := by cases q <;> decide
theorem Q.idx_lt (q : Q) : q.idx < nQ := by cases q <;> decide

/-! ## Conditions -/

/-- Measure `i` is set (1 or more). -/
def is1 (i : Nat) : GCond := .atLeast i 1
/-- Measure `i` is not set (0). -/
def is0 (i : Nat) : GCond := .under i 1

/-- Conjunction of a list of conditions (`always` for none). -/
def allOf : List GCond → GCond
  | [] => .always
  | [c] => c
  | c :: cs => .both c (allOf cs)

/-- Real situations only. One conjunct:

* `shorterTimeByRegs = 1 → fullTimeWorker = 0`: a worker in the sixth case of 146(2) "dela krajši
  delovni čas", so does not work full time. Quote row `wt.wf.shorterTimeByRegs.notFullTime`. -/
def WellFormed : GCond :=
  .either (is0 shorterTimeByRegs) (is0 fullTimeWorker)

/-- No deviation flag is set. -/
def noDeviation : GCond :=
  allOf [is0 devFullTime, is0 devAverage, is0 devDailyRest, is0 devWeeklyRest, is0 devContract]

/-- The domain of the audit theorems: well-formed and no deviation. -/
def dom : GCond := .both WellFormed noDeviation

/-- Guard shared by every rule of 143–156: no 157 contract. -/
def no157 : GCond := is0 devContract

/-! ## Rules

Each rule's `cite` is its id in `wtQuotes`. Guards are written out in each condition. -/

/-- 143(1): full time at most 40 h a week. -/
def r143_1 : GRule (Nat × Limit) :=
  { cite := "wt.143-1.fullTime.atMost40", cond := no157, out := (Q.fullTime.idx, .atMost 40) }

/-- 143(4): with no law or collective agreement setting it, full time is 40 h a week; encoded as a
floor of 40 that, with 143(1), fixes full time at 40. Guard: `devFullTime = 0` (the words "Če polni
delovni čas ni določen z zakonom ali kolektivno pogodbo"). -/
def r143_4 : GRule (Nat × Limit) :=
  { cite := "wt.143-4.fullTime.atLeast40", cond := allOf [is0 devFullTime, no157]
    out := (Q.fullTime.idx, .atLeast 40) }

/-- 144(3): overtime at most 8 h a week. Guard: no averaging (`devAverage = 0`). -/
def r144_3_week : GRule (Nat × Limit) :=
  { cite := "wt.144-3.otWeek.atMost8", cond := allOf [is0 devAverage, no157]
    out := (Q.otWeek.idx, .atMost 8) }

/-- 144(3): overtime at most 20 h a month. Guard: no averaging (`devAverage = 0`). -/
def r144_3_month : GRule (Nat × Limit) :=
  { cite := "wt.144-3.otMonth.atMost20", cond := allOf [is0 devAverage, no157]
    out := (Q.otMonth.idx, .atMost 20) }

/-- 144(3): overtime at most 170 h a year. Guard: `consent = 0`, because 144(4) lifts the yearly
limit with the worker's consent. The yearly limit is not named in the averaging sentence. -/
def r144_3_year : GRule (Nat × Limit) :=
  { cite := "wt.144-3.otYear.atMost170", cond := allOf [is0 consent, no157]
    out := (Q.otYear.idx, .atMost 170) }

/-- 144(4): with the worker's consent, overtime at most 230 h a year in total. -/
def r144_4_year : GRule (Nat × Limit) :=
  { cite := "wt.144-4.otYear.atMost230", cond := allOf [is1 consent, no157]
    out := (Q.otYear.idx, .atMost 230) }

/-- 144(3): the working day at most 10 h (600 min), overtime included. Guard: no averaging. -/
def r144_3_day : GRule (Nat × Limit) :=
  { cite := "wt.144-3.day.atMost600", cond := allOf [is0 devAverage, no157]
    out := (Q.day.idx, .atMost 600) }

/-- The condition of 146(2): one of its six cases applies. -/
def ban146 : GCond := .either (is1 overtimeBan) (is1 shorterTimeByRegs)

/-- 146(2): no overtime (week). -/
def r146_2_week : GRule (Nat × Limit) :=
  { cite := "wt.146-2.otWeek.atMost0", cond := allOf [ban146, no157], out := (Q.otWeek.idx, .atMost 0) }

/-- 146(2): no overtime (month). -/
def r146_2_month : GRule (Nat × Limit) :=
  { cite := "wt.146-2.otMonth.atMost0", cond := allOf [ban146, no157], out := (Q.otMonth.idx, .atMost 0) }

/-- 146(2): no overtime (year). -/
def r146_2_year : GRule (Nat × Limit) :=
  { cite := "wt.146-2.otYear.atMost0", cond := allOf [ban146, no157], out := (Q.otYear.idx, .atMost 0) }

/-- 147(1): a full-time worker's complementary work for another employer at most 8 h a week. -/
def r147_1 : GRule (Nat × Limit) :=
  { cite := "wt.147-1.complementary.atMost8", cond := is1 fullTimeWorker
    out := (Q.complementary.idx, .atMost 8) }

/-- 148(5): under even distribution, full time spread over at least 4 days a week. -/
def r148_5 : GRule (Nat × Limit) :=
  { cite := "wt.148-5.workDays.atLeast4", cond := allOf [is0 uneven, no157]
    out := (Q.workDays.idx, .atLeast 4) }

/-- 148(6): under uneven distribution or temporary redistribution, working time at most 56 h a week. -/
def r148_6 : GRule (Nat × Limit) :=
  { cite := "wt.148-6.weekWork.atMost56", cond := allOf [is1 uneven, no157]
    out := (Q.weekWork.idx, .atMost 56) }

/-- 152(2): a night worker on a post with higher risks works at most 8 h (480 min) a day. -/
def r152_2 : GRule (Nat × Limit) :=
  { cite := "wt.152-2.day.atMost480", cond := allOf [is1 nightWorker, is1 riskyPost, no157]
    out := (Q.day.idx, .atMost 480) }

/-- 154(1): a full-time worker's break is at least 30 min. Guard: `uneven = 0`, because 154(3)
sets the break proportional to the day's length under uneven or redistributed working time (that
proportional length is out of model). -/
def r154_1 : GRule (Nat × Limit) :=
  { cite := "wt.154-1.breakTime.atLeast30", cond := allOf [is1 fullTimeWorker, is0 uneven, no157]
    out := (Q.breakTime.idx, .atLeast 30) }

/-- 155(1): daily rest at least 12 h (720 min). Guard: `uneven = 0`, because 155(2) sets 11 h for
uneven or redistributed working time. -/
def r155_1 : GRule (Nat × Limit) :=
  { cite := "wt.155-1.dailyRest.atLeast720", cond := allOf [is0 uneven, is0 devDailyRest, no157]
    out := (Q.dailyRest.idx, .atLeast 720) }

/-- 155(2): daily rest at least 11 h (660 min) under uneven or redistributed working time. -/
def r155_2 : GRule (Nat × Limit) :=
  { cite := "wt.155-2.dailyRest.atLeast660", cond := allOf [is1 uneven, is0 devDailyRest, no157]
    out := (Q.dailyRest.idx, .atLeast 660) }

/-- 156(1): weekly rest at least 24 h (1440 min), modelled per 7-day period. The 14-day average of
156(3) is out of model; the per-week floor is stricter than the averaged one (ruling T4-156). -/
def r156_1 : GRule (Nat × Limit) :=
  { cite := "wt.156-1.weeklyRest.atLeast1440.perWeek", cond := allOf [is0 devWeeklyRest, no157]
    out := (Q.weeklyRest.idx, .atLeast 1440) }

def wtRules : List (GRule (Nat × Limit)) :=
  [r143_1, r143_4, r144_3_week, r144_3_month, r144_3_year, r144_4_year, r144_3_day,
   r146_2_week, r146_2_month, r146_2_year, r147_1, r148_5, r148_6, r152_2, r154_1,
   r155_1, r155_2, r156_1]

/-! ## Clash: same quantity, floor above ceiling -/

/-- Boolean `Limit.Clash`. -/
def limitClashB : Limit → Limit → Bool
  | .atLeast a, .atMost b => decide (b < a)
  | .atMost b, .atLeast a => decide (b < a)
  | _, _ => false

theorem limitClashB_iff (a b : Limit) : limitClashB a b = true ↔ Limit.Clash a b := by
  cases a <;> cases b <;> simp [limitClashB, Limit.Clash]

/-- Two outcomes clash when they limit the same quantity and their limits clash. -/
def outClash (a b : Nat × Limit) : Bool := a.1 == b.1 && limitClashB a.2 b.2

theorem outClash_iff (a b : Nat × Limit) : outClash a b = true ↔ a.1 = b.1 ∧ Limit.Clash a.2 b.2 := by
  simp [outClash, limitClashB_iff]

/-- The working-time law over the situation measures. -/
def wtLaw : GLaw (Nat × Limit) := { measures := nSituation, rules := wtRules, clash := outClash }

/-- The rules of `wtLaw` that limit quantity `q`, as a law of their own (for per-quantity completeness). -/
def wtLawOf (q : Q) : GLaw (Nat × Limit) :=
  { wtLaw with rules := wtRules.filter fun r => r.out.1 == q.idx }

/-- The limits in force in situation `s`. -/
def wtLimits (s : Nat → Nat) : Coupled.Limits :=
  (wtRules.filter fun r => r.cond.eval s).map (·.out)

/-! ## Couplings (all terms in minutes) -/

/-- 155(1) "v obdobju 24 ur" with the fact that a day has 1440 min: working day + daily rest ≤ 1440.
The break is inside the working day (142(1), 154(5)), so it is not a separate term. -/
def c155_day : Coupled.Coupling :=
  { cite := "wt.c.155-1.dayPlusDailyRest", coeffs := [(Q.day.idx, 1), (Q.dailyRest.idx, 1)], bound := 1440 }

/-- 156(1) with the fact that 7 days have 10080 min, for a week at full time plus overtime:
60·(full time + overtime per week + complementary work) + weekly rest + 6·daily rest ≤ 10080.
The weekly rest comes beside the daily rest ("poleg"); six daily rests are counted, one after each
of at most six working days beside the weekly rest. -/
def c156_weekEven : Coupled.Coupling :=
  { cite := "wt.c.156-1.weekFullTime"
    coeffs := [(Q.fullTime.idx, 60), (Q.otWeek.idx, 60), (Q.complementary.idx, 60),
               (Q.weeklyRest.idx, 1), (Q.dailyRest.idx, 6)]
    bound := 10080 }

/-- 156(1) with the 7-day fact, for a week of uneven working time (148(6)):
60·(working time in the week + complementary work) + weekly rest + 6·daily rest ≤ 10080. -/
def c156_weekUneven : Coupled.Coupling :=
  { cite := "wt.c.156-1.weekWork"
    coeffs := [(Q.weekWork.idx, 60), (Q.complementary.idx, 60), (Q.weeklyRest.idx, 1), (Q.dailyRest.idx, 6)]
    bound := 10080 }

def wtCouplings : List Coupled.Coupling := [c155_day, c156_weekEven, c156_weekUneven]

/-! ## Quotes

`(id, site, verbatim quote)`, one row per rule, situation measure (its defining words), guard,
`WellFormed` conjunct, definition the encoding uses, and coupling. Physical facts have site
`"fact"` and an empty quote; the fact is stated in the row's reading (`rules.jsonl`). -/

def wtQuotes : List (String × String × String) := [
  -- rules
  ("wt.143-1.fullTime.atMost40", "143(1)", "Polni delovni čas ne sme biti daljši od 40 ur na teden."),
  ("wt.143-4.fullTime.atLeast40", "143(4)",
   "Če polni delovni čas ni določen z zakonom ali kolektivno pogodbo, se šteje kot polni delovni čas delovni čas 40 ur na teden."),
  ("wt.144-3.otWeek.atMost8", "144(3)", "Nadurno delo lahko traja največ osem ur na teden"),
  ("wt.144-3.otMonth.atMost20", "144(3)", "največ 20 ur na mesec"),
  ("wt.144-3.otYear.atMost170", "144(3)", "največ 170 ur na leto"),
  ("wt.144-4.otYear.atMost230", "144(4)",
   "Nadurno delo lahko s soglasjem delavca traja tudi preko letne časovne omejitve iz prejšnjega odstavka, vendar skupaj največ 230 ur na leto."),
  ("wt.144-3.day.atMost600", "144(3)", "Delovni dan lahko traja največ deset ur."),
  ("wt.146-2.otWeek.atMost0", "146(2)",
   "Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona"),
  ("wt.146-2.otMonth.atMost0", "146(2)",
   "Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona"),
  ("wt.146-2.otYear.atMost0", "146(2)",
   "Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona"),
  ("wt.147-1.complementary.atMost8", "147(1)",
   "Delavec, ki dela polni delovni čas, sme izjemoma skleniti pogodbo o zaposlitvi s krajšim delovnim časom z drugim delodajalcem, vendar največ za osem ur na teden"),
  ("wt.148-5.workDays.atLeast4", "148(5)",
   "Pri enakomerni razporeditvi polni delovni čas ne sme biti razporejen na manj kot štiri dni v tednu."),
  ("wt.148-6.weekWork.atMost56", "148(6)",
   "Pri neenakomerni razporeditvi ter začasni prerazporeditvi polnega delovnega časa delovni čas ne sme trajati več kot 56 ur na teden."),
  ("wt.152-2.day.atMost480", "152(2)",
   "Delovni čas nočnega delavca, ki dela na delovnem mestu, na katerem iz ocene tveganja izhaja večja nevarnost za poškodbe ali zdravstvene okvare, ne sme trajati več kot osem ur na dan."),
  ("wt.154-1.breakTime.atLeast30", "154(1)",
   "Med dnevnim delom ima delavec, ki dela polni delovni čas, pravico do odmora, ki traja 30 minut."),
  ("wt.155-1.dailyRest.atLeast720", "155(1)",
   "Delavec ima v obdobju 24 ur pravico do počitka, ki traja nepretrgoma najmanj 12 ur."),
  ("wt.155-2.dailyRest.atLeast660", "155(2)",
   "Delavec, ki mu je delovni čas neenakomerno razporejen ali začasno prerazporejen, ima v obdobju 24 ur pravico do počitka, ki traja nepretrgoma najmanj 11 ur."),
  ("wt.156-1.weeklyRest.atLeast1440.perWeek", "156(1)",
   "pravico do počitka v trajanju najmanj 24 neprekinjenih ur"),
  -- exception guards
  ("wt.guard.144-3.otYear.consent0", "144(4)", "s soglasjem delavca"),
  ("wt.guard.154-1.uneven0", "154(3)",
   "Dolžina odmora se v primeru neenakomerne razporeditve ali začasne prerazporeditve delovnega časa določi sorazmerno dolžini dnevnega delovnega časa."),
  ("wt.guard.155-1.uneven0", "155(2)",
   "Delavec, ki mu je delovni čas neenakomerno razporejen ali začasno prerazporejen"),
  -- situation measures
  ("wt.m.consent", "144(4)", "s soglasjem delavca"),
  ("wt.m.uneven", "148(6)", "Pri neenakomerni razporeditvi ter začasni prerazporeditvi polnega delovnega časa"),
  ("wt.m.nightWorker", "151(1)",
   "Delavec, ki dela ponoči vsaj tri ure svojega dnevnega delovnega časa oziroma delavec, ki dela ponoči vsaj tretjino polnega letnega delovnega časa, ima pravico do posebnega varstva (v nadaljnjem besedilu: nočni delavec)."),
  ("wt.m.riskyPost", "152(2)", "na katerem iz ocene tveganja izhaja večja nevarnost za poškodbe ali zdravstvene okvare"),
  ("wt.m.fullTimeWorker", "154(1)", "delavec, ki dela polni delovni čas"),
  ("wt.m.overtimeBan.protection185", "146(2)",
   "delavki ali delavcu v skladu z določbami tega zakona zaradi varstva nosečnosti in starševstva (185. člen)"),
  ("wt.m.overtimeBan.older199", "146(2)", "starejšemu delavcu (199. člen)"),
  ("wt.m.overtimeBan.under18", "146(2)", "delavcu, ki še ni dopolnil 18 let starosti"),
  ("wt.m.overtimeBan.medical", "146(2)",
   "delavcu, kateremu bi se po pisnem mnenju izvajalca medicine dela, oblikovanem ob upoštevanju mnenja osebnega zdravnika, zaradi takega dela lahko poslabšalo zdravstveno stanje"),
  ("wt.m.overtimeBan.riskyShort", "146(2)",
   "delavcu, ki ima polni delovni čas krajši od 36 ur na teden zaradi dela na delovnem mestu, kjer obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare v skladu s tretjim odstavkom 143. člena tega zakona"),
  ("wt.m.shorterTimeByRegs", "146(2)",
   "delavcu, ki dela krajši delovni čas v skladu s predpisi o pokojninskem in invalidskem zavarovanju, predpisi o zdravstvenem zavarovanju ali drugimi predpisi"),
  -- deviation flags (each also the guard of the rules it displaces)
  ("wt.dev.fullTime.143-2", "143(2)",
   "Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden."),
  ("wt.dev.fullTime.143-3", "143(3)",
   "Z zakonom ali drugim predpisom v skladu z zakonom ali kolektivno pogodbo se lahko določi za delovna mesta, pri katerih obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare, polni delovni čas, ki traja manj kot 36 ur na teden."),
  ("wt.dev.average.144-3", "144(3)",
   "Dnevna, tedenska in mesečna časovna omejitev se lahko upošteva kot povprečna omejitev v obdobju, določenem z zakonom ali kolektivno pogodbo"),
  ("wt.dev.dailyRest.158-2", "158(2)",
   "Z zakonom ali kolektivnimi pogodbami na ravni dejavnosti se lahko določi, da se dnevni in tedenski počitek v povprečnem minimalnem trajanju, kot ga določa zakon, v primerih izmenskega dela zagotavlja v določenem daljšem časovnem obdobju"),
  ("wt.dev.dailyRest.158-3", "158(3)",
   "se lahko z zakonom ali kolektivnimi pogodbami na ravni dejavnosti določi, da se dnevni ali tedenski počitek v povprečnem minimalnem trajanju, kot je določen z zakonom, zagotavlja v določenem daljšem časovnem obdobju"),
  ("wt.dev.weeklyRest.158-2", "158(2)",
   "Z zakonom ali kolektivnimi pogodbami na ravni dejavnosti se lahko določi, da se dnevni in tedenski počitek v povprečnem minimalnem trajanju, kot ga določa zakon, v primerih izmenskega dela zagotavlja v določenem daljšem časovnem obdobju"),
  ("wt.dev.weeklyRest.158-3", "158(3)",
   "se lahko z zakonom ali kolektivnimi pogodbami na ravni dejavnosti določi, da se dnevni ali tedenski počitek v povprečnem minimalnem trajanju, kot je določen z zakonom, zagotavlja v določenem daljšem časovnem obdobju"),
  ("wt.dev.contract.157", "157",
   "Delavec in delodajalec lahko v pogodbi o zaposlitvi drugače, ne glede na določbe tega zakona, uredita delovni čas, nočno delo, odmor, dnevni in tedenski počitek"),
  -- WellFormed conjunct
  ("wt.wf.shorterTimeByRegs.notFullTime", "146(2)", "delavcu, ki dela krajši delovni čas"),
  -- definitions used by the encoding (what the quantity `day` measures)
  ("wt.def.day.includesBreak.142-1", "142(1)",
   "Delovni čas je efektivni delovni čas in čas odmora po 154. členu tega zakona ter čas upravičenih odsotnosti z dela"),
  ("wt.def.day.includesBreak.154-5", "154(5)", "Čas odmora med dnevnim delom se všteva v delovni čas."),
  -- couplings and the physical facts they rest on
  ("wt.c.155-1.dayPlusDailyRest", "155(1)", "v obdobju 24 ur"),
  ("wt.c.156-1.weekFullTime", "156(1)",
   "Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena"),
  ("wt.c.156-1.weekWork", "156(1)",
   "Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena"),
  ("wt.fact.day1440", "fact", ""),
  ("wt.fact.week10080", "fact", "")
]

/-! ## Figure checks -/

/-- A situation with exactly the listed measures set to 1. -/
def sit (ones : List Nat) : Nat → Nat := fun i => if ones.contains i then 1 else 0

/-- Every measure 0 except full-time worker: the general ceilings and floors are all in force. -/
example :
    let ls := wtLimits (sit [fullTimeWorker])
    (Q.otWeek.idx, Limit.atMost 8) ∈ ls ∧ (Q.otMonth.idx, Limit.atMost 20) ∈ ls ∧
    (Q.otYear.idx, Limit.atMost 170) ∈ ls ∧ (Q.day.idx, Limit.atMost 600) ∈ ls ∧
    (Q.fullTime.idx, Limit.atMost 40) ∈ ls ∧ (Q.dailyRest.idx, Limit.atLeast 720) ∈ ls ∧
    (Q.weeklyRest.idx, Limit.atLeast 1440) ∈ ls ∧ (Q.breakTime.idx, Limit.atLeast 30) ∈ ls := by
  decide

/-- With consent the yearly overtime ceiling is 230 and 170 is not in force (guard check). -/
example :
    (Q.otYear.idx, Limit.atMost 230) ∈ wtLimits (sit [fullTimeWorker, consent]) ∧
    (Q.otYear.idx, Limit.atMost 170) ∉ wtLimits (sit [fullTimeWorker, consent]) := by
  decide

/-- Without consent, 230 is not in force. -/
example : (Q.otYear.idx, Limit.atMost 230) ∉ wtLimits (sit [fullTimeWorker]) := by decide

/-- Uneven working time: daily rest floor 660, and 720 is not in force. -/
example :
    (Q.dailyRest.idx, Limit.atLeast 660) ∈ wtLimits (sit [uneven]) ∧
    (Q.dailyRest.idx, Limit.atLeast 720) ∉ wtLimits (sit [uneven]) := by
  decide

/-- Night worker on a post with higher risks: the day ceiling includes 480 (beside 600). -/
example :
    (Q.day.idx, Limit.atMost 480) ∈ wtLimits (sit [nightWorker, riskyPost]) ∧
    (Q.day.idx, Limit.atMost 600) ∈ wtLimits (sit [nightWorker, riskyPost]) := by
  decide

/-- Uneven working time: the 30-min break floor is not in force (154(3) guard). -/
example : (Q.breakTime.idx, Limit.atLeast 30) ∉ wtLimits (sit [fullTimeWorker, uneven]) := by decide

/-- A night worker on an ordinary post has no 480 ceiling. -/
example : (Q.day.idx, Limit.atMost 480) ∉ wtLimits (sit [nightWorker]) := by decide

/-- 146(2): overtime ceilings of 0 for any of its cases. -/
example :
    (Q.otWeek.idx, Limit.atMost 0) ∈ wtLimits (sit [overtimeBan]) ∧
    (Q.otYear.idx, Limit.atMost 0) ∈ wtLimits (sit [shorterTimeByRegs]) := by
  decide

/-- A deviation flag removes exactly the rules it displaces. -/
example :
    (Q.day.idx, Limit.atMost 600) ∉ wtLimits (sit [devAverage]) ∧
    (Q.otYear.idx, Limit.atMost 170) ∈ wtLimits (sit [devAverage]) ∧
    (Q.fullTime.idx, Limit.atLeast 40) ∉ wtLimits (sit [devFullTime]) ∧
    (Q.fullTime.idx, Limit.atMost 40) ∈ wtLimits (sit [devFullTime]) ∧
    wtLimits (sit [devContract]) = [] ∧
    wtLimits (sit [devContract, fullTimeWorker]) = [(Q.complementary.idx, .atMost 8)] := by
  decide

/-- The two rest flags (ruling T7-1): each removes only its own floors. -/
example :
    (Q.dailyRest.idx, Limit.atLeast 720) ∉ wtLimits (sit [devDailyRest]) ∧
    (Q.dailyRest.idx, Limit.atLeast 660) ∉ wtLimits (sit [uneven, devDailyRest]) ∧
    (Q.weeklyRest.idx, Limit.atLeast 1440) ∈ wtLimits (sit [devDailyRest]) ∧
    (Q.weeklyRest.idx, Limit.atLeast 1440) ∉ wtLimits (sit [devWeeklyRest]) ∧
    (Q.dailyRest.idx, Limit.atLeast 720) ∈ wtLimits (sit [devWeeklyRest]) := by
  decide

/-! ## Guard pairs (Review Focus 1): the general rule never covers the exception's case -/

theorem guard_144_year (s : Nat → Nat) : (r144_3_year.cond.eval s && r144_4_year.cond.eval s) = false := by
  simp only [r144_3_year, r144_4_year, allOf, no157, is0, is1, GCond.eval]
  cases h : decide (s consent < 1) <;> simp_all <;> omega

theorem guard_155 (s : Nat → Nat) : (r155_1.cond.eval s && r155_2.cond.eval s) = false := by
  simp only [r155_1, r155_2, allOf, no157, is0, is1, GCond.eval]
  cases h : decide (s uneven < 1) <;> simp_all <;> omega

/-- Without a 157 contract, exactly one yearly overtime ceiling of 144 applies. -/
theorem guard_144_year_cover (s : Nat → Nat) (h : s devContract = 0) :
    (r144_3_year.cond.eval s || r144_4_year.cond.eval s) = true := by
  simp only [r144_3_year, r144_4_year, allOf, no157, is0, is1, GCond.eval]
  simp [h]; omega

/-- Without a daily rest deviation or 157 contract, exactly one daily rest floor of 155 applies. -/
theorem guard_155_cover (s : Nat → Nat) (h₁ : s devDailyRest = 0) (h₂ : s devContract = 0) :
    (r155_1.cond.eval s || r155_2.cond.eval s) = true := by
  simp only [r155_1, r155_2, allOf, no157, is0, is1, GCond.eval]
  simp [h₁, h₂]; omega

/-! ## `WellFormed` (Review Focus 2): each conjunct excludes a grid point -/

/-- The conjunct `shorterTimeByRegs → ¬ fullTimeWorker` excludes the point where both are set. -/
example : WellFormed.eval (sit [shorterTimeByRegs, fullTimeWorker]) = false := by decide
example : WellFormed.eval (sit [shorterTimeByRegs]) = true := by decide
example : WellFormed.eval (sit [fullTimeWorker]) = true := by decide

/-- `noDeviation` excludes each flag. -/
example : [devFullTime, devAverage, devDailyRest, devWeeklyRest, devContract].all (fun f => !noDeviation.eval (sit [f])) = true := by
  decide
example : dom.eval (sit []) = true := by decide

/-- The law names only situation measures. -/
example : wtLaw.WellScoped := by decide
example : ∀ p ∈ wtLaw.gapConsts dom, p.1 < wtLaw.measures := by decide

/-- Every coupling names quantities only. -/
example : wtCouplings.all (fun c => c.coeffs.all (·.1 < nQ)) = true := by decide

end SlLaw.ZDR1.WorkingTime
