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

Input: reason of termination, months of service with the employer (completed months, including legal predecessors), optional sector-level collective-agreement period `s`. Output: minimum notice in days.

| Case | Months of service | Days |
|---|---|---|
| Probation | any | 7 |
| Employer, fault | any | 15 |
| Employee, regular | 0-11 | 15 |
| Employee, regular | 12 or more | 30 |
| Employer, business reason or incapacity | 0-11 | 15 |
| Employer, business reason or incapacity | 12-24 | 30 |
| Employer, business reason or incapacity | 25-300 | min(60, 30 + 2 * (floor(months / 12) - 2)) |
| Employer, business reason or incapacity | 301 or more, no sectoral period | 80 |
| Employer, business reason or incapacity | 301 or more, sectoral period s | max(60, s) |

Sample values (business reason or incapacity): 25 months -> 30; 36 -> 32; 192 -> 58; 204 -> 60; 300 -> 60; 301 -> 80; 301 with s=70 -> 70; 301 with s=50 -> 60; 300 with s=70 -> 60.

Parameter: maximum notice period that may be agreed for an employee's notice: 60 days.

Source: data/raw/zdr1_npb14.json
