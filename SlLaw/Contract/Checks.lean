import SlLaw.Contract.Schema
import SlLaw.Rules.ZDR1.Art94
import SlLaw.Rules.ZDR1.ContractTerms
import SlLaw.Rules.ZDR1.Leave
import SlLaw.Rules.ZDR1.WorkingTime

/-!
# The checks on an employment contract

Each check compares what the contract states with a rule of ZDR-1, or with the contract itself. The
figures come from `SlLaw/Rules/ZDR1/`, which is a reading of the statute; a result is a check to
review, not legal advice.

Choices made on the careful side:

* **Collective agreement.** Where 9(3) lets an agreement change a figure (94, 144) and nobody has said
  what the agreement sets, a term beyond the statutory figure is `failsUnless`, not `fails`.
* **Months** are never turned into a number of days (`Duration.lean`).
* **The two-day increase** of 94(3) has two readings (`minNotice`, `minNoticeAllYears`). A period
  between the two figures is `depends`.
* **Shorter notice for the employee.** Whether a contract may set less than 94(2) in the worker's
  favour (9(2)) is open: the two readings of the statute differ. Such a term is `failsUnless`.
* **Overtime set by an agreement above 144** is `depends`: the two readings differ there too.
* **Weekly rest (156)** is not checked. `WorkingTime.lean` keeps a strict floor per week, while 156(3)
  takes a 14-day average, so the floor would flag lawful contracts.
-/

namespace SlLaw.Contract

open SlLaw.ZDR1 SlLaw.ZDR1.Art94 SlLaw.ZDR1.ContractTerms

/-- The contents 31(1) requires. Indent 14 ("druge pravice in obveznosti") is open and left out. -/
inductive Item
  | parties | startDate | jobTitle | jobDescription | workplace | term
  | fixedTermReason | fixedTermLeaveUse | workType | hours | workSchedule | basicPay
  | supplements | payPeriod | payDay | payMethod | leave | notice | training | collectiveAgreements
  deriving DecidableEq, Repr

/-- The indent of 31(1) an item comes from. -/
def Item.indent : Item → Nat
  | .parties => 1
  | .startDate => 2
  | .jobTitle | .jobDescription => 3
  | .workplace => 4
  | .term | .fixedTermReason | .fixedTermLeaveUse => 5
  | .workType => 6
  | .hours | .workSchedule => 7
  | .basicPay => 8
  | .supplements | .payPeriod | .payDay | .payMethod => 9
  | .leave => 10
  | .notice => 11
  | .training => 12
  | .collectiveAgreements => 13

/-- The fields whose statements are compared with each other. -/
inductive Field
  | employeeNotice | employerNotice | probationNotice | faultNotice | service | probation | term
  | workType | weeklyMinutes | workDaysPerWeek | overtimeWeek | overtimeMonth | overtimeYear | leave
  | leaveCategory | childrenUnder15 | payPeriod | payDay | startDate
  deriving DecidableEq, Repr

inductive Check
  | employeeNoticeFloor  -- 94(2), for any length of service
  | employeeNoticeMin    -- 94(2), for the stated service
  | employeeNoticeCap    -- 94(2), trailing sentence
  | employerNoticeFloor  -- 94(3), for any length of service
  | employerNoticeMin    -- 94(3), for the stated service
  | probationNoticeMin   -- 94(1)
  | faultNoticeMin       -- 94(4)
  | probationMax         -- 125(2)
  | weeklyHoursMax       -- 143(1)
  | fullTimeHours        -- 143(2)-(4)
  | overtimeWeekMax      -- 144(3)
  | overtimeMonthMax     -- 144(3)
  | overtimeYearMax      -- 144(3), 144(4)
  | leaveMin             -- 159(2)
  | leaveExtra           -- 159(3), 159(4)
  | payPeriodMax         -- 134(1)
  | payDelayMax          -- 134(2)
  | payDayValid
  | startDateValid
  | contents (i : Item)  -- 31
  | consistent (f : Field)
  deriving DecidableEq, Repr

inductive Outcome
  | pass
  /-- The contract refers to the law, an agreement or a general act; there is no figure to compare. -/
  | byReference
  /-- The contract does not state what the check needs. -/
  | notStated
  /-- Stated, but the answer turns on a date, a fact or a reading that is not settled. -/
  | depends
  /-- Beyond the statutory figure; a collective agreement, or an open reading, could still allow it. -/
  | failsUnless
  | fails
  deriving DecidableEq, Repr

