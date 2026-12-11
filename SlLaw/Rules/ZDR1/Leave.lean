/-!
# ZDR-1 Arts. 159–165: annual leave and paid personal absence

Source: ZDR-1 NPB 14 (`data/raw/zdr1_npb14.json`), read through the reconciled inventory
`data/reading/working-time/inventory.jsonl` (reader `"reconciled"`). Every function and constant
has a row in `leaveQuotes` with its verbatim Slovenian words.

Leave is counted in working days (160(4), 160(5)). Weeks become days through the worker's number of
working days per week, `daysPerWeek` (159(2), second sentence): four weeks are 20 days for a 5-day
week and 24 for a 6-day week.

Leave has floors only. No leave quantity is a quantity of the working-time grid law (ruling R3),
and nothing in this module bounds leave from above: 160(1) lets a collective agreement or contract
set longer leave. The 165 figure of seven days is a bound on the worker's right to paid personal
absence, not on leave (ruling T5-165); it is a plain constant here.
-/

namespace SlLaw.ZDR1.Leave

/-- `weeks` weeks of leave in working days, for a worker with `daysPerWeek` working days a week
(159(2), 160(4), 160(5)). -/
def weeksToDays (weeks daysPerWeek : Nat) : Nat := weeks * daysPerWeek

/-- Minimum annual leave in working days.

* 159(2): four weeks, full time and part time alike: `weeksToDays 4 daysPerWeek`.
* 159(3): `category` is true for an older worker, an invalid, a worker with at least 60 % physical
  impairment, or a worker caring for a child who needs special care: three more days, once, even if
  several categories apply (the text does not add them up).
* 159(4): one more day for each child under 15 (`children`). -/
def minLeaveDays (daysPerWeek : Nat) (category : Bool) (children : Nat) : Nat :=
  weeksToDays 4 daysPerWeek + (if category then 3 else 0) + children

/-- 161(1) with 161(3): the proportional part of annual leave `annual` for `months` months of
employment in the calendar year, 1/12 per month, half a day or more rounded up to a whole day and
less than half a day rounded down. `(2·annual·months + 12) / 24` is `annual·months/12 + 1/2`,
rounded down. -/
def proRataDays (annual months : Nat) : Nat := (2 * annual * months + 12) / 24

/-- 162(1): one part of the leave lasts at least two weeks. -/
def minLongestPartDays (daysPerWeek : Nat) : Nat := weeksToDays 2 daysPerWeek

/-- 162(3): the worker uses at least two weeks by the end of the current calendar year. -/
def minUsedByYearEndDays (daysPerWeek : Nat) : Nat := weeksToDays 2 daysPerWeek

/-- 165: paid absence for personal circumstances, in total up to seven working days in a calendar
year. A bound on the worker's right, not a limit the employer must respect. -/
def maxPaidAbsenceDays : Nat := 7

/-- 165, trailing text: for each listed event, paid absence of at least one working day. -/
def minPaidAbsencePerEvent : Nat := 1

/-! ## Figure checks -/

example : minLeaveDays 5 false 0 = 20 := by decide
example : minLeaveDays 5 true 2 = 25 := by decide
example : minLeaveDays 6 false 0 = 24 := by decide
example : minLeaveDays 5 true 0 = 23 := by decide
example : minLeaveDays 5 false 3 = 23 := by decide

example : proRataDays 20 12 = 20 := by decide
example : proRataDays 20 6 = 10 := by decide
example : proRataDays 20 1 = 2 := by decide   -- 1.67 rounds up
example : proRataDays 22 3 = 6 := by decide   -- 5.5 rounds up
example : proRataDays 20 7 = 12 := by decide  -- 11.67 rounds up
example : proRataDays 25 5 = 10 := by decide  -- 10.42 rounds down

example : minLongestPartDays 5 = 10 := by decide
example : minUsedByYearEndDays 5 = 10 := by decide

/-- For a 5-day week, the 162(1) part fits inside the 159(2) floor. -/
example : minLongestPartDays 5 ≤ minLeaveDays 5 false 0 := by decide

/-- Noted for the fault reading (inventory, 162(1)): a proportional entitlement under 161(1) can be
shorter than the two-week part of 162(1); three months of a 20-day leave give 5 days, under 10. -/
example : proRataDays 20 3 = 5 ∧ proRataDays 20 3 < minLongestPartDays 5 := by decide

/-- Noted for the fault reading (ruling T5-165): eight qualifying events in one year, at one day
each, need 8 days, more than the seven-day total of 165. -/
example : 8 * minPaidAbsencePerEvent = 8 ∧ maxPaidAbsenceDays < 8 * minPaidAbsencePerEvent := by decide

/-! ## Quotes

`(id, site, verbatim quote)`, one row per function, constant and definition used. -/

def leaveQuotes : List (String × String × String) := [
  ("leave.159-2.fourWeeks", "159(2)",
   "Letni dopust v posameznem koledarskem letu ne sme biti krajši kot štiri tedne, ne glede na to, ali dela delavec polni delovni čas ali krajši delovni čas od polnega."),
  ("leave.159-2.weeksToDays", "159(2)",
   "Minimalno število dni letnega dopusta delavca je odvisno od razporeditve delovnih dni v tednu za posameznega delavca."),
  ("leave.160-4.workingDays", "160(4)", "Letni dopust se določa in izrablja v delovnih dneh."),
  ("leave.160-5.dayCounts", "160(5)",
   "Kot dan letnega dopusta se šteje vsak delovni dan, ki je po razporeditvi delovnega časa pri delodajalcu za posameznega delavca določen kot delovni dan."),
  ("leave.159-3.category", "159(3)",
   "Starejši delavec, invalid, delavec z najmanj 60-odstotno telesno okvaro in delavec, ki neguje in varuje otroka, ki potrebuje posebno nego in varstvo v skladu s predpisi, ki urejajo družinske prejemke"),
  ("leave.159-3.plus3", "159(3)", "ima pravico do najmanj treh dodatnih dni letnega dopusta"),
  ("leave.159-4.perChild", "159(4)",
   "Delavec ima pravico do enega dodatnega dneva letnega dopusta za vsakega otroka, ki še ni dopolnil 15 let starosti."),
  ("leave.161-1.proRata", "161(1)",
   "Delavec, ki sklene delovno razmerje ali mu preneha delovno razmerje med koledarskim letom in ima v posameznem koledarskem letu obdobje zaposlitve krajše od enega leta, ima pravico do 1/12 letnega dopusta za vsak mesec zaposlitve"),
  ("leave.161-3.rounding", "161(3)",
   "Pri izračunavanju sorazmernega dela letnega dopusta se najmanj polovica dneva zaokroži na cel dan letnega dopusta."),
  ("leave.162-1.longestPart", "162(1)",
   "Letni dopust je mogoče izrabiti v več delih, s tem, da mora en del trajati najmanj dva tedna."),
  ("leave.162-3.usedByYearEnd", "162(3)",
   "delavec pa je dolžan do konca tekočega koledarskega leta izrabiti najmanj dva tedna"),
  ("leave.165.maxPaidAbsence", "165",
   "Delavec ima pravico do plačane odsotnosti z dela do skupaj največ sedem delovnih dni v posameznem koledarskem letu zaradi osebnih okoliščin."),
  ("leave.165.eachEvent", "165", "Za vsak posamezni primer"),
  ("leave.165.perEvent", "165",
   "ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan")
]

end SlLaw.ZDR1.Leave
