import SlLaw.Rules.ZDR1.Art94

/-!
# Employment contract: a closed schema and its checks (milestone M3)

A contract is translated into `EmploymentContract`: for each field, the list of statements the
contract makes about it, each with its clause id and the verbatim words it rests on. An empty
list means the contract does not say it; the value is never guessed. Two statements with
different values are an internal contradiction.

The checks compare the contract with ZDR-1 Art. 94 (`SlLaw.ZDR1.Art94.minNotice`) and with
itself. A check that needs a field the contract does not state is `notStated`, not passed.
Years of service are those stated for the day of signing; the Art. 94 minimum only grows with
service, so a notice below it at signing stays below it, while one above it may later fall
short. The sectoral collective agreement (94(3) trailing 2) is an explicit parameter.

Results are checks to review, not legal advice.
-/

namespace SlLaw.Contract

open SlLaw.ZDR1.Art94

structure Date where
  year : Nat
  month : Nat
  day : Nat
  deriving DecidableEq, Repr

/-- A value the contract states, with its clause and the verbatim words. -/
structure Stated (α : Type) where
  clause : String
  quote : String
  value : α
  deriving Repr

/-- Completed years of service with the employer, legal predecessors included (94(5)), and
whether service exceeds them (as `years`/`over` in `minNotice`). -/
structure Service where
  years : Nat
  over : Bool
  deriving DecidableEq, Repr

structure EmploymentContract where
  /-- Notice period in days for regular termination by the employee. -/
  employeeNotice : List (Stated Nat)
  /-- Notice period in days for regular termination by the employer for a business reason or
  incapacity. -/
  employerNotice : List (Stated Nat)
  /-- Service with the employer on the day of signing. -/
  service : List (Stated Service)
  /-- Probation in months. -/
  probationMonths : List (Stated Nat)
  /-- Day of the month on which pay is due. -/
  payDay : List (Stated Nat)
  startDate : List (Stated Date)
  deriving Repr

inductive Check
  | employeeNoticeMin      -- 94(2)
  | employeeNoticeCap      -- 94(2) trailing
  | employerNoticeMin      -- 94(3)
  | payDayValid
  | startDateValid
  | consistentEmployeeNotice
  | consistentEmployerNotice
  | consistentService
  | consistentProbation
  | consistentPayDay
  | consistentStartDate
  deriving DecidableEq, Repr

inductive Outcome
  | pass
  | fail
  | notStated
  deriving DecidableEq, Repr

def isLeap (y : Nat) : Bool := (y % 4 == 0 && y % 100 != 0) || y % 400 == 0

def daysInMonth (y m : Nat) : Nat :=
  match m with
  | 2 => if isLeap y then 29 else 28
  | 4 | 6 | 9 | 11 => 30
  | _ => 31

def Date.valid (d : Date) : Bool :=
  1 ≤ d.month && d.month ≤ 12 && 1 ≤ d.day && d.day ≤ daysInMonth d.year d.month

/-- `pass` if every statement satisfies `p`, `fail` if one does not, `notStated` if none. -/
def allOf {α : Type} (xs : List (Stated α)) (p : α → Bool) : Outcome :=
  if xs.isEmpty then .notStated else if xs.all (fun s => p s.value) then .pass else .fail

/-- All statements give the same value (vacuous with fewer than two). -/
def consistent {α : Type} [DecidableEq α] (xs : List (Stated α)) : Outcome :=
  match xs with
  | [] => .notStated
  | s :: rest => if rest.all (fun t => decide (t.value = s.value)) then .pass else .fail

/-- A check that needs the years of service: `notStated` if the contract does not give them
or gives contradictory ones. -/
def withService (c : EmploymentContract) (xs : List (Stated Nat)) (p : Service → Nat → Bool) :
    Outcome :=
  match c.service with
  | [s] => allOf xs (p s.value)
  | s :: rest =>
    if rest.all (fun t => decide (t.value = s.value)) then allOf xs (p s.value) else .notStated
  | [] => .notStated

def outcomes (c : EmploymentContract) (sectoral : Option Nat := none) : List (Check × Outcome) := [
  (.employeeNoticeMin, withService c c.employeeNotice
    (fun s v => decide (minNotice .byEmployee s.years s.over ≤ v))),
  (.employeeNoticeCap, allOf c.employeeNotice (fun v => decide (v ≤ maxAgreedByEmployee))),
  (.employerNoticeMin, withService c c.employerNotice
    (fun s v => decide (minNotice .businessOrIncapacity s.years s.over sectoral ≤ v))),
  (.payDayValid, allOf c.payDay (fun d => decide (1 ≤ d ∧ d ≤ 31))),
  (.startDateValid, allOf c.startDate Date.valid),
  (.consistentEmployeeNotice, consistent c.employeeNotice),
  (.consistentEmployerNotice, consistent c.employerNotice),
  (.consistentService, consistent c.service),
  (.consistentProbation, consistent c.probationMonths),
  (.consistentPayDay, consistent c.payDay),
  (.consistentStartDate, consistent c.startDate)
]

def failed (c : EmploymentContract) (sectoral : Option Nat := none) : List Check :=
  (outcomes c sectoral).filterMap (fun p => if p.2 = .fail then some p.1 else none)

def notStated (c : EmploymentContract) (sectoral : Option Nat := none) : List Check :=
  (outcomes c sectoral).filterMap (fun p => if p.2 = .notStated then some p.1 else none)

example : Date.valid ⟨2028, 2, 29⟩ = true := by decide
example : Date.valid ⟨2027, 2, 29⟩ = false := by decide
example : Date.valid ⟨2027, 6, 31⟩ = false := by decide

end SlLaw.Contract