def Outcome.rank : Outcome → Nat
  | .pass => 0 | .byReference => 1 | .notStated => 2 | .depends => 3 | .failsUnless => 4 | .fails => 5

/-- The more serious of two outcomes. -/
def Outcome.worse (a b : Outcome) : Outcome := if a.rank < b.rank then b else a

def Outcome.ofTri : Tri → Outcome
  | .yes => .pass
  | .no => .fails
  | .maybe => .depends

/-- The outcome over all statements: the worst one, or `notStated` if there are none. -/
def judge {α : Type} (xs : Statements α) (p : α → Outcome) : Outcome :=
  let one := fun (s : Stated (Term α)) => match s.value with
    | .is a => p a
    | .byReference => .byReference
    | .other => .depends
  match xs with
  | [] => .notStated
  | s :: rest => rest.foldl (fun o t => o.worse (one t)) (one s)

/-- The value, if the contract states one and every statement gives the same. -/
def agreedValue {α : Type} [DecidableEq α] (xs : Statements α) : Option α :=
  match xs with
  | [] => none
  | s :: rest => match s.value with
    | .is a => if rest.all (fun t => decide (t.value = .is a)) then some a else none
    | _ => none

/-! ## Notice (94) -/

/-- A minimum that a collective agreement may change (9(3)). `stat`: does the term meet the statute?
`meets v`: does it meet the figure `v` of the agreement? An agreement's lower figure takes the place of
the statute; a term that meets the statute but not the agreement's higher figure is `depends`. -/
def minimum (ca : AgreementTerm) (stat : Tri) (meets : Nat → Tri) : Outcome :=
  match ca with
  | .silent => .ofTri stat
  | .unknown => match stat with
    | .yes => .pass
    | .no => .failsUnless
    | .maybe => .depends
  | .sets v => match meets v, stat with
    | .yes, _ => .pass
    | .no, .no => .fails
    | _, _ => .depends

/-- Notice by the employee: a shorter period may favour the worker (9(2)), which is open, so a
definite failure becomes `failsUnless`. -/
def openForEmployee : Outcome → Outcome
  | .fails => .failsUnless
  | o => o

def statutoryFloor : Reason → Nat
  | .probation => 7
  | _ => 15

def employeeFloor (a : Agreement) (d : Duration) : Outcome :=
  openForEmployee (minimum (a.get (·.employeeNotice)) (d.atLeast (statutoryFloor .byEmployee)) d.atLeast)

def employeeMin (a : Agreement) (s : Service) (d : Duration) : Outcome :=
  openForEmployee (minimum (a.get (·.employeeNotice)) (d.atLeast (minNotice .byEmployee s.years s.over)) d.atLeast)

/-- 94(2), trailing sentence: at most 60 days. It names collective agreements, but 9(3) lists 94 without
limits, so an agreement that sets more is an open point. -/
def employeeCap (a : Agreement) (d : Duration) : Outcome :=
  match d.atMost maxAgreedByEmployee with
  | .yes => .pass
  | .maybe => .depends
  | .no => match a.get (·.employeeNotice) with
    | .unknown => .failsUnless
    | .silent => .fails
    | .sets v => if d.atMost v = .no then .fails else .depends

def employerFloor (a : Agreement) (d : Duration) : Outcome :=
  minimum (a.get (·.employerNotice)) (d.atLeast (statutoryFloor .businessOrIncapacity)) d.atLeast

/-- Does `d` meet 94(3) under both readings of the two-day increase? -/
def meets94_3 (s : Service) (sectoral : Option Nat) (d : Duration) : Tri :=
  match d.atLeast (minNotice .businessOrIncapacity s.years s.over sectoral),
        d.atLeast (minNoticeAllYears .businessOrIncapacity s.years s.over sectoral) with
  | .yes, .yes => .yes
  | .no, _ => .no
  | _, _ => .maybe

def Service.over25 (s : Service) : Bool := decide (s.years > 25) || (s.years == 25 && s.over)

/-- 94(3). Over 25 years only a sector-level agreement replaces the 80 days, and not below 60; whether
9(3) lets an agreement of another level do so is open. -/
def employerMin (a : Agreement) (s : Service) (d : Duration) : Outcome :=
  match a.get (·.employerNotice), s.over25 with
  | .sets v, true =>
    if a.level = .sector then .ofTri (meets94_3 s (some v) d)
    else match d.atLeast v, meets94_3 s none d with
      | .yes, .yes => .pass
      | .no, .no => .fails
      | _, _ => .depends
  | ca, _ => minimum ca (meets94_3 s none d) d.atLeast

