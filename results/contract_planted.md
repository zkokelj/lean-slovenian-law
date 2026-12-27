# Contract check: planted

Contract: `docs/examples/contracts/planted.md`. Extraction: `data/contracts/planted.json` (reading (by hand; no API run)). Lean: `SlLaw/Gen/Contract/Planted.lean`.

17 fail, 2 fail unless a condition holds, 1 open, 2 not stated, 0 by reference, 17 pass. These are checks to review, not legal advice. A term below a statutory minimum does not by itself make the contract invalid (ZDR-1 32).

## What the results rest on

- **Collective agreement: none applies** (contract, clause 10(1)). The statutory figures are used.
- **Service** is what the contract states for the day of signing. The minimum in 94(3) grows with service, so a notice that passes now may fall short later.
- **The two-day increase in 94(3) awaits a lawyer.** The text can be read as adding two days for each completed year after the second (10 years: 46 days) or for every completed year (10 years: 50 days). A notice between the two figures is shown as open.
- **A month is 28 to 31 days.** ZDR-1 has no rule on this; OZ 62(2) applies through ZDR-1 13(1). A period in months is never turned into 30 days; if the date decides, the result is open.
- **The worker is an ordinary employee.** Contracts with managers and procurators (73, 157), senior staff and some home workers (157), and the bans on overtime in 146(2), are not modelled.
- **Overtime:** no other law is assumed to set an averaging period (144(3)).
- **The rules are a reading** of ZDR-1 in the consolidated text PIS NPB 14, which is informational; only the Uradni list RS is authoritative. No lawyer has reviewed them.
- **Leave** is read as the entitlement for a full calendar year, not a proportional part (161).

## Fails

### `employeeNoticeCap`: an agreed notice by the employee is at most 60 days

Basis: ZDR-1 94(2), trailing sentence.

