# Art. 94 encoding check

**Question:** Does this Lean encoding of ZDR-1 Art. 94 correctly state the minimum notice periods? Check each branch and boundary.

## Verbatim text of Art. 94 (minimalni odpovedni roki)

- **94(1)**: V primeru odpovedi pogodbe o zaposlitvi v času poskusnega dela s strani delavca ali delodajalca zaradi neuspešno opravljenega poskusnega dela je odpovedni rok sedem dni.
- **94(2)**: V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega leta zaposlitve pri delodajalcu 30 dni.
- **94(2) trailing**: S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni.
- **94(3)**: V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni.
- **94(3) trailing 1**: Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni.
- **94(3) trailing 2**: Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni.
- **94(4)**: V primeru odpovedi pogodbe o zaposlitvi s strani delodajalca iz krivdnega razloga je odpovedni rok 15 dni.
- **94(5)**: Za dobo zaposlitve pri delodajalcu se šteje tudi doba zaposlitve pri njegovih pravnih prednikih.

## Encoded rule

Input: reason of termination; length of service with the employer (including legal predecessors) given as `years`, the number of completed years, and `over`, which is true when service strictly exceeds `years` completed years, even by a day; optional sector-level collective-agreement period `s`. Output: minimum notice in days.

| Case | Completed years | Over | Days |
|---|---|---|---|
| Probation | any | any | 7 |
| Employer, fault | any | any | 15 |
| Employee, regular | 0 | any | 15 |
| Employee, regular | 1 or more | any | 30 |
| Employer, business reason or incapacity | 0 | any | 15 |
| Employer, business reason or incapacity | 1 | any | 30 |
| Employer, business reason or incapacity | 2 | false | 30 |
| Employer, business reason or incapacity | 2 | true | min(60, 30 + 2 * (years - 2)) |
| Employer, business reason or incapacity | 3-24 | any | min(60, 30 + 2 * (years - 2)) |
| Employer, business reason or incapacity | 25 | false | min(60, 30 + 2 * (years - 2)) |
| Employer, business reason or incapacity | 25 | true, no sectoral period | 80 |
| Employer, business reason or incapacity | 26 or more | any, no sectoral period | 80 |
| Employer, business reason or incapacity | 25 | true, sectoral period s | max(60, s) |
| Employer, business reason or incapacity | 26 or more | any, sectoral period s | max(60, s) |

The sectoral period `s` is not used in any other row.

Sample values (business reason or incapacity, as years/over): 0/true -> 15; 1/false -> 30; 2/false -> 30; 2/true -> 30; 3/false -> 32; 16/false -> 58; 17/false -> 60; 24/true -> 60; 25/false -> 60; 25/true -> 80; 26/false -> 80; 25/true with s=70 -> 70; 25/true with s=50 -> 60; 25/false with s=70 -> 60; 26/false with s=90 -> 90.

Sample values (employee, regular): 0/true -> 15; 1/false -> 30; 40/true -> 30.

Parameter: maximum notice period that may be agreed for an employee's notice: 60 days.

Source: data/raw/zdr1_npb14.json