def withService (c : EmploymentContract) (xs : Statements Duration) (p : Service → Duration → Outcome) :
    Outcome :=
  match agreedValue c.service with
  | some s => judge xs (p s)
  | none => .notStated

/-- The first length of service at which a flat employer notice may be shorter than 94(3), under the
reading `alt` (every completed year counts) or the main one, with no collective agreement. -/
def employerShortFrom (alt : Bool) (d : Duration) : Option Service :=
  ((List.range 27).flatMap (fun y => [Service.mk y false, Service.mk y true])).find? (fun s =>
    let m := if alt then minNoticeAllYears .businessOrIncapacity s.years s.over
             else minNotice .businessOrIncapacity s.years s.over
    decide (d.lo < m))

/-! ## Probation, working time -/

/-- 125(2). The six months are a hard limit (125 is not in 9(3)); a fixed term also needs a proportionate
length, which is an open standard. -/
def probationMaxOf (term : Option ContractTerm) (d : Duration) : Outcome :=
  match d.atMostMonths maxProbationMonths, term with
  | .yes, some .fixed => .depends
  | t, _ => .ofTri t

/-- The number in a working-time rule of `WorkingTime.lean`. -/
def ruleLimit (r : Logic.GRule (Nat × Logic.Limit)) : Nat :=
  match r.out.2 with
  | .atMost n => n
  | .atLeast n => n

def maxFullTimeMinutes : Nat := 60 * ruleLimit WorkingTime.r143_1

/-- 143(1). A collective agreement cannot raise it: 143 is not in 9(3). -/
def weeklyHoursMaxOf (m : Nat) : Outcome := .ofTri (.ofBool (decide (m ≤ maxFullTimeMinutes)))

/-- 143(2)-(4): full time is 40 hours unless a law or collective agreement sets a shorter one, at least
36 hours (less only on posts with higher risks, 143(3)). -/
def fullTimeHoursOf (ca : AgreementTerm) (m : Nat) : Outcome :=
  if maxFullTimeMinutes < m then .fails
  else match ca with
    | .sets v => if m = v ∧ 60 * minAgreedFullTimeHours ≤ v then .pass else .depends
    | _ => if m = 60 * ruleLimit WorkingTime.r143_4 then .pass else .depends

/-- An overtime ceiling. The statute's own answer is `stat`; an agreement above it is an open point. -/
def overtimeMax (ca : AgreementTerm) (stat : Tri) (h : Nat) : Outcome :=
  match ca with
  | .silent => .ofTri stat
  | .unknown => match stat with
    | .yes => .pass
    | .no => .failsUnless
    | .maybe => .depends
  | .sets v => match decide (h ≤ v), stat with
    | true, .yes => .pass
    | false, .no => .fails
    | _, _ => .depends

/-- 144(3) and 144(4): up to 170 hours a year; up to 230 with the worker's written consent each time. -/
def yearlyOvertime (h : Nat) : Tri :=
  if h ≤ ruleLimit WorkingTime.r144_3_year then .yes
  else if h ≤ ruleLimit WorkingTime.r144_4_year then .maybe else .no

/-! ## Annual leave (159, 160) -/

/-- The amount in working days. A number of days is a number of working days (160(4)). -/
def leaveDays (perWeek : Option Nat) (d : Duration) : Option Nat :=
  match d.unit, perWeek with
  | .days, _ | .workDays, _ => some d.count
  | .weeks, some k => some (Leave.weeksToDays d.count k)
  | _, _ => none

/-- 159(2): four weeks. Without the number of working days a week, days are compared only where every
schedule from 1 to 7 days gives the same answer. -/
def leaveMinOf (ca : AgreementTerm) (perWeek : Option Nat) (l : Leave) : Outcome :=
  let base := fun k => Leave.minLeaveDays k false 0
  let stat : Outcome := match l.amount.unit, perWeek with
    | .weeks, _ => .ofTri (.ofBool (decide (Leave.minLeaveDays 1 false 0 ≤ l.amount.count)))
    | .days, some k | .workDays, some k => .ofTri (.ofBool (decide (base k ≤ l.amount.count)))
    | .days, none | .workDays, none =>
      if base 7 ≤ l.amount.count then .pass
      else if l.amount.count < base 1 then .fails else .notStated
    | _, _ => .depends
  match stat, ca, leaveDays perWeek l.amount with
  | .pass, .sets v, some n => if v ≤ n then .pass else .depends
  | .pass, .sets _, none => .depends
  | o, _, _ => o

