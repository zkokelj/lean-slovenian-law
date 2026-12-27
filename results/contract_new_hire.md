# Contract check: new_hire

Contract: `docs/examples/contracts/new_hire.md`. Extraction: `data/contracts/new_hire.json` (reading (by hand; no API run)). Lean: `SlLaw/Gen/Contract/NewHire.lean`.

0 fail, 0 fail unless a condition holds, 0 open, 9 not stated, 4 by reference, 24 pass. These are checks to review, not legal advice. A term below a statutory minimum does not by itself make the contract invalid (ZDR-1 32).

## What the results rest on

- **Collective agreement: one applies** (contract, clause 9; its text was not available; level: unknown). Figures given: none. Every other figure of the agreement is unknown.
- **Service: not stated.** Notice is checked against the least period for any length of service; the part that grows with service cannot be checked.
- **The two-day increase in 94(3) awaits a lawyer.** The text can be read as adding two days for each completed year after the second (10 years: 46 days) or for every completed year (10 years: 50 days). A notice between the two figures is shown as open.
- **A month is 28 to 31 days.** ZDR-1 has no rule on this; OZ 62(2) applies through ZDR-1 13(1). A period in months is never turned into 30 days; if the date decides, the result is open.
- **The worker is an ordinary employee.** Contracts with managers and procurators (73, 157), senior staff and some home workers (157), and the bans on overtime in 146(2), are not modelled.
- **Overtime:** no other law is assumed to set an averaging period (144(3)).
- **The rules are a reading** of ZDR-1 in the consolidated text PIS NPB 14, which is informational; only the Uradni list RS is authoritative. No lawyer has reviewed them.
- **Pay period: not stated.** A pay day given as a day of the month is read as following a calendar month.
- **Leave** is read as the entitlement for a full calendar year, not a proportional part (161).

## Fails

None.

## Fails, unless

None.

## Open

None.

## Contents required by Art. 31 and not found

- the pay period (ZDR-1 31(1), indent 9)
- training provided by the employer (ZDR-1 31(1), indent 12)

## What was not compared with its quote

- that these clauses state the point is a person's reading: parties (uvod), job_title (1), job_description (1), workplace (3), work_schedule (5(2)), pay_method (6(3)), collective_agreements (9)

Every other value was read again from its quote by a script and is the same.

## All checks

| Check | Basis | Result |
|---|---|---|
| notice by the employee is at least 15 days, the least for any length of service (`employeeNoticeFloor`) | ZDR-1 94(2) | passes |
| notice by the employee is at least the minimum for the stated service (`employeeNoticeMin`) | ZDR-1 94(2) | not stated |
| an agreed notice by the employee is at most 60 days (`employeeNoticeCap`) | ZDR-1 94(2), trailing sentence | passes |
| notice by the employer (business reason, incapacity) is at least 15 days, the least for any length of service (`employerNoticeFloor`) | ZDR-1 94(3) | by reference, no figure |
| notice by the employer (business reason, incapacity) is at least the minimum for the stated service (`employerNoticeMin`) | ZDR-1 94(3) | not stated |
| notice for an unsuccessful probation is at least 7 days (`probationNoticeMin`) | ZDR-1 94(1) | passes |
| notice by the employer for a fault reason is at least 15 days (`faultNoticeMin`) | ZDR-1 94(4) | not stated |
| probation is at most six months (`probationMax`) | ZDR-1 125(2) | passes |
| weekly working time is at most 40 hours (`weeklyHoursMax`) | ZDR-1 143(1) | passes |
| full time is 40 hours, or a shorter one set by a law or collective agreement (`fullTimeHours`) | ZDR-1 143(2)–(4) | passes |
| agreed overtime is at most 8 hours a week (`overtimeWeekMax`) | ZDR-1 144(3) | not stated |
| agreed overtime is at most 20 hours a month (`overtimeMonthMax`) | ZDR-1 144(3) | not stated |
| agreed overtime is at most 170 hours a year (230 with written consent) (`overtimeYearMax`) | ZDR-1 144(3), 144(4) | not stated |
| annual leave is at least four weeks (`leaveMin`) | ZDR-1 159(2) | passes |
| annual leave covers the extra days for the facts stated (`leaveExtra`) | ZDR-1 159(3), 159(4) | by reference, no figure |
| the pay period is at most one month (`payPeriodMax`) | ZDR-1 134(1) | not stated |
| pay is due at most 18 days after the pay period (`payDelayMax`) | ZDR-1 134(2) | passes |
| the pay day is a day of the month (1–31) (`payDayValid`) | contract | passes |
| the start date is a valid date (`startDateValid`) | contract | passes |
| the contract states the parties, with residence and seat (`contents.parties`) | ZDR-1 31(1), indent 1 | passes |
| the contract states the start date (`contents.startDate`) | ZDR-1 31(1), indent 2 | passes |
| the contract states the job title or type of work (`contents.jobTitle`) | ZDR-1 31(1), indent 3 | passes |
| the contract states a short description of the work (`contents.jobDescription`) | ZDR-1 31(1), indent 3 | passes |
| the contract states the place of work (`contents.workplace`) | ZDR-1 31(1), indent 4 | passes |
| the contract states for how long the contract is made (`contents.term`) | ZDR-1 31(1), indent 5 | passes |
| the contract states full time or part time (`contents.workType`) | ZDR-1 31(1), indent 6 | passes |
| the contract states daily or weekly working time (`contents.hours`) | ZDR-1 31(1), indent 7 | passes |
| the contract states the distribution of working time (`contents.workSchedule`) | ZDR-1 31(1), indent 7 | passes |
| the contract states the amount of basic pay in euros (`contents.basicPay`) | ZDR-1 31(1), indent 8 | passes |
| the contract states supplements and other parts of pay (`contents.supplements`) | ZDR-1 31(1), indent 9 | by reference, no figure |
| the contract states the pay period (`contents.payPeriod`) | ZDR-1 31(1), indent 9 | not stated |
| the contract states the pay day (`contents.payDay`) | ZDR-1 31(1), indent 9 | passes |
| the contract states how pay is paid out (`contents.payMethod`) | ZDR-1 31(1), indent 9 | passes |
| the contract states annual leave, or how it is set (`contents.leave`) | ZDR-1 31(1), indent 10 | passes |
| the contract states the length of the notice periods (employee and employer) (`contents.notice`) | ZDR-1 31(1), indent 11 | by reference, no figure |
| the contract states training provided by the employer (`contents.training`) | ZDR-1 31(1), indent 12 | not stated |
| the contract states the collective agreements or general acts that apply (`contents.collectiveAgreements`) | ZDR-1 31(1), indent 13 | passes |
