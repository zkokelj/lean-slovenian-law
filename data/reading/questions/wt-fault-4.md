# Fault question wt-fault-4: proportional leave and the two-week part

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Read Arts. 159, 161 and 162 there.

## Situation

Leave inputs: the worker has a 5-day week (`daysPerWeek = 5`), an annual leave of 20 working days (`minLeaveDays 5 false 0 = 20`), and an employment that lasts 3 months in the calendar year (`months = 3`). By 161(1) with 161(3), the proportional leave is `proRataDays 20 3 = 5` working days.

## Quoted words involved

- 161(1) (row `leave.161-1.proRata`): "Delavec, ki sklene delovno razmerje ali mu preneha delovno razmerje med koledarskim letom in ima v posameznem koledarskem letu obdobje zaposlitve krajše od enega leta, ima pravico do 1/12 letnega dopusta za vsak mesec zaposlitve"
- 161(3) (row `leave.161-3.rounding`): "Pri izračunavanju sorazmernega dela letnega dopusta se najmanj polovica dneva zaokroži na cel dan letnega dopusta."
- 162(1) (row `leave.162-1.longestPart`; encoded as `minLongestPartDays 5 = 10`): "Letni dopust je mogoče izrabiti v več delih, s tem, da mora en del trajati najmanj dva tedna."
- 162(3) (row `leave.162-3.usedByYearEnd`; encoded as `minUsedByYearEndDays 5 = 10`): "delavec pa je dolžan do konca tekočega koledarskega leta izrabiti najmanj dva tedna"

## What the Lean side shows (proved over the encoding)

- In `SlLaw/Rules/ZDR1/Leave.lean`, the example under the comment "Noted for the fault reading (inventory, 162(1))" is `proRataDays 20 3 = 5 ∧ proRataDays 20 3 < minLongestPartDays 5`, proved by `decide`. A 5-day proportional entitlement is shorter than the 10-day part of 162(1). By the same figures it is shorter than the 10 days of 162(3) (`minUsedByYearEndDays 5 = 10`).
- `leave_parts_fit` (`SlLaw/Audit/ZDR1WorkingTime.lean`) proves `∀ c k, 10 ≤ minLeaveDays 5 c k`, which covers full-year leave only. The proportional leave of 161(1) is outside that theorem.

## Questions

1. Is this situation real? That is, does a worker employed for only part of the calendar year have the leave of 162(1) and 162(3) to divide or use?
2. Does the text itself order or resolve these rules? For example, does another article cap this quantity, or exclude the case?