/-- 159(3) and 159(4), from the facts the contract states. A shortfall on the facts stated is firm,
because further facts only raise the minimum; a pass needs both facts. -/
def leaveExtraOf (perWeek : Option Nat) (category : Option Bool) (children : Option Nat) (l : Leave) :
    Outcome :=
  if l.extrasOnTop then .byReference
  else match category, children, perWeek with
    | none, none, _ => .notStated
    | _, _, none => .notStated
    | cat, ch, some k => match leaveDays (some k) l.amount with
      | none => .depends
      | some n =>
        if n < Leave.minLeaveDays k (cat.getD false) (ch.getD 0) then .fails
        else if cat.isSome && ch.isSome then .pass else .notStated

/-! ## Pay (134) -/

/-- 134(2). A day of the month is a number of days after the end of the pay period only when the period is
the calendar month; with another stated period the answer is `depends`. -/
def payDelayOf (period : Option Duration) (p : PayDay) : Outcome :=
  match p with
  | .afterPeriod d => .ofTri (d.atMost maxPayDelayDays)
  | .dayOfMonth _ none => .depends
  | .dayOfMonth day (some k) =>
    if (match period with | some d => decide (d.months? = some 1) | none => true) then
      match k with
      | 0 => .pass
      | 1 => .ofTri (.ofBool (decide (day ≤ maxPayDelayDays)))
      | _ => .fails
    else .depends

def payDayValidOf : PayDay → Outcome
  | .dayOfMonth d _ => .ofTri (.ofBool (decide (1 ≤ d ∧ d ≤ 31)))
  | .afterPeriod _ => .pass

/-! ## Contents (31) -/

def Item.mayBeReference (i : Item) : Bool := referenceIndents.contains i.indent

/-- Whether the contract states an item. A reference counts where 31(2) allows one; elsewhere it is
`depends`. -/
def presence {α : Type} (i : Item) (xs : Statements α) : Outcome :=
  match xs with
  | [] => .notStated
  | _ =>
    if xs.any (fun s => match s.value with | .byReference => false | _ => true) then .pass
    else if i.mayBeReference then .byReference else .depends

def contentsOf (c : EmploymentContract) (i : Item) : Outcome :=
  match i with
  | .parties => presence i c.parties
  | .startDate => presence i c.startDate
  | .jobTitle => presence i c.jobTitle
  | .jobDescription => presence i c.jobDescription
  | .workplace => presence i c.workplace
  | .term => presence i c.term
  | .fixedTermReason => presence i c.fixedTermReason
  | .fixedTermLeaveUse => presence i c.fixedTermLeaveUse
  | .workType => presence i c.workType
  | .hours => presence i c.weeklyMinutes
  | .workSchedule => presence i c.workSchedule
  | .basicPay => presence i c.basicPay
  | .supplements => presence i c.supplements
  | .payPeriod => presence i c.payPeriod
  | .payDay => presence i c.payDay
  | .payMethod => presence i c.payMethod
  | .leave => presence i c.leave
  | .notice => (presence i c.employeeNotice).worse (presence i c.employerNotice)
  | .training => presence i c.training
  | .collectiveAgreements => presence i c.collectiveAgreements

/-- The items to look for: the two that concern a fixed term only if the contract states one. -/
def itemsFor (c : EmploymentContract) : List Item :=
  [.parties, .startDate, .jobTitle, .jobDescription, .workplace, .term]
  ++ (if agreedValue c.term = some .fixed then [.fixedTermReason, .fixedTermLeaveUse] else [])
  ++ [.workType, .hours, .workSchedule, .basicPay, .supplements, .payPeriod, .payDay, .payMethod,
      .leave, .notice, .training, .collectiveAgreements]

/-! ## Contradictions -/

def eqTri {α : Type} [DecidableEq α] (a b : α) : Tri := .ofBool (decide (a = b))

def Leave.same (a b : Leave) : Tri :=
  if a = b then .yes
  else if a.extrasOnTop = b.extrasOnTop ∧ a.amount.unit = b.amount.unit then .no else .maybe