- clause 7(1) (employee_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok 90 dni.«
- ZDR-1 94(2) trailing: »S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni.«

### `employerNoticeFloor`: notice by the employer (business reason, incapacity) is at least 15 days, the least for any length of service

Basis: ZDR-1 94(3).

- clause 8(3) (employer_notice): »Če delodajalec pogodbo o zaposlitvi redno odpove iz poslovnega razloga, je odpovedni rok 10 dni.«
- ZDR-1 94(3): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni.«

### `employerNoticeMin`: notice by the employer (business reason, incapacity) is at least the minimum for the stated service

Basis: ZDR-1 94(3).
Statutory minimum for just over 10 completed years: 46 days (or 50 under the other reading of the two-day increase).

- clause 7(2) (employer_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok 30 dni.«
- clause 8(3) (employer_notice): »Če delodajalec pogodbo o zaposlitvi redno odpove iz poslovnega razloga, je odpovedni rok 10 dni.«
- clause 6(1) (service): »doba zaposlitve delavca pri delodajalcu, vključno z dobo pri njegovih pravnih prednikih, na dan podpisa te pogodbe znaša 10 let in 3 mesece«
- ZDR-1 94(3): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni.«
- ZDR-1 94(3) trailing 1: »Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni.«
- ZDR-1 94(3) trailing 2: »Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni.«

### `probationNoticeMin`: notice for an unsuccessful probation is at least 7 days

Basis: ZDR-1 94(1).

- clause 3(2) (probation_notice): »je odpovedni rok 3 dni«
- ZDR-1 94(1): »V primeru odpovedi pogodbe o zaposlitvi v času poskusnega dela s strani delavca ali delodajalca zaradi neuspešno opravljenega poskusnega dela je odpovedni rok sedem dni.«

### `faultNoticeMin`: notice by the employer for a fault reason is at least 15 days

Basis: ZDR-1 94(4).

- clause 7(3) (fault_notice): »V primeru odpovedi s strani delodajalca iz krivdnega razloga je odpovedni rok 8 dni.«
- ZDR-1 94(4): »V primeru odpovedi pogodbe o zaposlitvi s strani delodajalca iz krivdnega razloga je odpovedni rok 15 dni.«

### `probationMax`: probation is at most six months

Basis: ZDR-1 125(2).

- clause 3(1) (probation): »Poskusno delo traja osem mesecev.«
- clause 1(1) (term): »pogodbo o zaposlitvi za nedoločen čas«
- ZDR-1 125(2): »Poskusno delo traja največ šest mesecev.«
- ZDR-1 125(2): »Če se poskusno delo določi v pogodbi o zaposlitvi za določen čas, se trajanje poskusnega dela določi sorazmerno trajanju te pogodbe in naravi dela.«

### `weeklyHoursMax`: weekly working time is at most 40 hours

Basis: ZDR-1 143(1).

- clause 4(1) (weekly_hours): »Delavec dela polni delovni čas 42 ur na teden.«
- ZDR-1 143(1): »Polni delovni čas ne sme biti daljši od 40 ur na teden.«

### `fullTimeHours`: full time is 40 hours, or a shorter one set by a law or collective agreement

Basis: ZDR-1 143(2)–(4).

- clause 4(1) (weekly_hours): »Delavec dela polni delovni čas 42 ur na teden.«
- clause 4(1) (work_type): »Delavec dela polni delovni čas«
- ZDR-1 143(2): »Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden.«
- ZDR-1 143(4): »Če polni delovni čas ni določen z zakonom ali kolektivno pogodbo, se šteje kot polni delovni čas delovni čas 40 ur na teden.«

### `overtimeWeekMax`: agreed overtime is at most 8 hours a week

Basis: ZDR-1 144(3).

- clause 4(3) (overtime_week): »Nadurno delo lahko traja največ 12 ur na teden«
- ZDR-1 144(3): »Nadurno delo lahko traja največ osem ur na teden«

### `overtimeMonthMax`: agreed overtime is at most 20 hours a month

Basis: ZDR-1 144(3).

- clause 4(3) (overtime_month): »25 ur na mesec«
- ZDR-1 144(3): »največ 20 ur na mesec«

### `overtimeYearMax`: agreed overtime is at most 170 hours a year (230 with written consent)

Basis: ZDR-1 144(3), 144(4).

- clause 4(3) (overtime_year): »240 ur na leto«
- ZDR-1 144(3): »največ 170 ur na leto«
- ZDR-1 144(4): »Nadurno delo lahko s soglasjem delavca traja tudi preko letne časovne omejitve iz prejšnjega odstavka, vendar skupaj največ 230 ur na leto.«

### `leaveMin`: annual leave is at least four weeks

Basis: ZDR-1 159(2).
Minimum for 5 working days a week: 20 working days.

- clause 9(1) (leave): »Delavcu pripada 18 delovnih dni letnega dopusta v koledarskem letu.«
- clause 4(2) (work_days_per_week): »Delovni čas je razporejen od ponedeljka do petka«
- ZDR-1 159(2): »Letni dopust v posameznem koledarskem letu ne sme biti krajši kot štiri tedne, ne glede na to, ali dela delavec polni delovni čas ali krajši delovni čas od polnega.«
- ZDR-1 159(2): »Minimalno število dni letnega dopusta delavca je odvisno od razporeditve delovnih dni v tednu za posameznega delavca.«
- ZDR-1 160(4): »Letni dopust se določa in izrablja v delovnih dneh.«

### `leaveExtra`: annual leave covers the extra days for the facts stated

Basis: ZDR-1 159(3), 159(4).
Minimum on the facts stated: 22 working days.

- clause 9(1) (leave): »Delavcu pripada 18 delovnih dni letnega dopusta v koledarskem letu.«
- clause 4(2) (work_days_per_week): »Delovni čas je razporejen od ponedeljka do petka«
- clause 9(2) (children_under_15): »Delavec ima dva otroka, mlajša od 15 let.«
- ZDR-1 159(3): »Starejši delavec, invalid, delavec z najmanj 60-odstotno telesno okvaro in delavec, ki neguje in varuje otroka, ki potrebuje posebno nego in varstvo v skladu s predpisi, ki urejajo družinske prejemke«
- ZDR-1 159(3): »ima pravico do najmanj treh dodatnih dni letnega dopusta«
- ZDR-1 159(4): »Delavec ima pravico do enega dodatnega dneva letnega dopusta za vsakega otroka, ki še ni dopolnil 15 let starosti.«

### `payPeriodMax`: the pay period is at most one month

Basis: ZDR-1 134(1).

- clause 5(3) (pay_period): »Plačilno obdobje traja dva meseca.«
- ZDR-1 134(1): »Plača se plačuje za plačilna obdobja, ki ne smejo biti daljša od enega meseca.«

### `payDelayMax`: pay is due at most 18 days after the pay period

Basis: ZDR-1 134(2).

- clause 5(4) (pay_day): »Plača se izplača najkasneje 25 dni po preteku plačilnega obdobja.«
- clause 5(3) (pay_period): »Plačilno obdobje traja dva meseca.«
- ZDR-1 134(2): »Plača se izplača najkasneje 18 dni po preteku plačilnega obdobja.«

### `consistent.employeeNotice`: all clauses give the same employee notice

Basis: contract.

- clause 7(1) (employee_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok 90 dni.«
- clause 8(1) (employee_notice): »Če delavec pogodbo o zaposlitvi redno odpove, je odpovedni rok 45 dni.«
- clause 8(2) (employee_notice): »Delavec lahko pogodbo o zaposlitvi redno odpove z odpovednim rokom 10 dni.«

### `consistent.employerNotice`: all clauses give the same employer notice

Basis: contract.

- clause 7(2) (employer_notice): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok 30 dni.«
- clause 8(3) (employer_notice): »Če delodajalec pogodbo o zaposlitvi redno odpove iz poslovnega razloga, je odpovedni rok 10 dni.«

## Fails, unless

### `employeeNoticeFloor`: notice by the employee is at least 15 days, the least for any length of service

Basis: ZDR-1 94(2).
It is open whether a contract may set a shorter notice for the worker's own termination because that favours the worker (9(2)). The two readings of the statute differ here.

- clause 8(2) (employee_notice): »Delavec lahko pogodbo o zaposlitvi redno odpove z odpovednim rokom 10 dni.«
- ZDR-1 94(2): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega leta zaposlitve pri delodajalcu 30 dni.«

### `employeeNoticeMin`: notice by the employee is at least the minimum for the stated service

Basis: ZDR-1 94(2).
Statutory minimum for just over 10 completed years: 30 days.
It is open whether a contract may set a shorter notice for the worker's own termination because that favours the worker (9(2)). The two readings of the statute differ here.

- clause 8(2) (employee_notice): »Delavec lahko pogodbo o zaposlitvi redno odpove z odpovednim rokom 10 dni.«
- clause 6(1) (service): »doba zaposlitve delavca pri delodajalcu, vključno z dobo pri njegovih pravnih prednikih, na dan podpisa te pogodbe znaša 10 let in 3 mesece«
- ZDR-1 94(2): »V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega leta zaposlitve pri delodajalcu 30 dni.«

## Open

### `contents.basicPay`: the contract states the amount of basic pay in euros

Basis: ZDR-1 31(1), indent 8.
The contract only refers to another act here. 31(2) lists the points where that is allowed, and this is not one of them.

- clause 5(1) (basic_pay): »Osnovna plača se določi v skladu s splošnim aktom delodajalca.«
- ZDR-1 31(1): »določilo o znesku osnovne plače delavca v eurih«
- ZDR-1 31(2): »V pogodbi o zaposlitvi se glede vprašanj, navedenih v sedmi, deveti, deseti, enajsti in dvanajsti alineji prejšnjega odstavka, stranki lahko sklicujeta na zakone, kolektivne pogodbe oziroma splošne akte delodajalca.«

## Contents required by Art. 31 and not found

- how pay is paid out (ZDR-1 31(1), indent 9)
- training provided by the employer (ZDR-1 31(1), indent 12)

## What was not compared with its quote

- that these clauses state the point is a person's reading: parties (uvod), job_title (1(2)), job_description (1(2)), workplace (2(2)), work_schedule (4(2)), supplements (5(2)), collective_agreements (10(1))

Every other value was read again from its quote by a script and is the same.

## All checks

| Check | Basis | Result |
|---|---|---|
| notice by the employee is at least 15 days, the least for any length of service (`employeeNoticeFloor`) | ZDR-1 94(2) | **fails, unless** (see below) |
| notice by the employee is at least the minimum for the stated service (`employeeNoticeMin`) | ZDR-1 94(2) | **fails, unless** (see below) |
| an agreed notice by the employee is at most 60 days (`employeeNoticeCap`) | ZDR-1 94(2), trailing sentence | **fails** |
| notice by the employer (business reason, incapacity) is at least 15 days, the least for any length of service (`employerNoticeFloor`) | ZDR-1 94(3) | **fails** |
| notice by the employer (business reason, incapacity) is at least the minimum for the stated service (`employerNoticeMin`) | ZDR-1 94(3) | **fails** |
| notice for an unsuccessful probation is at least 7 days (`probationNoticeMin`) | ZDR-1 94(1) | **fails** |
| notice by the employer for a fault reason is at least 15 days (`faultNoticeMin`) | ZDR-1 94(4) | **fails** |
| probation is at most six months (`probationMax`) | ZDR-1 125(2) | **fails** |
| weekly working time is at most 40 hours (`weeklyHoursMax`) | ZDR-1 143(1) | **fails** |
| full time is 40 hours, or a shorter one set by a law or collective agreement (`fullTimeHours`) | ZDR-1 143(2)–(4) | **fails** |
| agreed overtime is at most 8 hours a week (`overtimeWeekMax`) | ZDR-1 144(3) | **fails** |
| agreed overtime is at most 20 hours a month (`overtimeMonthMax`) | ZDR-1 144(3) | **fails** |
| agreed overtime is at most 170 hours a year (230 with written consent) (`overtimeYearMax`) | ZDR-1 144(3), 144(4) | **fails** |
| annual leave is at least four weeks (`leaveMin`) | ZDR-1 159(2) | **fails** |
| annual leave covers the extra days for the facts stated (`leaveExtra`) | ZDR-1 159(3), 159(4) | **fails** |
| the pay period is at most one month (`payPeriodMax`) | ZDR-1 134(1) | **fails** |
| pay is due at most 18 days after the pay period (`payDelayMax`) | ZDR-1 134(2) | **fails** |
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
| the contract states the amount of basic pay in euros (`contents.basicPay`) | ZDR-1 31(1), indent 8 | **open** (see below) |
| the contract states supplements and other parts of pay (`contents.supplements`) | ZDR-1 31(1), indent 9 | passes |
| the contract states the pay period (`contents.payPeriod`) | ZDR-1 31(1), indent 9 | passes |
| the contract states the pay day (`contents.payDay`) | ZDR-1 31(1), indent 9 | passes |
| the contract states how pay is paid out (`contents.payMethod`) | ZDR-1 31(1), indent 9 | not stated |
| the contract states annual leave, or how it is set (`contents.leave`) | ZDR-1 31(1), indent 10 | passes |
| the contract states the length of the notice periods (employee and employer) (`contents.notice`) | ZDR-1 31(1), indent 11 | passes |
| the contract states training provided by the employer (`contents.training`) | ZDR-1 31(1), indent 12 | not stated |
| the contract states the collective agreements or general acts that apply (`contents.collectiveAgreements`) | ZDR-1 31(1), indent 13 | passes |
| all clauses give the same employee notice (`consistent.employeeNotice`) | contract | **fails** |
| all clauses give the same employer notice (`consistent.employerNotice`) | contract | **fails** |
