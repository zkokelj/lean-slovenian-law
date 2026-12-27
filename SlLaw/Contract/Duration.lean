/-!
# Lengths of time as a contract states them

A contract may give a period in days, working days, weeks, months or years. ZDR-1 sets most limits
in days and has no rule of its own on how long a month is. Under ZDR-1 13(1) the general rules of
civil law apply, and OZ 62(2) ends a period of months on the day with the same number, or on the
last day of the month. So a month has 28 to 31 days, depending on the date. (OZ 62(3), which moves a
last day that is not a working day, is left out: it applies to a statutory period just the same.)

A duration is therefore never converted to one number. It has a least and a greatest possible
length in calendar days, and a comparison answers `yes` or `no` only when the answer is the same
for every date; otherwise it answers `maybe`.
-/

namespace SlLaw.Contract

inductive TimeUnit
  | days | workDays | weeks | months | years
  deriving DecidableEq, Repr

structure Duration where
  count : Nat
  unit : TimeUnit
  deriving DecidableEq, Repr

/-- The answer to a comparison that may depend on something not known. -/
inductive Tri
  | yes | no | maybe
  deriving DecidableEq, Repr

def Tri.ofBool (b : Bool) : Tri := if b then .yes else .no

def monthLength (leap : Bool) (m : Nat) : Nat :=
  match m % 12 with
  | 1 => if leap then 29 else 28
  | 3 | 5 | 8 | 10 => 30
  | _ => 31

/-- Days in `n` consecutive months from month `m` (0 = January). -/
def windowDays (leap : Bool) (m : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => monthLength leap m + windowDays leap (m + 1) n

/-- Least number of days in `n` consecutive months; a whole year counts 365. -/
def monthsLo (n : Nat) : Nat :=
  365 * (n / 12) + (List.range 12).foldl (fun a m => min a (windowDays false m (n % 12))) 366

/-- Greatest number of days in `n` consecutive months; a whole year counts 366. -/
def monthsHi (n : Nat) : Nat :=
  366 * (n / 12) + (List.range 12).foldl (fun a m => max a (windowDays true m (n % 12))) 0

/-- Least possible length in calendar days. A run of working days takes at least as many calendar days. -/
def Duration.lo (d : Duration) : Nat :=
  match d.unit with
  | .days | .workDays => d.count
  | .weeks => 7 * d.count
  | .months => monthsLo d.count
  | .years => monthsLo (12 * d.count)

/-- Greatest possible length in calendar days. `none` for working days: it depends on the schedule
and holidays. -/
def Duration.hi (d : Duration) : Option Nat :=
  match d.unit with
  | .days => some d.count
  | .workDays => none
  | .weeks => some (7 * d.count)
  | .months => some (monthsHi d.count)
  | .years => some (monthsHi (12 * d.count))

/-- Whole months, for a duration given in months or years. -/
def Duration.months? (d : Duration) : Option Nat :=
  match d.unit with
  | .months => some d.count
  | .years => some (12 * d.count)
  | _ => none

/-- Is `d` at least `n` calendar days long? -/
def Duration.atLeast (d : Duration) (n : Nat) : Tri :=
  if n ≤ d.lo then .yes
  else match d.hi with
    | some h => if h < n then .no else .maybe
    | none => .maybe

/-- Is `d` at most `n` calendar days long? -/
def Duration.atMost (d : Duration) (n : Nat) : Tri :=
  if n < d.lo then .no
  else match d.hi with
    | some h => if h ≤ n then .yes else .maybe
    | none => .maybe

/-- Is `d` at most `n` months long? Exact for months and years. -/
def Duration.atMostMonths (d : Duration) (n : Nat) : Tri :=
  match d.months? with
  | some m => .ofBool (decide (m ≤ n))
  | none =>
    if monthsHi n < d.lo then .no
    else match d.hi with
      | some h => if h ≤ monthsLo n then .yes else .maybe
      | none => .maybe

/-- Are two durations the same length? -/
def Duration.same (d e : Duration) : Tri :=
  if d = e then .yes
  else match d.months?, e.months? with
    | some a, some b => .ofBool (decide (a = b))
    | _, _ =>
      match d.hi, e.hi with
      | some h, some k =>
        if h < e.lo ∨ k < d.lo then .no
        else if d.lo = h ∧ e.lo = k ∧ h = k then .yes else .maybe
      | some h, none => if h < e.lo then .no else .maybe
      | none, some k => if k < d.lo then .no else .maybe
      | none, none => if d.unit = e.unit then .no else .maybe

/-- The lengths of 1 to 11 months; `tests/test_contract_eval.py` compares them with the calendar. -/
example : (List.range 12).map monthsLo = [0, 28, 59, 89, 120, 150, 181, 212, 242, 273, 303, 334] := by
  decide
example : (List.range 12).map monthsHi = [0, 31, 62, 92, 123, 153, 184, 215, 245, 276, 306, 337] := by
  decide
example : (⟨1, .years⟩ : Duration).lo = 365 ∧ (⟨1, .years⟩ : Duration).hi = some 366 := by decide

example : (⟨1, .months⟩ : Duration).atLeast 28 = .yes := by decide
example : (⟨1, .months⟩ : Duration).atLeast 30 = .maybe := by decide
example : (⟨1, .months⟩ : Duration).atLeast 32 = .no := by decide
example : (⟨2, .months⟩ : Duration).atMost 60 = .maybe := by decide
example : (⟨2, .months⟩ : Duration).atMost 62 = .yes := by decide
example : (⟨3, .months⟩ : Duration).atMost 60 = .no := by decide
example : (⟨15, .workDays⟩ : Duration).atLeast 15 = .yes := by decide
example : (⟨15, .workDays⟩ : Duration).atLeast 16 = .maybe := by decide
example : (⟨61, .workDays⟩ : Duration).atMost 60 = .no := by decide
example : (⟨6, .months⟩ : Duration).atMostMonths 6 = .yes := by decide
example : (⟨7, .months⟩ : Duration).atMostMonths 6 = .no := by decide
example : (⟨181, .days⟩ : Duration).atMostMonths 6 = .yes := by decide
example : (⟨182, .days⟩ : Duration).atMostMonths 6 = .maybe := by decide
example : (⟨184, .days⟩ : Duration).atMostMonths 6 = .maybe := by decide
example : (⟨185, .days⟩ : Duration).atMostMonths 6 = .no := by decide
example : (⟨1, .months⟩ : Duration).same ⟨30, .days⟩ = .maybe := by decide
example : (⟨1, .months⟩ : Duration).same ⟨45, .days⟩ = .no := by decide
example : (⟨2, .weeks⟩ : Duration).same ⟨14, .days⟩ = .yes := by decide

end SlLaw.Contract
