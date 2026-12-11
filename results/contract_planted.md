# Contract check: planted

Contract: `docs/examples/contracts/planted.md`. Extraction: `data/contracts/planted.json` (reading (Claude, by hand; no API run)). Lean: `SlLaw/Gen/Contract/Planted.lean`.

These are checks to review, not legal advice. Years of service are those the contract states for the day of signing; the Art. 94 minimum grows with service, so a notice that passes now may fall short later. No sectoral collective agreement is assumed (94(3), last sentence).

| Check | Basis | Result |
|---|---|---|
| notice by the employee is at least the statutory minimum for the years of service (`employeeNoticeMin`) | ZDR-1 94(2) | passes |
| an agreed notice by the employee is at most 60 days (`employeeNoticeCap`) | ZDR-1 94(2), trailing sentence | **fails** |
| notice by the employer for a business reason or incapacity is at least the statutory minimum for the years of service (`employerNoticeMin`) | ZDR-1 94(3) | **fails** |
| the pay day is a day of the month (1–31) (`payDayValid`) | contract | passes |
| the start date is a valid date (`startDateValid`) | contract | passes |
| all clauses give the same notice by the employee (`consistentEmployeeNotice`) | contract | **fails** |
| all clauses give the same notice by the employer (`consistentEmployerNotice`) | contract | passes |
| all clauses give the same years of service (`consistentService`) | contract | passes |
| all clauses give the same probation (`consistentProbation`) | contract | passes |
| all clauses give the same pay day (`consistentPayDay`) | contract | passes |
| all clauses give the same start date (`consistentStartDate`) | contract | passes |

## Failed checks

### `employeeNoticeCap`: an agreed notice by the employee is at most 60 days

Basis: ZDR-1 94(2), trailing sentence.
Cap on an agreed notice by the employee: 60 days.

- clause 7(1) (employee_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok 90 dni.«

### `employerNoticeMin`: notice by the employer for a business reason or incapacity is at least the statutory minimum for the years of service

Basis: ZDR-1 94(3).
Minimum for 10 completed years and more: 46 days.

- clause 7(2) (employer_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok 30 dni.«
- clause 6(1) (service): »doba zaposlitve delavca pri delodajalcu, vključno z dobo pri njegovih pravnih prednikih, na dan podpisa te pogodbe znaša 10 let in 3 mesece«

### `consistentEmployeeNotice`: all clauses give the same notice by the employee

Basis: contract.

- clause 7(1) (employee_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok 90 dni.«
- clause 8(1) (employee_notice): »Če delavec pogodbo o zaposlitvi redno odpove, je odpovedni rok 45 dni.«
