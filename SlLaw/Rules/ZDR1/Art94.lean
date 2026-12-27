/-!
# ZDR-1 Art. 94: minimum notice periods

Length of service with the employer, including legal predecessors (94(5)), is given as
`years`, the number of completed years, and `over`, which is `true` when service strictly
exceeds `years` completed years, even by a day. All periods are in days.
-/

namespace SlLaw.ZDR1.Art94

/-- Reason for termination, as distinguished by Art. 94(1)-(4). -/
inductive Reason
  | probation
  | byEmployee
  | businessOrIncapacity
  | fault
  deriving DecidableEq, Repr

/-- 94(2) trailing: an agreed notice period by the employee may not exceed 60 days. -/
def maxAgreedByEmployee : Nat := 60

/-- Minimum notice period in days.

* `years`: completed years of service with the employer, including legal predecessors (94(5)).
* `over`: `true` iff service strictly exceeds `years` completed years, even by a day.
  Exactly one year is `years = 1, over = false`; one year and a day is `years = 1, over = true`.
* `sectoral`: a notice period set by a collective agreement at the level of the sector
  ("kolektivna pogodba na ravni dejavnosti", 94(3) trailing 2). It is ignored unless service is
  over 25 years ("nad 25 let"), i.e. `years > 25 ∨ (years = 25 ∧ over)`.

Branches:

* 94(1) probation: 7 days.
* 94(4) termination by the employer for a fault-based reason: 15 days.
* 94(2) regular termination by the employee: "do enega leta" (`years = 0`) 15 days,
  "od enega leta" (`years ≥ 1`) 30 days.
* 94(3) regular termination by the employer for a business reason or incapacity:
  - "do enega leta" (`years = 0`): 15 days;
  - "od enega do dveh let" (`years = 1`, or exactly two years `years = 2 ∧ ¬over`): 30 days;
  - 94(3) trailing 2, "nad 25 let" (`years > 25 ∨ (years = 25 ∧ over)`): 80 days, or the
    sectoral period if one is set, but not less than 60 days;
  - otherwise, 94(3) trailing 1, "nad dve leti": 30 days plus 2 days for each completed
    year ("izpolnjeno leto") beyond the second, `30 + 2 * (years - 2)`, at most 60 days.
    Counting only completed years beyond the second is a reading a lawyer should confirm;
    a literal alternative adds 2 days for every completed year of service. -/
def minNotice (r : Reason) (years : Nat) (over : Bool) (sectoral : Option Nat := none) : Nat :=
  match r with
  -- 94(1): seven days
  | .probation => 7
  -- 94(4): 15 days
  | .fault => 15
  -- 94(2): up to one year 15, from one year 30
  | .byEmployee => if years = 0 then 15 else 30
  -- 94(3) and its trailing sentences
  | .businessOrIncapacity =>
    if years = 0 then 15
    else if years = 1 ∨ (years = 2 ∧ over = false) then 30
    else if years > 25 ∨ (years = 25 ∧ over = true) then
      match sectoral with
      | none => 80
      | some s => max 60 s
    else min 60 (30 + 2 * (years - 2))

/-- The other reading of 94(3), first trailing sentence: two days are added for **every** completed year
once service is over two years, `30 + 2 * years`, at most 60 days. All other cases are as in
`minNotice`. Which reading is right awaits a lawyer; the contract checker reports both figures. -/
def minNoticeAllYears (r : Reason) (years : Nat) (over : Bool) (sectoral : Option Nat := none) : Nat :=
  match r with
  | .businessOrIncapacity =>
    if years < 2 ∨ (years = 2 ∧ over = false) ∨ years > 25 ∨ (years = 25 ∧ over = true) then
      minNotice r years over sectoral
    else min 60 (30 + 2 * years)
  | _ => minNotice r years over sectoral

example : minNoticeAllYears .businessOrIncapacity 2 false = 30 := by decide
example : minNoticeAllYears .businessOrIncapacity 2 true = 34 := by decide
example : minNoticeAllYears .businessOrIncapacity 10 true = 50 := by decide
example : minNoticeAllYears .businessOrIncapacity 15 false = 60 := by decide
example : minNoticeAllYears .businessOrIncapacity 25 false = 60 := by decide
example : minNoticeAllYears .businessOrIncapacity 25 true = 80 := by decide

