/-!
# ZDR-1 Art. 94: minimum notice periods

Months are completed months of service with the employer, including predecessors (94(5)).
All periods are in days.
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

/-- Minimum notice period in days. `sectoral` is the period set by a sector-level
collective agreement for the over-25-years case of 94(3) (used only there). -/
def minNotice (r : Reason) (months : Nat) (sectoral : Option Nat := none) : Nat :=
  match r with
  -- 94(1): seven days
  | .probation => 7
  -- 94(4): 15 days
  | .fault => 15
  -- 94(2): under one year 15, from one year 30
  | .byEmployee => if months < 12 then 15 else 30
  -- 94(3) and its trailing sentences
  | .businessOrIncapacity =>
    if months < 12 then 15
    else if months ≤ 24 then 30
    else if months ≤ 300 then min 60 (30 + 2 * (months / 12 - 2))
    else match sectoral with
      | none => 80
      | some s => max 60 s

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


example : minNotice .probation 0 = 7 := by decide
example : minNotice .probation 400 = 7 := by decide
example : minNotice .fault 0 = 15 := by decide
example : minNotice .fault 400 = 15 := by decide
example : minNotice .byEmployee 11 = 15 := by decide
example : minNotice .byEmployee 12 = 30 := by decide
example : minNotice .byEmployee 400 = 30 := by decide
example : minNotice .businessOrIncapacity 0 = 15 := by decide
example : minNotice .businessOrIncapacity 11 = 15 := by decide
example : minNotice .businessOrIncapacity 12 = 30 := by decide
example : minNotice .businessOrIncapacity 24 = 30 := by decide
example : minNotice .businessOrIncapacity 25 = 30 := by decide
example : minNotice .businessOrIncapacity 36 = 32 := by decide
example : minNotice .businessOrIncapacity 192 = 58 := by decide
example : minNotice .businessOrIncapacity 204 = 60 := by decide
example : minNotice .businessOrIncapacity 300 = 60 := by decide
example : minNotice .businessOrIncapacity 301 = 80 := by decide
example : minNotice .businessOrIncapacity 301 (some 70) = 70 := by decide
example : minNotice .businessOrIncapacity 301 (some 50) = 60 := by decide
example : minNotice .businessOrIncapacity 300 (some 70) = 60 := by decide

set_option maxRecDepth 100000 in
theorem employer_le_80 :
    (List.range 600).all (fun m => decide (minNotice .businessOrIncapacity m ≤ 80)) = true := by
  decide

set_option maxRecDepth 100000 in
theorem employee_le_cap :
    (List.range 600).all (fun m => decide (minNotice .byEmployee m ≤ maxAgreedByEmployee)) = true := by
  decide

end SlLaw.ZDR1.Art94
