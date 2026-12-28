import SlLaw.Contract.Duration

/-!
# Employment contract: a closed schema

A contract is translated into `EmploymentContract`: for each field, the list of statements the
contract makes about it, each with its clause id and the verbatim words it rests on. An empty list
means the contract does not say it; the value is never guessed. Two statements with different values
are an internal contradiction.

A statement is a `Term`: a value, a reference to a law, collective agreement or general act that
gives no value ("v skladu z ZDR-1"), or `other`, for words that say something this schema cannot
hold. `other` is never compared with anything: a check that needs it answers `depends`.

The applicable collective agreement is a separate, explicit input (`Agreement`), because ZDR-1 9(3)
lets it change some of the figures. "Not stated" is a state of its own.
-/

namespace SlLaw.Contract

structure Date where
  year : Nat
  month : Nat
  day : Nat
  deriving DecidableEq, Repr

/-- What the contract states, with its clause and the verbatim words. -/
structure Stated (α : Type) where
  clause : String
  quote : String
  value : α
  deriving Repr

inductive Term (α : Type) where
  | is (a : α)
  /-- Refers to a law, collective agreement or general act without giving the value. -/
  | byReference
  /-- Says something the schema cannot hold; a person has to read it. -/
  | other
  deriving DecidableEq, Repr

abbrev Statements (α : Type) := List (Stated (Term α))

/-- Completed years of service with the employer, legal predecessors included (94(5)), and
whether service exceeds them (as `years`/`over` in `Art94.minNotice`). -/
structure Service where
  years : Nat
  over : Bool
  deriving DecidableEq, Repr

inductive ContractTerm
  | indefinite | fixed
  deriving DecidableEq, Repr

inductive WorkType
  | fullTime | partTime
  deriving DecidableEq, Repr

/-- Annual leave for a full calendar year. `extrasOnTop`: the contract says that further days, such as
those of 159(3) and 159(4), are added to the number. -/
structure Leave where
  amount : Duration
  extrasOnTop : Bool
  deriving DecidableEq, Repr

inductive PayDay
  /-- Paid by this day of the month. `monthsAfter`: 0 in the month the pay is for, 1 in the next month;
  `none` if the contract does not say for which month. -/
  | dayOfMonth (day : Nat) (monthsAfter : Option Nat)
  /-- Paid within this time after the end of the pay period. -/
  | afterPeriod (d : Duration)
  deriving DecidableEq, Repr

structure EmploymentContract where
  /-- Notice for regular termination by the employee (94(2)). -/
  employeeNotice : Statements Duration := []
  /-- Notice for regular termination by the employer for a business reason or incapacity (94(3)). -/
  employerNotice : Statements Duration := []
  /-- Notice for termination because of an unsuccessful probation (94(1)). -/
  probationNotice : Statements Duration := []
  /-- Notice for termination by the employer for a fault reason (94(4)). -/
  faultNotice : Statements Duration := []
  /-- Service with the employer on the day of signing. -/
  service : Statements Service := []
  probation : Statements Duration := []
  term : Statements ContractTerm := []
  workType : Statements WorkType := []
  /-- Regular weekly working time, in minutes. -/
  weeklyMinutes : Statements Nat := []
  workDaysPerWeek : Statements Nat := []
  /-- Agreed overtime: most hours in a week, a month, a year. -/
  overtimeWeek : Statements Nat := []
  overtimeMonth : Statements Nat := []
  overtimeYear : Statements Nat := []
  leave : Statements Leave := []
  /-- Whether the worker is in a category of 159(3), if the contract says so. -/
  leaveCategory : Statements Bool := []
  /-- Children under 15 (159(4)), if the contract says so. -/
  childrenUnder15 : Statements Nat := []
  payPeriod : Statements Duration := []
  payDay : Statements PayDay := []
  startDate : Statements Date := []
  -- Contents of 31(1) with no field above. `is ()` means that the contract states them.
  parties : Statements Unit := []
  jobTitle : Statements Unit := []
  jobDescription : Statements Unit := []
  workplace : Statements Unit := []
  fixedTermReason : Statements Unit := []
  fixedTermLeaveUse : Statements Unit := []
  workSchedule : Statements Unit := []
  basicPay : Statements Unit := []
  supplements : Statements Unit := []
  payMethod : Statements Unit := []
  training : Statements Unit := []
  collectiveAgreements : Statements Unit := []
  deriving Repr

/-! ## The collective agreement -/

/-- What is known about one figure in the applicable collective agreement. -/
inductive AgreementTerm
  /-- Nobody has said what the agreement sets. -/
  | unknown
  /-- The agreement sets nothing here, so the statute applies. -/
  | silent
  | sets (value : Nat)
  deriving DecidableEq, Repr

inductive AgreementLevel
  | sector | otherLevel | unknown
  deriving DecidableEq, Repr

/-- The figures of the agreement for this worker. Notice periods in days, for this worker's length of
service; full time in minutes a week; overtime in hours; leave in working days. -/
structure AgreementTerms where
  level : AgreementLevel := .unknown
  employeeNotice : AgreementTerm := .unknown
  employerNotice : AgreementTerm := .unknown
  probationNotice : AgreementTerm := .unknown
  faultNotice : AgreementTerm := .unknown
  weeklyMinutes : AgreementTerm := .unknown
  overtimeWeek : AgreementTerm := .unknown
  overtimeMonth : AgreementTerm := .unknown
  overtimeYear : AgreementTerm := .unknown
  leave : AgreementTerm := .unknown
  deriving DecidableEq, Repr

inductive Agreement
  /-- Neither the contract nor the person running the check says whether one applies. -/
  | notStated
  /-- Stated that none applies. -/
  | noneApplies
  | applies (terms : AgreementTerms)
  deriving DecidableEq, Repr

/-- What the agreement says on one figure. Not knowing whether one applies is not knowing the figure. -/
def Agreement.get (a : Agreement) (f : AgreementTerms → AgreementTerm) : AgreementTerm :=
  match a with
  | .notStated => .unknown
  | .noneApplies => .silent
  | .applies t => f t

def Agreement.level : Agreement → AgreementLevel
  | .applies t => t.level
  | _ => .unknown

/-! ## Dates -/

def isLeap (y : Nat) : Bool := (y % 4 == 0 && y % 100 != 0) || y % 400 == 0

def daysInMonth (y m : Nat) : Nat := monthLength (isLeap y) (m + 11)

def Date.valid (d : Date) : Bool :=
  1 ≤ d.month && d.month ≤ 12 && 1 ≤ d.day && d.day ≤ daysInMonth d.year d.month

example : Date.valid ⟨2028, 2, 29⟩ = true := by decide
example : Date.valid ⟨2027, 2, 29⟩ = false := by decide
example : Date.valid ⟨2027, 6, 31⟩ = false := by decide
example : Date.valid ⟨2027, 12, 31⟩ = true := by decide
example : Date.valid ⟨2027, 13, 1⟩ = false := by decide

end SlLaw.Contract