def PayDay.same (a b : PayDay) : Tri :=
  if a = b then .yes
  else match a, b with
    | .dayOfMonth d m, .dayOfMonth e n => if d ≠ e then .no else if m.isSome && n.isSome then .no else .maybe
    | .afterPeriod d, .afterPeriod e => d.same e
    | _, _ => .maybe

def Term.same {α : Type} (eq : α → α → Tri) : Term α → Term α → Tri
  | .is a, .is b => eq a b
  | .byReference, .byReference => .yes
  | _, _ => .maybe

/-- Every pair of statements compared: `fails` if two differ, `depends` if two cannot be compared.
No row for a field with fewer than two statements, which cannot contradict itself. -/
def consistency {α : Type} (f : Field) (eq : α → α → Tri) (xs : Statements α) : List (Check × Outcome) :=
  if xs.length < 2 then []
  else
    let pairs := xs.flatMap (fun s => xs.map (fun t => Term.same eq s.value t.value))
    [(.consistent f, if pairs.contains .no then .fails else if pairs.contains .maybe then .depends else .pass)]

instance : BEq Tri := ⟨fun a b => decide (a = b)⟩

/-! ## All checks -/

def outcomes (c : EmploymentContract) (a : Agreement) : List (Check × Outcome) :=
  let perWeek := agreedValue c.workDaysPerWeek
  let ot := fun (f : AgreementTerms → AgreementTerm) (xs : Statements Nat) (stat : Nat → Tri) =>
    judge xs (fun h => overtimeMax (a.get f) (stat h) h)
  [ (.employeeNoticeFloor, judge c.employeeNotice (employeeFloor a)),
    (.employeeNoticeMin, withService c c.employeeNotice (employeeMin a)),
    (.employeeNoticeCap, judge c.employeeNotice (employeeCap a)),
    (.employerNoticeFloor, judge c.employerNotice (employerFloor a)),
    (.employerNoticeMin, withService c c.employerNotice (employerMin a)),
    (.probationNoticeMin, judge c.probationNotice (fun d =>
      minimum (a.get (·.probationNotice)) (d.atLeast (minNotice .probation 0 false)) d.atLeast)),
    (.faultNoticeMin, judge c.faultNotice (fun d =>
      minimum (a.get (·.faultNotice)) (d.atLeast (minNotice .fault 0 false)) d.atLeast)),
    (.probationMax, judge c.probation (probationMaxOf (agreedValue c.term))),
    (.weeklyHoursMax, judge c.weeklyMinutes weeklyHoursMaxOf) ]
  ++ (if agreedValue c.workType = some .fullTime then
        [(.fullTimeHours, judge c.weeklyMinutes (fullTimeHoursOf (a.get (·.weeklyMinutes))))] else [])
  ++ [ (.overtimeWeekMax, ot (·.overtimeWeek) c.overtimeWeek
          (fun h => .ofBool (decide (h ≤ ruleLimit WorkingTime.r144_3_week)))),
    (.overtimeMonthMax, ot (·.overtimeMonth) c.overtimeMonth
          (fun h => .ofBool (decide (h ≤ ruleLimit WorkingTime.r144_3_month)))),
    (.overtimeYearMax, ot (·.overtimeYear) c.overtimeYear yearlyOvertime),
    (.leaveMin, judge c.leave (leaveMinOf (a.get (·.leave)) perWeek)),
    (.leaveExtra, judge c.leave
      (leaveExtraOf perWeek (agreedValue c.leaveCategory) (agreedValue c.childrenUnder15))),
    (.payPeriodMax, judge c.payPeriod (fun d => .ofTri (d.atMostMonths maxPayPeriodMonths))),
    (.payDelayMax, judge c.payDay (payDelayOf (agreedValue c.payPeriod))),
    (.payDayValid, judge c.payDay payDayValidOf),
    (.startDateValid, judge c.startDate (fun d => .ofTri (.ofBool d.valid))) ]
  ++ (itemsFor c).map (fun i => (.contents i, contentsOf c i))
  ++ consistency .employeeNotice Duration.same c.employeeNotice
  ++ consistency .employerNotice Duration.same c.employerNotice
  ++ consistency .probationNotice Duration.same c.probationNotice
  ++ consistency .faultNotice Duration.same c.faultNotice
  ++ consistency .service eqTri c.service
  ++ consistency .probation Duration.same c.probation
  ++ consistency .term eqTri c.term
  ++ consistency .workType eqTri c.workType
  ++ consistency .weeklyMinutes eqTri c.weeklyMinutes
  ++ consistency .workDaysPerWeek eqTri c.workDaysPerWeek
  ++ consistency .overtimeWeek eqTri c.overtimeWeek
  ++ consistency .overtimeMonth eqTri c.overtimeMonth
  ++ consistency .overtimeYear eqTri c.overtimeYear
  ++ consistency .leave Leave.same c.leave
  ++ consistency .leaveCategory eqTri c.leaveCategory
  ++ consistency .childrenUnder15 eqTri c.childrenUnder15
  ++ consistency .payPeriod Duration.same c.payPeriod
  ++ consistency .payDay PayDay.same c.payDay
  ++ consistency .startDate eqTri c.startDate

