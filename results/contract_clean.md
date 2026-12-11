# Contract check: clean

Contract: `docs/examples/contracts/clean.md`. Extraction: `data/contracts/clean.json` (reading (Claude, by hand; no API run)). Lean: `SlLaw/Gen/Contract/Clean.lean`.

These are checks to review, not legal advice. Years of service are those the contract states for the day of signing; the Art. 94 minimum grows with service, so a notice that passes now may fall short later. No sectoral collective agreement is assumed (94(3), last sentence).

| Check | Basis | Result |
|---|---|---|
| notice by the employee is at least the statutory minimum for the years of service (`employeeNoticeMin`) | ZDR-1 94(2) | passes |
| an agreed notice by the employee is at most 60 days (`employeeNoticeCap`) | ZDR-1 94(2), trailing sentence | passes |
| notice by the employer for a business reason or incapacity is at least the statutory minimum for the years of service (`employerNoticeMin`) | ZDR-1 94(3) | passes |
| the pay day is a day of the month (1–31) (`payDayValid`) | contract | passes |
| the start date is a valid date (`startDateValid`) | contract | passes |
| all clauses give the same notice by the employee (`consistentEmployeeNotice`) | contract | passes |
| all clauses give the same notice by the employer (`consistentEmployerNotice`) | contract | passes |
| all clauses give the same years of service (`consistentService`) | contract | passes |
| all clauses give the same probation (`consistentProbation`) | contract | passes |
| all clauses give the same pay day (`consistentPayDay`) | contract | passes |
| all clauses give the same start date (`consistentStartDate`) | contract | passes |

## Failed checks

None.