/-- The two readings differ only from just over 2 years to under 17, and `minNotice` is never the
larger. -/
theorem readings_differ :
    (List.range 50).all (fun y => [false, true].all (fun o =>
      decide (minNotice .businessOrIncapacity y o ≤ minNoticeAllYears .businessOrIncapacity y o) &&
      (decide (minNotice .businessOrIncapacity y o = minNoticeAllYears .businessOrIncapacity y o) ==
        decide (y < 2 ∨ (y = 2 ∧ o = false) ∨ 17 ≤ y)))) = true := by
  decide

/-- Verbatim Slovenian text of Art. 94 (paragraph lead-in with its indents, trailing sentences separate). -/
def quote94 : List (String × String) := [
  ("94(1)",
   "V primeru odpovedi pogodbe o zaposlitvi v času poskusnega dela s strani delavca ali delodajalca zaradi neuspešno opravljenega poskusnega dela je odpovedni rok sedem dni."),
  ("94(2)",
   "V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega leta zaposlitve pri delodajalcu 30 dni."),
  ("94(2) trailing",
   "S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni."),
  ("94(3)",
   "V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni."),
  ("94(3) trailing 1",
   "Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni."),
  ("94(3) trailing 2",
   "Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni."),
  ("94(4)",
   "V primeru odpovedi pogodbe o zaposlitvi s strani delodajalca iz krivdnega razloga je odpovedni rok 15 dni."),
  ("94(5)",
   "Za dobo zaposlitve pri delodajalcu se šteje tudi doba zaposlitve pri njegovih pravnih prednikih.")
]


example : minNotice .probation 0 false = 7 := by decide
example : minNotice .probation 40 true = 7 := by decide
example : minNotice .fault 0 false = 15 := by decide
example : minNotice .fault 40 true = 15 := by decide
example : minNotice .byEmployee 0 true = 15 := by decide
example : minNotice .byEmployee 1 false = 30 := by decide
example : minNotice .byEmployee 40 true = 30 := by decide
example : minNotice .businessOrIncapacity 0 true = 15 := by decide
example : minNotice .businessOrIncapacity 1 false = 30 := by decide
example : minNotice .businessOrIncapacity 2 false = 30 := by decide
example : minNotice .businessOrIncapacity 2 true = 30 := by decide
example : minNotice .businessOrIncapacity 3 false = 32 := by decide
example : minNotice .businessOrIncapacity 16 false = 58 := by decide
example : minNotice .businessOrIncapacity 17 false = 60 := by decide
example : minNotice .businessOrIncapacity 24 true = 60 := by decide
example : minNotice .businessOrIncapacity 25 false = 60 := by decide
example : minNotice .businessOrIncapacity 25 true = 80 := by decide
example : minNotice .businessOrIncapacity 26 false = 80 := by decide
example : minNotice .businessOrIncapacity 25 true (some 70) = 70 := by decide
example : minNotice .businessOrIncapacity 25 true (some 50) = 60 := by decide
example : minNotice .businessOrIncapacity 25 false (some 70) = 60 := by decide
example : minNotice .businessOrIncapacity 26 false (some 90) = 90 := by decide

/-- For every number of completed years below 50 and either value of `over`, the employer's
minimum notice without a sectoral period is at most 80 days. -/
theorem employer_le_80 :
    (List.range 50).all (fun y => [false, true].all (fun o =>
      decide (minNotice .businessOrIncapacity y o ≤ 80))) = true := by
  decide

/-- For every number of completed years below 50 and either value of `over`, the employee's
minimum notice is within the 60-day cap on an agreed period (94(2) trailing). -/
theorem employee_le_cap :
    (List.range 50).all (fun y => [false, true].all (fun o =>
      decide (minNotice .byEmployee y o ≤ maxAgreedByEmployee))) = true := by
  decide

end SlLaw.ZDR1.Art94