/-- The checks with outcome `o`. -/
def withOutcome (o : Outcome) (c : EmploymentContract) (a : Agreement) : List Check :=
  (outcomes c a).filterMap (fun p => if p.2 = o then some p.1 else none)

/-! ## The floor of Art. 94 holds for every length of service -/

theorem employee_floor (years : Nat) (over : Bool) (sectoral : Option Nat) :
    statutoryFloor .byEmployee ≤ minNotice .byEmployee years over sectoral := by
  simp only [statutoryFloor, minNotice]; split <;> decide

theorem employer_floor (years : Nat) (over : Bool) (sectoral : Option Nat) :
    statutoryFloor .businessOrIncapacity ≤ minNotice .businessOrIncapacity years over sectoral := by
  simp only [statutoryFloor, minNotice]
  repeat' split
  all_goals omega

/-- Probation and fault: the period does not depend on service at all. -/
theorem service_free (years : Nat) (over : Bool) (sectoral : Option Nat) :
    minNotice .probation years over sectoral = 7 ∧ minNotice .fault years over sectoral = 15 :=
  ⟨rfl, rfl⟩

/-! ## Boundaries -/

private def days (n : Nat) : Duration := ⟨n, .days⟩
private def ca (t : AgreementTerms) : Agreement := .applies t

