# The contract checker

The checker takes an employment contract that a person has read into a fixed schema, and compares it with ZDR-1 and with itself. Lean decides every outcome. Python validates the input, writes the Lean files and writes the report. Results are checks to review, not legal advice, and no lawyer has reviewed the rules.

## Run it

1. Put the contract in Markdown: `## 7. člen (…)` for an article, `(1) …` for a paragraph.
2. Write `data/contracts/<name>.json`. `data/contracts/new_hire.json` is a good model.
3. Run `uv run python -m sltools.contract`, add the new module to `SlLaw.lean`, and run `lake build`.

The report is `results/contract_<name>.md`. Do not put a real contract in this repository: it is public.

## The JSON

Every field must be present. `[]` means that you looked and the contract does not say it.

```json
{"clause": "7(1)", "quote": "odpovedni rok 30 dni", "value": {"count": 30, "unit": "days"}}
```

Clause ids are `7(1)`, `7` for an article without numbered paragraphs, and `uvod` for the text before the first article.

| Fields | Value |
|---|---|
| `employee_notice`, `employer_notice`, `probation_notice`, `fault_notice`, `probation`, `pay_period` | `{"count": 1, "unit": "months"}`; units `days`, `workDays`, `weeks`, `months`, `years` |
| `service` | `{"years": 3, "over": true}`: completed years, and whether service is longer than that |
| `term`, `work_type` | `"indefinite"` or `"fixed"`; `"full"` or `"part"` |
| `weekly_hours` | `{"hours": 37, "minutes": 30}` |
| `work_days_per_week`, `overtime_week`, `overtime_month`, `overtime_year`, `children_under_15` | a whole number |
| `leave` | `{"count": 20, "unit": "workDays", "extras_on_top": false}`, for a full calendar year; `extras_on_top` if further days are added |
| `leave_category` | `true` or `false`: a category of 159(3) |
| `pay_day` | `{"day": 18, "months_after": 1}` (`null` if the clause does not say for which month), or `{"after_period": {…}}` |
| `start_date` | `{"year": 2027, "month": 2, "day": 1}` |
| the other contents of Art. 31 | `true` if the contract states them |

Two values work in every field:

- `{"by_reference": true}`: the clause refers to a law, collective agreement or general act and gives no figure ("v skladu z ZDR-1").
- `{"other": true}`: the clause says something the schema cannot hold, such as notice in steps by years of service. Nothing is compared, and the report says so.

### The value must match the quote

A script reads the number, unit or date from the quote again (digits, number words, inflected units, "trimesečno", "mesec dni") and rejects the file if the result differs from the value. It also rejects a quote it cannot read or that holds two figures. Narrow the quote, or use `{"other": true}`. The script does not check that the quote is about the right thing: a clause on the employer's notice filed under `employee_notice` passes.

### The collective agreement

`agreement` is an input of its own:

```json
{"state": "not_stated"}
{"state": "none", "source": "contract, clause 9(2)"}
{"state": "applies", "source": "…", "level": "sector", "terms": {"employer_notice": 45, "leave": "silent"}}
```

Levels are `sector`, `other` and `unknown`. A term is a figure, `"silent"` (the agreement sets nothing) or `"unknown"`, which is also the default. Terms: `employee_notice`, `employer_notice`, `probation_notice`, `fault_notice` (days, for this worker's service), `weekly_minutes`, `overtime_week`, `overtime_month`, `overtime_year` (hours), `leave` (working days).

## Outcomes

| Outcome | Meaning |
|---|---|
| passes | meets the rule |
| fails | does not meet it |
| fails, unless | beyond the statutory figure, but an agreement nobody has described, or an open reading, could allow it |
| open | stated, but the answer turns on a date, a fact or a reading that is not settled |
| not stated | the contract does not say what the check needs |
| by reference | the contract refers to another act, so there is no figure to compare |

## Checks

| Check | Rule |
|---|---|
| Notice by the employee: at least 15 days for any service, the minimum for the stated service, at most 60 | 94(2) |
| Notice by the employer: at least 15 days for any service, the minimum for the stated service | 94(3) |
| Notice for an unsuccessful probation, 7 days; for a fault reason, 15 days | 94(1), 94(4) |
| Probation at most six months | 125(2) |
| Weekly hours at most 40; full time under 40 needs a law or agreement | 143 |
| Agreed overtime at most 8 hours a week, 20 a month, 170 a year (230 with consent) | 144(3), 144(4) |
| Annual leave at least four weeks; extra days for the facts stated | 159(2)–(4), 160(4) |
| Pay period at most a month; pay at most 18 days after it | 134(1), 134(2) |
| Required contents are stated, and by reference only where allowed | 31 |
| Valid dates; no two clauses that contradict each other | the contract itself |

For a flat notice by the employer, the report also gives the service at which it may stop being enough.

## Choices on the careful side

- **Months.** ZDR-1 says nothing about how many days a month has. OZ 62(2) applies through ZDR-1 13(1), so a month is 28 to 31 days and two months are 59 to 62. "One month" against 30 days is open; against 15 days it passes.
- **Working days** count as at least that many calendar days, with no upper limit.
- **Agreements (9(3)).** Of the articles checked here, 9(3) covers only 94 and 144. An agreement cannot raise the limits of 125, 134 or 143 or lower 159.
- **The two-day increase (94(3)).** Both readings are encoded: 46 or 50 days after ten years. A notice between them is open.
- **Fixed-term probation** within six months is open, because "sorazmerno" is an open standard.

## Open questions for a lawyer

1. 94(3): do the two days count from the third year, or for every completed year?
2. 94(2) with 9(2): may a contract give the employee a **shorter** notice than the statute? The two readings differ. Shown as "fails, unless".
3. 144 with 9(3): may an agreement set more overtime than 144(4) allows? The two readings differ. Shown as open.
4. 94(2) with 9(3): may an agreement go over the 60 days for the employee?
5. 94(3) with 9(3): over 25 years, can an agreement that is not at sector level replace the 80 days?
6. 31(2): is a reference on a point it does not list, such as basic pay, a defect? Shown as open.

Both readings call questions 1, 4 and 5 undecided.

## Not covered

- Weekly rest (156). The encoding is a strict floor per week, and 156(3) allows a 14-day average, so the check would flag lawful contracts.
- Managers, procurators, senior staff and home workers (73, 74, 157), and the bans on overtime in 146(2).
- The reasons that allow overtime (144(1)) or a fixed term (54), the ten-hour day (144(3)), and probation in a repeated fixed-term contract (125(2)).
- Minimum pay, holiday pay (131) and the proportional part of leave (161).
- Notice in steps by years of service, which has to be entered as `{"other": true}`.
- Reading a contract into the JSON. That is done by hand.