-- 94, floor for any service
example : employerFloor .noneApplies (days 14) = .fails := by decide
example : employerFloor .noneApplies (days 15) = .pass := by decide
example : employerFloor .notStated (days 14) = .failsUnless := by decide
example : employerFloor (ca { employerNotice := .sets 10 }) (days 10) = .pass := by decide
example : employerFloor (ca { employerNotice := .sets 10 }) (days 9) = .fails := by decide
example : employeeFloor .noneApplies (days 14) = .failsUnless := by decide
example : employeeFloor .noneApplies ⟨1, .months⟩ = .pass := by decide
-- a month against 30 days
example : employeeMin .noneApplies ⟨1, false⟩ ⟨1, .months⟩ = .depends := by decide
example : employeeMin .noneApplies ⟨0, true⟩ ⟨1, .months⟩ = .pass := by decide
-- cap
example : employeeCap .noneApplies (days 60) = .pass := by decide
example : employeeCap .noneApplies (days 61) = .fails := by decide
example : employeeCap .notStated (days 61) = .failsUnless := by decide
example : employeeCap .noneApplies ⟨2, .months⟩ = .depends := by decide
example : employeeCap (ca { employeeNotice := .sets 75 }) (days 75) = .depends := by decide
example : employeeCap (ca { employeeNotice := .sets 75 }) (days 76) = .fails := by decide
-- the two readings of the increase: 46 and 50 days at ten years
example : employerMin .noneApplies ⟨10, true⟩ (days 45) = .fails := by decide
example : employerMin .noneApplies ⟨10, true⟩ (days 46) = .depends := by decide
example : employerMin .noneApplies ⟨10, true⟩ (days 49) = .depends := by decide
example : employerMin .noneApplies ⟨10, true⟩ (days 50) = .pass := by decide
-- over 25 years
example : employerMin .noneApplies ⟨25, false⟩ (days 60) = .pass := by decide
example : employerMin .noneApplies ⟨25, true⟩ (days 79) = .fails := by decide
example : employerMin (ca { level := .sector, employerNotice := .sets 70 }) ⟨30, false⟩ (days 70) = .pass := by decide
example : employerMin (ca { level := .sector, employerNotice := .sets 50 }) ⟨30, false⟩ (days 59) = .fails := by decide
example : employerMin (ca { level := .otherLevel, employerNotice := .sets 70 }) ⟨30, false⟩ (days 70) = .depends := by decide
-- an agreement may set less than the statute (9(3)) up to 25 years
example : employerMin (ca { employerNotice := .sets 20 }) ⟨4, false⟩ (days 20) = .pass := by decide
example : employerMin (ca { employerNotice := .sets 60 }) ⟨4, false⟩ (days 40) = .depends := by decide
-- flat notice
example : employerShortFrom false (days 30) = some ⟨3, false⟩ := by decide
example : employerShortFrom true (days 30) = some ⟨2, true⟩ := by decide
example : employerShortFrom false (days 60) = some ⟨25, true⟩ := by decide
example : employerShortFrom false (days 80) = none := by decide
-- probation
example : probationMaxOf none ⟨6, .months⟩ = .pass := by decide
example : probationMaxOf none ⟨7, .months⟩ = .fails := by decide
example : probationMaxOf (some .fixed) ⟨6, .months⟩ = .depends := by decide
example : probationMaxOf (some .fixed) ⟨7, .months⟩ = .fails := by decide
example : probationMaxOf (some .indefinite) ⟨26, .weeks⟩ = .depends := by decide
-- working time
example : weeklyHoursMaxOf 2400 = .pass ∧ weeklyHoursMaxOf 2401 = .fails := by decide
example : fullTimeHoursOf .silent 2400 = .pass ∧ fullTimeHoursOf .silent 2280 = .depends := by decide
example : fullTimeHoursOf (.sets 2280) 2280 = .pass ∧ fullTimeHoursOf (.sets 2100) 2100 = .depends := by decide
example : fullTimeHoursOf (.sets 2520) 2520 = .fails := by decide
example : [170, 171, 230, 231].map yearlyOvertime = [.yes, .maybe, .maybe, .no] := by decide
example : overtimeMax .silent (yearlyOvertime 231) 231 = .fails := by decide
example : overtimeMax (.sets 240) (yearlyOvertime 240) 240 = .depends := by decide
-- leave
example : leaveMinOf .silent (some 5) ⟨days 20, false⟩ = .pass := by decide
example : leaveMinOf .silent (some 5) ⟨days 19, false⟩ = .fails := by decide
example : leaveMinOf .unknown (some 5) ⟨days 19, false⟩ = .fails := by decide
example : leaveMinOf .silent (some 6) ⟨days 23, false⟩ = .fails := by decide
example : leaveMinOf .silent none ⟨days 20, false⟩ = .notStated := by decide
example : leaveMinOf .silent none ⟨⟨4, .weeks⟩, false⟩ = .pass := by decide
example : leaveMinOf .silent none ⟨⟨3, .weeks⟩, false⟩ = .fails := by decide
example : leaveMinOf (.sets 25) (some 5) ⟨days 20, false⟩ = .depends := by decide
example : leaveExtraOf (some 5) (some true) (some 2) ⟨days 25, false⟩ = .pass := by decide
example : leaveExtraOf (some 5) (some true) (some 2) ⟨days 24, false⟩ = .fails := by decide
example : leaveExtraOf (some 5) none (some 1) ⟨days 20, false⟩ = .fails := by decide
example : leaveExtraOf (some 5) none (some 1) ⟨days 21, false⟩ = .notStated := by decide
example : leaveExtraOf (some 5) none (some 1) ⟨days 20, true⟩ = .byReference := by decide
-- pay
example : payDelayOf none (.dayOfMonth 18 (some 1)) = .pass := by decide
example : payDelayOf none (.dayOfMonth 19 (some 1)) = .fails := by decide
example : payDelayOf none (.dayOfMonth 18 none) = .depends := by decide
example : payDelayOf none (.dayOfMonth 31 (some 0)) = .pass := by decide
example : payDelayOf none (.afterPeriod (days 19)) = .fails := by decide
example : payDelayOf (some ⟨2, .weeks⟩) (.dayOfMonth 10 (some 1)) = .depends := by decide
example : (days 28).atMostMonths maxPayPeriodMonths = .yes := by decide
example : (days 30).atMostMonths maxPayPeriodMonths = .maybe := by decide
example : (⟨2, .months⟩ : Duration).atMostMonths maxPayPeriodMonths = .no := by decide

end SlLaw.Contract
