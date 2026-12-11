# ZDR-1 audit: findings (NPB 14)

Informational check, not legal advice. NPB is unofficial; only Uradni list RS is authoritative.

An automated check of the unofficial consolidated text of the Employment Relationships Act (Zakon o delovnih razmerjih, ZDR-1). The text was parsed from the PIS JSON, internal references were extracted with Python, and facts about the extracted data were checked in Lean 4.

A pilot also encodes Arts. 142–165 (working time, rest and leave) as typed rules and proves facts about that encoding in Lean 4 (findings `wt-*`). The encoding is a reading of the text, so every `wt-*` finding has basis `reading`, even where its core is a theorem.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

Basis of each finding:

- `proved`: checked by the Lean kernel (`decide`) over data generated from the source; no `sorry`, no `native_decide`, no custom axioms (some theorems use Lean core's standard axioms `propext`, `Classical.choice`, `Quot.sound`). A proof is about the extracted data or the encoding, not about the law itself.
- `mechanical`: computed by the Python tooling (parser, regular expressions); tested and spot-checked, not proved.
- `reading`: an interpretation of the text. A finding that combines a proved fact with a reading is labelled `reading`.

Every finding, including `agreed` ones, is pending owner sign-off and a check against the Uradni list RS before publication. Status `agreed` means two independent automated readings of the text, recorded in `data/reading/`, reached the same result; `candidate` means no such agreement is recorded. Neither reading is a legal review, and no finding has been reviewed by a lawyer.

| Finding | Basis | Citation | Status |
|---|---|---|---|
| `refs-resolve`: Every extracted internal reference cites an existing article | proved | ZDR-1, all articles (229 extracted references) | candidate |
| `art9-ref-222`: Art. 9(3) still lists Art. 222, which is marked repealed | reading | ZDR-1 Art. 9(3) | agreed |
| `napaka-operative-text`: Operative text of the act is carried in PIS elements typed `napaka` | mechanical | ZDR-1 Arts. 94(2), 94(3), 98, 112(1), 157, 165, 191(1), 196 | candidate |
| `pis-npb-222-lag`: PIS consolidated texts NPB 2–12 keep the original Art. 222 in the body after noting its repeal | mechanical | PIS ZDR-1 NPB 2–12, Art. 222 | candidate |
| `art94-curve`: Art. 94(3) minimum notice curve, as encoded | reading | ZDR-1 Art. 94(3) | agreed |
| `counts`: Size and reference counts of ZDR-1 (NPB 14) | mechanical | ZDR-1, whole act | candidate |
| `wt-consistent`: Working-time rules as encoded: no floor above a ceiling (Arts. 143–156) | reading | ZDR-1 Arts. 143–156 (18 encoded rules) | candidate |
| `wt-coherent`: Working-time rules as encoded: the rest floors fit into 24 hours and 7 days | reading | ZDR-1 Arts. 143–156, couplings from 155(1) and 156(1) (3 couplings) | candidate |
| `wt-out-of-model`: Working-time and leave rules left out of the encoding (Arts. 142–165) | reading | ZDR-1 Arts. 142–165 (51 out-of-model entries) | candidate |
| `wt-unlimited`: Two quantities in the weekly couplings have no encoded limit in some situations | reading | ZDR-1 Arts. 147(1), 148(6), 156(1) | candidate |
| `wt-leave-floor`: Annual leave as encoded: at least 20 working days, with room for a two-week part | reading | ZDR-1 Arts. 159(2)–(4), 160(4)–(5), 162(1) | agreed |
| `wt-fault-3`: Art. 165: seven-day yearly total of paid personal absence against at least one day per event | reading | ZDR-1 Art. 165 | candidate |
| `wt-fault-4`: Proportional leave under two weeks against "izrabiti najmanj dva tedna" (Arts. 161, 162) | reading | ZDR-1 Arts. 161(1), 161(3), 162(1), 162(3) | candidate |

## `refs-resolve`: Every extracted internal reference cites an existing article

- Basis: proved (proved in Lean over the extracted reference list; the extraction itself is mechanical)
- Citation: ZDR-1, all articles (229 extracted references)
- Status: candidate

The Python extractor (`tools/sltools/refs.py`) finds 229 internal references: 198 explicit (`… člena tega zakona`) and 31 parenthetical (`(… člen)`). The Lean kernel proves that every one of them cites an article id that exists in the act (`zdr1_refs_resolve` in `SlLaw/Audit/ZDR1.lean`), and proves both counts (`zdr1_explicit_count`, `zdr1_parenthetical_count`).

What is proved is a property of the extracted list. Whether the extractor found every reference and read each one correctly is mechanical (regular expressions, spot-checked as described in `data/README.md`), not proved.

Among extracted references, exactly one cites an article that is not in force: Art. 9 → Art. 222 (`zdr1_refs_to_not_in_force`); see `art9-ref-222`.

Quoted below: the first extracted reference, from Art. 8.

Readings on record (`data/reading/`, id `refs-resolve`): none.

Quote:

> 47. členom tega zakona

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `art9-ref-222`: Art. 9(3) still lists Art. 222, which is marked repealed

- Basis: reading (existence of the reference among extracted references proved in Lean; its meaning is a reading)
- Citation: ZDR-1 Art. 9(3)
- Status: agreed

Among extracted references, the only one that cites an article not in force (repealed or struck) is Art. 9 → Art. 222. This is proved in Lean over the extracted data (`zdr1_refs_to_not_in_force`, `zdr1_refs_to_repealed`), as is the fact that Art. 222 is marked "(prenehal veljati)" in NPB 14 (`zdr1_repealed_ids`). The paragraph number (3) comes from the Python extraction, not from Lean.

Art. 9(3) names the articles in whose cases a collective agreement may also provide otherwise; the list still includes Art. 222.

History, from the 15 pinned PIS consolidated texts (Osnovni to NPB 14; `tools/sltools/history.py`, table under `pis-npb-222-lag`):

- In the original text, Art. 222 (dodatek za delovno dobo) let workers who had the allowance when ZDR-1 took effect ("ob uveljavitvi tega zakona") keep a seniority allowance of at least 0.5 per cent of base pay per completed year of service, "razen če je s kolektivno pogodbo na ravni dejavnosti določeno drugače"; which would explain its place in the Art. 9(3) list.
- PZ-F (Uradni list RS, št. 33/16) changed Art. 222 to "(prenehal veljati)".
- ZDR-1A (Uradni list RS, št. 52/16) Art. 2 restates a seniority-allowance rule for workers who kept the allowance up to PZ-F, with the same collective-agreement exception wording ("razen če je s kolektivno pogodbo na ravni dejavnosti določeno drugače"), outside the text of ZDR-1.
- The text of Art. 9(3) is identical in all 15 pinned texts, so it still lists Art. 222 through NPB 14.

Whether this is a reference left in place when Art. 222 stopped being in force, and whether it keeps any effect (for example read together with ZDR-1A Art. 2), is a reading for a lawyer to confirm. The basis is `reading` because what the reference means is an interpretation; only its presence in the extracted data is proved.

For a lawyer to confirm:

- PZ-F and ZDR-1A wording against the Uradni list RS (the ZDR-1A text here comes only from the PIS NPB 12 notes).
- Whether any Constitutional Court decision or official consolidated text treats the reference.
- Whether the reference could be read as allowing a wider collective-agreement exception than ZDR-1A Art. 2.

Extracted reference: `33., 54., 59., 94., 120., 132., 144., 158., 172. in 222. člena tega zakona`.

Readings on record (`data/reading/`, id `art9-ref-222`): reading-1, reading-2 (agree).

Quote:

> Ne glede na določbo prejšnjega odstavka se lahko v primerih iz 33., 54., 59., 94., 120., 132., 144., 158., 172. in 222. člena tega zakona s kolektivno pogodbo določi tudi drugače.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `napaka-operative-text`: Operative text of the act is carried in PIS elements typed `napaka`

- Basis: mechanical (counted by the Python parser from the PIS JSON)
- Citation: ZDR-1 Arts. 94(2), 94(3), 98, 112(1), 157, 165, 191(1), 196
- Status: candidate

In the PIS JSON of NPB 14, 12 elements have the type `napaka` (literally "error"). 3 are empty; the other 9 carry operative text of the act. A consumer of the JSON that drops `napaka` elements loses these sentences, for example the 60-day cap on a longer agreed notice period in Art. 94(2) (quoted below). 6 of them (Arts. 98, 112, 157, 165, 191, 196) begin in lower case and appear to continue a sentence started before a list of indents.

This is a finding about the PIS data format, not about the law. The parser keeps all of them as trailing text of the current paragraph.

| Site | Text of the `napaka` element |
|---|---|
| Art. 94(2) | S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni. |
| Art. 94(3) | Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni. |
| Art. 94(3) | Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni. |
| Art. 98 | je dolžan izdelati program razreševanja presežnih delavcev. |
| Art. 112(1) | brez soglasja sveta delavcev ali delavcev, ki so ga izvolili, ali sindikata, če ravna v skladu z zakonom, kolektivno pogodbo in pogodbo o zaposlitvi, razen če v primeru poslovnega razloga odkloni ponujeno ustrezno zaposlitev pri delodajalcu ali če gre za odpoved pogodbe o zaposlitvi v postopku prenehanja delodajalca. |
| Art. 157 | če delovnega časa ni mogoče vnaprej razporediti oziroma če si delavec lahko razporeja delovni čas samostojno in če sta mu zagotovljena varnost in zdravje pri delu. |
| Art. 165 | ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan. |
| Art. 191(1) | in ki se podrobneje določijo s podzakonskim aktom. |
| Art. 196 | v skladu s predpisi o pokojninskem in invalidskem zavarovanju. |

Readings on record (`data/reading/`, id `napaka-operative-text`): none.

Quote:

> S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `pis-npb-222-lag`: PIS consolidated texts NPB 2–12 keep the original Art. 222 in the body after noting its repeal

- Basis: mechanical (computed by `tools/sltools/history.py` from the 15 pinned PIS texts)
- Citation: PIS ZDR-1 NPB 2–12, Art. 222
- Status: candidate

In PIS consolidated texts NPB 2 to NPB 12, the body of the act still shows Art. 222 with its original title "(dodatek za delovno dobo)" and text, while the notes at the end of the same text record that PZ-F (Uradni list RS, št. 33/16) changed it to "(prenehal veljati)" (quoted below, from NPB 12). NPB 13 is the first text whose body shows Art. 222 as "(prenehal veljati)". Art. 223, also repealed by PZ-F, shows the same pattern: in NPB 2–12 its body still shows "(ekonomsko odvisne osebe)" while the notes record "(prenehal veljati)", and NPB 13 is the first text whose body shows it as "(prenehal veljati)".

This is a finding about the PIS consolidated texts, not about the law. Only the Uradni list RS is authoritative.

Columns: `art222_in_body`, Art. 222 header is followed by "(dodatek za delovno dobo)" and does not say "prenehal veljati"; `art222_text_original`, the Art. 222 body after its title equals the Osnovni text; `pzf_note_on_222`, some element contains "PZ-F" and "spreminja 222"; `art223_in_body`, Art. 223 header is followed by "(ekonomsko odvisne osebe)" and does not say "prenehal veljati"; `pzf_note_on_223`, that PZ-F note continues with "spreminja 223"; `art9_lists_222`, Art. 9(3) cites "222. člena tega zakona"; `art181_struck`, Art. 181 header is followed by "(črtan)".

| Version | art222_in_body | art222_text_original | pzf_note_on_222 | art223_in_body | pzf_note_on_223 | art9_lists_222 | art181_struck |
|---|---|---|---|---|---|---|---|
| Osnovni | yes | yes | no | yes | no | yes | no |
| NPB 1 | yes | yes | no | yes | no | yes | no |
| NPB 2 | yes | yes | yes | yes | yes | yes | no |
| NPB 3 | yes | yes | yes | yes | yes | yes | no |
| NPB 4 | yes | yes | yes | yes | yes | yes | no |
| NPB 5 | yes | yes | yes | yes | yes | yes | no |
| NPB 6 | yes | yes | yes | yes | yes | yes | no |
| NPB 7 | yes | yes | yes | yes | yes | yes | no |
| NPB 8 | yes | yes | yes | yes | yes | yes | no |
| NPB 9 | yes | yes | yes | yes | yes | yes | no |
| NPB 10 | yes | yes | yes | yes | yes | yes | no |
| NPB 11 | yes | yes | yes | yes | yes | yes | no |
| NPB 12 | yes | yes | yes | yes | yes | yes | yes |
| NPB 13 | no | no | no | no | no | yes | yes |
| NPB 14 | no | no | no | no | no | yes | yes |

Readings on record (`data/reading/`, id `pis-npb-222-lag`): reading-1.

Quote:

> Zakon o spremembah in dopolnitvah Pomorskega zakonika – PZ-F (Uradni list RS, št. 33/16) spreminja 222. člen zakona tako, da se glasi: »222. člen (prenehal veljati)«;

Source: PIS ZDR-1 consolidated texts Osnovni (11435208), NPB 1 (11468167), NPB 2 (10924029), NPB 3 (19994516), NPB 4 (5175139), NPB 5 (9622413), NPB 6 (10304873), NPB 7 (10012957), NPB 8 (9904696), NPB 9 (5259536), NPB 10 (9708994), NPB 11 (9788393), NPB 12 (19985789), NPB 13 (9350787), NPB 14 (347057165); files in data/raw/npb/ and data/raw/zdr1_npb14.json, sha256 in data/raw/SHA256SUMS.

## `art94-curve`: Art. 94(3) minimum notice curve, as encoded

- Basis: reading (the shape of `minNotice` as encoded is proved in Lean; that the encoding matches the law is a reading)
- Citation: ZDR-1 Art. 94(3)
- Status: agreed

Described from the definition of `minNotice` (`SlLaw/Rules/ZDR1/Art94.lean`) for regular termination by the employer for a business reason or incapacity. Length of service with the employer (including legal predecessors, Art. 94(5)) is given in completed years, with a flag `over` that is true when service exceeds those completed years by any amount, even a day:

- under one year: 15 days;
- from one to two years (up to and including exactly two years): 30 days;
- over two years: 30 days plus 2 days per completed year beyond the second, capped at 60 days; the cap is reached from 17 completed years;
- over 25 years (25 years and any day more): 80 days, or the period set by a collective agreement at the level of the sector, but not less than 60 days.

Proved: the Lean kernel checks the values of `minNotice` at 0, 1, 2, 3, 16, 17, 24, 25 and 26 completed years, on both sides of the two-year boundary and of the 25-year boundary (with and without a sectoral period), and that without a sectoral period the result never exceeds 80 days for any number of completed years below 50, with either value of `over` (`employer_le_80`). This shows only that the encoding has this shape. That the encoding matches the law is a reading.

Caveats:

- An earlier encoding counted completed months and gave 60 days for 25 years and some days (300 completed months). An independent second reading disagreed, reading "Nad 25 let" as strictly more than 25 years, and the encoding was changed to completed years with `over` (earlier readings: id `art94-encoding-v1`).
- The "+2 days per completed year beyond the second" reading should be confirmed by a lawyer. A literal alternative reading counts every completed year of service.
- Exactly one year of service gives 30 days ('od enega leta' read as inclusive, 'do enega leta' as exclusive); to be confirmed by a lawyer.
- A sectoral period (kolektivna pogodba na ravni dejavnosti) applies only over 25 years, with a floor of 60 days and no ceiling, as read.

Readings on record (`data/reading/`, id `art94-encoding-v2`): reading-1, reading-2 (agree).

Quote:

> V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni. Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni. Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `counts`: Size and reference counts of ZDR-1 (NPB 14)

- Basis: mechanical (counted by the Python tooling; article, repealed and struck counts also proved in Lean over the generated data)
- Citation: ZDR-1, whole act
- Status: candidate

- Articles: 243 article headers (`zdr1_article_count`), of which 13 lettered (65.a, 67.a, 67.b, 141.a, 142.a, 167.a, 168.a, 189.a, 189.b, 217.a, 217.b, 217.c, 217.č).
- Repealed "(prenehal veljati)": 6 (Arts. 218, 219, 220, 221, 222, 223; `zdr1_repealed_ids`).
- Struck "(črtan)": 1 (Art. 181; `zdr1_struck_ids`). No extracted reference cites it.
- Explicit internal references (`… člena tega zakona`): 198.
- Parenthetical internal references (`(… člen)`): 31.
- References to other acts: 2 (Arts. 141.a, 229).
- Relative references (`prejšnji odstavek`, `prejšnjega člena`, …): 102.

Counting rules are in `data/README.md`. Explicit and parenthetical counts are one per cited article per occurrence, with lists and ranges expanded.

Readings on record (`data/reading/`, id `counts`): none.

Quote:

> 181. člen (črtan)

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-consistent`: Working-time rules as encoded: no floor above a ceiling (Arts. 143–156)

- Basis: reading (proved over the encoding; the encoding is a reading)
- Citation: ZDR-1 Arts. 143–156 (18 encoded rules)
- Status: candidate

The pilot encodes ZDR-1 Arts. 143–156 as 18 rules (`wtRules` in `SlLaw/Rules/ZDR1/WorkingTime.lean`). Each rule sets a floor or a ceiling on one quantity the employer chooses (full time, overtime per week, month and year, the working day, the break, daily and weekly rest, complementary work, working days a week, working time in a week) when its condition on the facts of the case holds. An exception that changes a figure is encoded as a guard: 144(3) 170 hours of overtime a year only without consent, 144(4) 230 hours with it; 155(1) 12 hours of daily rest only under even distribution, 155(2) 11 hours under uneven distribution or temporary redistribution. Every rule, guard and measure quotes its words (`wtQuotes`), checked against NPB 14 by `tests/test_lean_quotes.py`. The theorems are in `SlLaw/Audit/ZDR1WorkingTime.lean`. The rule conditions read the facts of the case only through 0/1 thresholds, so `decide` checks finite grids of 0/1 points and a lemma carries the result to every well-formed, deviation-free situation. For `wt_consistent` the grid is built per quantity from the thresholds of the rules on that quantity; the other theorems use the 96 well-formed, deviation-free points of one grid over all the facts of the case.

Proved over the encoding, in every well-formed situation with no deviation flag set:

- `wt_consistent`: no two encoded rules set a floor and a ceiling on the same quantity with the floor above the ceiling. In the encoding only full time carries both a floor (143(4)) and a ceiling (143(1)), as `wt_two_sided` shows, so this check bears on that quantity only; the other results are `wt_coherent` and `wt_complete`.
- `wt_no_dead_rules`: every encoded rule applies in at least one such situation, so the result does not come from rules that never apply.
- `wt_complete`: the encoded rules always put in force a ceiling on yearly overtime (170 hours, 230 with consent, or 0 under 146(2)), a ceiling on the working day (10 hours), a floor on daily rest (12 hours, or 11 under uneven distribution or temporary redistribution) and a floor on weekly rest (24 hours). The weekly-rest conjunct is about the stricter per-week reading of 156(1) kept in the encoding, not about the 14-day average of 156(3).

What this shows: the encoding, as read, has no floor-above-ceiling clash on the stated domain, and since full time is the only quantity with both a floor and a ceiling, that is a check on full time alone. It does not show that the articles are free of conflict: the encoding is a reading, it leaves out every out-of-model site (`wt-out-of-model`), and nothing is claimed for situations with a deviation. Quoted below: 144(4), where the guard on consent keeps the 170-hour and 230-hour yearly ceilings apart.

One rule this finding rests on, `wt.156-1.weeklyRest.atLeast1440.perWeek` (156(1), 24 hours of weekly rest), has two reading-2 records that disagree. Art. 156(3) says the minimum length of the weekly rest "se upošteva kot povprečje v obdobju 14 zaporednih dni" (is taken as an average over 14 consecutive days), so a single 7-day period may have less than 24 hours if the 14-day average reaches it. The encoding keeps a floor of 24 hours in every 7-day period, a stricter reading kept for this pilot by an owner ruling; it is open for the owner to revisit after the two disagreeing second readings (see Before publishing). Until then the two readings stand as an interpretive split, so this finding is `candidate`.

Caveats (from the second readings; not in the encoding):

- Art. 145: work in natural or other disasters "lahko traja, dokler je nujno" and, as read, is not bound by the 144(3) limits. The model has no disaster situation; every result assumes there is none.
- 147(1): complementary work for another employer is allowed only "izjemoma", with the prior consent of the employers and for the listed occupations. As read, when those conditions are not met it is not allowed at all; the encoding only caps it at 8 hours a week for a full-time worker.
- 146(2): `overtimeBan` is a fact of the case: the worker is in one of the first five cases and the conditions under which the cited article (for example 185 or 199) bars overtime are met. Those conditions are not modelled.
- 158(1) may allow the 8-hour daily limit of 152(2) for a night worker on a post with higher risks to be taken as an average over a longer period. There is no deviation flag for it, so 152(2) is encoded as a limit on every day.
- 154(2): the proportional break of a part-time worker is out of model (the text gives no base for the proportion; the first reading took the 30 minutes of 154(1), the second found no formula).
- The weekly couplings count six daily rests beside the weekly rest. The second reading agreed that this is a valid lower bound on the rest a 7-day period must hold. Because it is a lower bound, a coupling can be met where the full rest pattern of a real week would not fit.
- The domain of the working-time theorems is "well-formed and no deviation flag set" (`dom`). Well-formed excludes only a worker under the sixth case of 146(2) (shorter working time under pension, disability, health insurance or other regulations) who works full time. A deviation flag marks a case where a law, collective agreement or contract uses a deviation the text allows (143(2)–(3) full time; 144(3) averaging; 158(2)–(3) averaging of daily or weekly rest; 157 contract). The rule it displaces is then out of force and what replaces it is out of model, so nothing is claimed for those situations.

Readings on record (`data/reading/working-time/`): this finding rests on the 48 rows of `wtQuotes` (every rule, guard, situation measure, deviation flag, definition and coupling of the encoding) (48 ids); 47 of them have a reading-1 and only agreeing reading-2 verdicts. Not agreed: `wt.156-1.weeklyRest.atLeast1440.perWeek` (reading-2: disagree, disagree). For `wt.155-1.dailyRest.atLeast720`, `wt.155-2.dailyRest.atLeast660`, `wt.156-1.weeklyRest.atLeast1440.perWeek` the encoding changed after the first reading-2 (the rest deviation was split into a daily and a weekly flag); the later reading-2 record, from the re-read of the changed rows (`data/reading/questions/wt-rules-delta.md`), is the one that judged the current encoding: `wt.155-1.dailyRest.atLeast720` agree, `wt.155-2.dailyRest.atLeast660` agree, `wt.156-1.weeklyRest.atLeast1440.perWeek` disagree.

Quote:

> Nadurno delo lahko s soglasjem delavca traja tudi preko letne časovne omejitve iz prejšnjega odstavka, vendar skupaj največ 230 ur na leto.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-coherent`: Working-time rules as encoded: the rest floors fit into 24 hours and 7 days

- Basis: reading (proved over the encoding; the encoding is a reading)
- Citation: ZDR-1 Arts. 143–156, couplings from 155(1) and 156(1) (3 couplings)
- Status: candidate

The encoding adds three couplings, each a bound on a sum of quantities in minutes, from the quoted words and the facts that a day has 1440 minutes and seven days 10080:

- 155(1) "v obdobju 24 ur": working day + daily rest ≤ 1440 minutes.
- 156(1), even distribution: full time + weekly overtime + complementary work (hours × 60) + weekly rest + six daily rests ≤ 10080 minutes.
- 156(1), uneven distribution: working time in the week + complementary work (hours × 60) + weekly rest + six daily rests ≤ 10080 minutes.

Proved over the encoding, in every well-formed situation with no deviation flag set:

- `wt_coherent`: whatever the employer picks within the encoded ceilings, the encoded floors on daily and weekly rest can still be given so that all three couplings hold. For example, a 10-hour day and 12 hours of daily rest give 600 + 720 = 1320 ≤ 1440; 40 hours of full time, 8 of overtime and 8 of complementary work with 24 hours of weekly rest and six 12-hour daily rests give 3360 + 1440 + 4320 = 9120 ≤ 10080.
- `wt_compliable` (a weaker sanity check): some choice of all quantities meets every encoded limit and every coupling.

What this shows: the encoded figures, as read, do not squeeze the encoded rest floors out of a day or a week. It is not a statement that the articles are coherent. The break floor (154(1)) and the minimum of four working days (148(5)) are not in any coupling, so the theorem says nothing about them fitting. A quantity with no limit in a situation is set to 0 in the check (`wt-unlimited`). The even-week coupling uses the full time in force (up to 40 hours) also for a part-time worker, which can only make it harder to meet.

One rule this finding rests on, `wt.156-1.weeklyRest.atLeast1440.perWeek` (156(1), 24 hours of weekly rest), has two reading-2 records that disagree. Art. 156(3) says the minimum length of the weekly rest "se upošteva kot povprečje v obdobju 14 zaporednih dni" (is taken as an average over 14 consecutive days), so a single 7-day period may have less than 24 hours if the 14-day average reaches it. The encoding keeps a floor of 24 hours in every 7-day period, a stricter reading kept for this pilot by an owner ruling; it is open for the owner to revisit after the two disagreeing second readings (see Before publishing). Until then the two readings stand as an interpretive split, so this finding is `candidate`. Coherence holds a fortiori for the averaged rule of 156(3), as a reading: a 14-day average of 24 hours asks no more of a given week than a 24-hour floor in every week, and a stricter floor only makes coherence harder. The averaged rule itself is not encoded.

Caveats (from the second readings; not in the encoding):

- Art. 145: work in natural or other disasters "lahko traja, dokler je nujno" and, as read, is not bound by the 144(3) limits. The model has no disaster situation; every result assumes there is none.
- 147(1): complementary work for another employer is allowed only "izjemoma", with the prior consent of the employers and for the listed occupations. As read, when those conditions are not met it is not allowed at all; the encoding only caps it at 8 hours a week for a full-time worker.
- 146(2): `overtimeBan` is a fact of the case: the worker is in one of the first five cases and the conditions under which the cited article (for example 185 or 199) bars overtime are met. Those conditions are not modelled.
- 158(1) may allow the 8-hour daily limit of 152(2) for a night worker on a post with higher risks to be taken as an average over a longer period. There is no deviation flag for it, so 152(2) is encoded as a limit on every day.
- 154(2): the proportional break of a part-time worker is out of model (the text gives no base for the proportion; the first reading took the 30 minutes of 154(1), the second found no formula).
- The weekly couplings count six daily rests beside the weekly rest. The second reading agreed that this is a valid lower bound on the rest a 7-day period must hold. Because it is a lower bound, a coupling can be met where the full rest pattern of a real week would not fit.
- The domain of the working-time theorems is "well-formed and no deviation flag set" (`dom`). Well-formed excludes only a worker under the sixth case of 146(2) (shorter working time under pension, disability, health insurance or other regulations) who works full time. A deviation flag marks a case where a law, collective agreement or contract uses a deviation the text allows (143(2)–(3) full time; 144(3) averaging; 158(2)–(3) averaging of daily or weekly rest; 157 contract). The rule it displaces is then out of force and what replaces it is out of model, so nothing is claimed for those situations.

Readings on record (`data/reading/working-time/`): this finding rests on the 48 rows of `wtQuotes` (every rule, guard, situation measure, deviation flag, definition and coupling of the encoding) (48 ids); 47 of them have a reading-1 and only agreeing reading-2 verdicts. Not agreed: `wt.156-1.weeklyRest.atLeast1440.perWeek` (reading-2: disagree, disagree). For `wt.155-1.dailyRest.atLeast720`, `wt.155-2.dailyRest.atLeast660`, `wt.156-1.weeklyRest.atLeast1440.perWeek` the encoding changed after the first reading-2 (the rest deviation was split into a daily and a weekly flag); the later reading-2 record, from the re-read of the changed rows (`data/reading/questions/wt-rules-delta.md`), is the one that judged the current encoding: `wt.155-1.dailyRest.atLeast720` agree, `wt.155-2.dailyRest.atLeast660` agree, `wt.156-1.weeklyRest.atLeast1440.perWeek` disagree.

Quote:

> Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena, pravico do počitka v trajanju najmanj 24 neprekinjenih ur.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-out-of-model`: Working-time and leave rules left out of the encoding (Arts. 142–165)

- Basis: reading (a reading of the text, the reconciled inventory; nothing in it is proved)
- Citation: ZDR-1 Arts. 142–165 (51 out-of-model entries)
- Status: candidate

The reconciled inventory of Arts. 142–165 (`data/reading/working-time/inventory.jsonl`, reader `reconciled`) marks 51 entries as out of model: rules this pilot does not encode as a fixed limit on totals in a case (see the Reason column). They are not in the encoding, so no theorem in the other `wt-*` findings covers them. Reasons: procedural 15, deviation 11, schedule 11, open-standard 7, average 4, other 3. `deviation`: a law, collective agreement or contract may provide otherwise; `average`: stated as an average over a reference period; `schedule`: a time window or order; `open-standard`: an open-textured standard; `procedural`: a duty of procedure or form; `other`: as stated.

The inventory was read twice, independently. For 28 of these entries the two readings classified the site differently (sites 143(2), 143(3), 144(1), 144(2), 144(3), 144(4), 145, 148(4), 148(6), 148(7), 149(2), 150(1), 151(4), 154(2), 156(2), 158(1), 158(2), 158(3), 158(5), 160(1), 161(2), 162(3), 162(4), 162(5), 163(3), 163(4)); the project owner reconciled them by recorded rulings. The `agree` record on `wt-inventory` accepts the reconciled list; it is not a further independent reading. So this finding stays `candidate` while the two readings differ on any listed entry, although that record is agreed.

Figures in the last column are the ones the reconciled entry's notes state; where the column is empty, any figure is in the quote.

| Site | Reason | Quote | Figure stated in the reading's notes |
|---|---|---|---|
| 142.a(2) | procedural | O sprejetih ukrepih mora delodajalec pisno obvestiti delavce |  |
| 142.a(4) | procedural | Svet delavcev oziroma delavski zaupnik mora podati mnenje v roku osmih dni |  |
| 142.a(5) | procedural | mora o vsebini ukrepov delodajalec pred njihovim sprejetjem obvestiti delavce |  |
| 143(2) | deviation | Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden. | full-time ≥ 36 h/week if a law or collective agreement shortens full time (out-of-model deviation) |
| 143(3) | deviation | za delovna mesta, pri katerih obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare, polni delovni čas, ki traja manj kot 36 ur na teden |  |
| 144(1) | open-standard | Delavec je dolžan na zahtevo delodajalca opravljati delo preko polnega delovnega časa – nadurno delo: |  |
| 144(2) | procedural | Delodajalec mora delavcu nadurno delo odrediti v pisni obliki praviloma pred začetkom dela. |  |
| 144(3) | average | Dnevna, tedenska in mesečna časovna omejitev se lahko upošteva kot povprečna omejitev v obdobju, določenem z zakonom ali kolektivno pogodbo, in ne sme biti daljše od šestih mesecev. | averaging reference period ≤ 6 months |
| 144(4) | procedural | V primeru vsakokratne odreditve nadurnega dela, ki presega 170 ur na leto, mora delodajalec pridobiti pisno soglasje delavca. |  |
| 145 | open-standard | Tako delo lahko traja, dokler je nujno, da se rešijo človeška življenja, obvaruje zdravje ljudi ali prepreči materialna škoda. |  |
| 146(1) | open-standard | Nadurno delo po 144. členu tega zakona se ne sme uvesti, če je delo možno opraviti v polnem delovnem času z ustrezno organizacijo in delitvijo dela |  |
| 147(2) | procedural | je obvezna sestavina pogodbe o zaposlitvi po prejšnjem odstavku |  |
| 148(1) | schedule | Razporeditev in pogoji za začasno prerazporeditev delovnega časa se določijo s pogodbo o zaposlitvi v skladu z zakonom in kolektivno pogodbo. |  |
| 148(2) | procedural | Pred začetkom koledarskega oziroma poslovnega leta delodajalec določi letni razpored delovnega časa |  |
| 148(3) | procedural | mu mora delodajalec, upoštevaje potrebe delovnega procesa, pisno utemeljiti svojo odločitev najkasneje v 15 dneh |  |
| 148(4) | procedural | Delodajalec mora pisno obvestiti delavce o začasni prerazporeditvi delovnega časa najmanj en dan pred razporeditvijo delovnega časa | notice of temporary redistribution ≥ 1 day in advance |
| 148(6) | open-standard | Zaradi narave ali organizacije dela ali potreb uporabnikov je delovni čas lahko neenakomerno razporejen. |  |
| 148(7) | average | se upošteva polni delovni čas kot povprečna delovna obveznost v obdobju, ki ne sme biti daljše od šest mesecev | averaging reference period ≤ 6 months |
| 148(9) | procedural | ga mora delodajalec enkrat letno obvestiti o izrabi delovnega časa |  |
| 149(2) | other (ceiling on credited length of service, not a working-time quantity) | Skupna delovna doba v koledarskem letu ne sme presegati 12 mesecev. | credited service ≤ 12 months per calendar year |
| 150(1) | schedule | Kot nočno delo se šteje delo v času med 23. in šesto uro naslednjega dne. |  |
| 150(1) | schedule | se šteje za nočno delo osem nepretrganih ur v času med 22. in sedmo uro naslednjega dne |  |
| 150(2) | procedural | Delodajalec mora na zahtevo inšpektorata za delo posredovati podatke o nočnem delu delavcev |  |
| 151(2) | procedural | ga mora delodajalec zaposliti na ustrezno delo podnevi |  |
| 151(4) | schedule | Pri tem sme delavec ene izmene delati ponoči najdlje en teden. |  |
| 151(4) | schedule | sme delavec delati ponoči daljše časovno obdobje le, če s takim delom izrecno pisno soglaša |  |
| 152(1) | average | Delovni čas nočnega delavca ne sme v obdobju štirih mesecev trajati povprečno več kot osem ur na dan. |  |
| 153 | procedural | Delodajalec se mora pred uvedbo nočnega dela, če se nočno delo redno opravlja z nočnimi delavci pa najmanj enkrat letno, posvetovati s sindikati |  |
| 154(2) | other (proportional entitlement, base not stated) | Delavec, ki dela krajši delovni čas v skladu s 65. ali 67. členom tega zakona, vendar najmanj štiri ure na dan, ima pravico do odmora med dnevnim delovnim časom v sorazmerju s časom, prebitim na delu. |  |
| 154(3) | other (proportional entitlement, depends on daily schedule) | Dolžina odmora se v primeru neenakomerne razporeditve ali začasne prerazporeditve delovnega časa določi sorazmerno dolžini dnevnega delovnega časa. |  |
| 154(4) | schedule | Odmor se lahko določi šele po eni uri dela in najkasneje eno uro pred koncem delovnega časa. |  |
| 156(2) | schedule | se mu zagotovi tedenski počitek na kakšen drug dan v tednu |  |
| 156(3) | average | Minimalno trajanje tedenskega počitka, določeno v prvem odstavku tega člena, se upošteva kot povprečje v obdobju 14 zaporednih dni. |  |
| 157 | deviation | Delavec in delodajalec lahko v pogodbi o zaposlitvi drugače, ne glede na določbe tega zakona, uredita delovni čas, nočno delo, odmor, dnevni in tedenski počitek |  |
| 157 | deviation | če delovnega časa ni mogoče vnaprej razporediti oziroma če si delavec lahko razporeja delovni čas samostojno in če sta mu zagotovljena varnost in zdravje pri delu. |  |
| 158(1) | deviation | se lahko določi, da se časovna omejitev dnevne delovne obveznosti nočnega delavca, določena s 152. členom tega zakona, upošteva kot povprečna omejitev v obdobju, daljšem kot štiri mesece, vendar ne daljšem kot šest mesecev | extended night-work averaging period > 4 and ≤ 6 months |
| 158(2) | deviation | se dnevni in tedenski počitek v povprečnem minimalnem trajanju, kot ga določa zakon, v primerih izmenskega dela zagotavlja v določenem daljšem časovnem obdobju, vendar ne daljšem kot šest mesecev | rest averaging period for shift work ≤ 6 months |
| 158(3) | deviation | se lahko z zakonom ali kolektivnimi pogodbami na ravni dejavnosti določi, da se dnevni ali tedenski počitek v povprečnem minimalnem trajanju, kot je določen z zakonom, zagotavlja v določenem daljšem časovnem obdobju, ki ne sme biti daljše od šest mesecev | averaging period ≤ 6 months |
| 158(4) | open-standard | kjer narava dela zahteva stalno prisotnost |  |
| 158(5) | deviation | upošteva polni delovni čas po sedmem odstavku 148. člena tega zakona kot povprečna delovna obveznost v obdobju, ki ne sme biti daljše od 12 mesecev | extended full-time averaging period ≤ 12 months |
| 160(1) | deviation | Daljše trajanje letnega dopusta, kot je določeno v prejšnjem členu, se lahko določi s kolektivno pogodbo ali pogodbo o zaposlitvi. |  |
| 160(2) | procedural | Delodajalec je dolžan delavce najkasneje do 31. marca pisno obvestiti o odmeri letnega dopusta za tekoče koledarsko leto. |  |
| 161(2) | deviation | mu je vsak delodajalec dolžan zagotoviti izrabo sorazmernega dela letnega dopusta |  |
| 162(2) | procedural | Delodajalec lahko zahteva od delavca, da planira izrabo najmanj dveh tednov letnega dopusta za tekoče koledarsko leto. |  |
| 162(3) | schedule | preostanek letnega dopusta pa v dogovoru z delodajalcem do 30. junija naslednjega leta |  |
| 162(4) | schedule | do 31. marca leta, ki sledi letu, v katerega je možen prenos letnega dopusta v skladu s prejšnjim odstavkom |  |
| 162(5) | deviation | Delavec, ki dela v tujini, lahko v celoti izrabi letni dopust do konca naslednjega koledarskega leta, če je tako določeno s kolektivno pogodbo, ki zavezuje delodajalca. |  |
| 163(1) | open-standard | Letni dopust se izrablja upoštevaje potrebe delovnega procesa ter možnosti za počitek in rekreacijo delavca ter upoštevaje njegove družinske obveznosti. |  |
| 163(2) | schedule | Starši šoloobveznih otrok imajo pravico izrabiti najmanj teden dni letnega dopusta v času šolskih počitnic. |  |
| 163(3) | schedule | Delavec ima pravico izrabiti en dan letnega dopusta na tisti dan, ki ga sam določi, o čemer mora obvestiti delodajalca najkasneje tri dni pred izrabo. | 1 day of the worker's choosing; notice to employer ≥ 3 days before |
| 163(4) | open-standard | če bi odsotnost delavca resneje ogrozila delovni proces |  |

Readings on record (`data/reading/working-time/`): this finding rests on the inventory record `wt-inventory` (1 id); 1 of them has a reading-1 and only agreeing reading-2 verdicts.

Quote:

> Minimalno trajanje tedenskega počitka, določeno v prvem odstavku tega člena, se upošteva kot povprečje v obdobju 14 zaporednih dni.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-unlimited`: Two quantities in the weekly couplings have no encoded limit in some situations

- Basis: reading (proved over the encoding; the encoding is a reading)
- Citation: ZDR-1 Arts. 147(1), 148(6), 156(1)
- Status: candidate

Proved over the encoding (`wt_uncapped`, and `wt_uncapped_iff` for every situation): of the seven quantities that enter a coupling, exactly two have, in some well-formed, deviation-free situation, neither a ceiling nor a floor in force:

- `complementary` (147(1), work for another employer): capped at 8 hours a week only for a worker who works full time; nothing in the encoding limits it for a part-time worker.
- `weekWork` (148(6), working time in a week): capped at 56 hours only under uneven distribution or temporary redistribution; nothing in the encoding limits it under even distribution.

In those situations `wt_coherent` sets the quantity to 0, so the weekly couplings are checked without it (see `wt-coherent`).

Both were put to a second reading (records `wt-fault-1` and `wt-fault-2` in `data/reading/working-time/faults.jsonl`, questions in `data/reading/questions/`). Both were read as encoding gaps:

- `complementary`: a part-time worker's work for several employers falls under Art. 66, outside Arts. 142–165, not under 147(1). The second reading takes 66(1), "Delavec lahko sklene pogodbo o zaposlitvi za krajši delovni čas z več delodajalci in tako doseže polni delovni čas, določen z zakonom.", as the likely bound: the contracts together reach the statutory full time (at most 40 hours, 143(1)). It notes that the words are a permission ("lahko … doseže"), not an express prohibition, and that whether rest is counted across employers may depend on case law. Art. 66 is outside the pilot and is not encoded.
- `weekWork`: under even distribution the week is full time (at most 40 hours, 143(1)) plus overtime (at most 8 hours a week, 144(3)), both capped, and the coupling `wt.c.156-1.weekFullTime` already covers that case; `weekWork` is meaningful only under uneven distribution. The second reading adds that the weekly overtime limit may be averaged over up to six months (a deviation, out of model) and that Art. 145 work has no numeric limit.

No conflict in the law is claimed. Both points are gaps of the encoding, recorded as checks to review.

One rule this finding rests on, `wt.156-1.weeklyRest.atLeast1440.perWeek` (156(1), 24 hours of weekly rest), has two reading-2 records that disagree. Art. 156(3) says the minimum length of the weekly rest "se upošteva kot povprečje v obdobju 14 zaporednih dni" (is taken as an average over 14 consecutive days), so a single 7-day period may have less than 24 hours if the 14-day average reaches it. The encoding keeps a floor of 24 hours in every 7-day period, a stricter reading kept for this pilot by an owner ruling; it is open for the owner to revisit after the two disagreeing second readings (see Before publishing). Until then the two readings stand as an interpretive split, so this finding is `candidate`.

Caveats: Art. 145 (disaster work, no numeric limit) and the conditions of 147(1) are outside the model, as in `wt-coherent`. The domain of the working-time theorems is "well-formed and no deviation flag set" (`dom`). Well-formed excludes only a worker under the sixth case of 146(2) (shorter working time under pension, disability, health insurance or other regulations) who works full time. A deviation flag marks a case where a law, collective agreement or contract uses a deviation the text allows (143(2)–(3) full time; 144(3) averaging; 158(2)–(3) averaging of daily or weekly rest; 157 contract). The rule it displaces is then out of force and what replaces it is out of model, so nothing is claimed for those situations.

Readings on record (`data/reading/working-time/`): this finding rests on the 48 rows of `wtQuotes` (every rule, guard, situation measure, deviation flag, definition and coupling of the encoding) and the two second readings `wt-fault-1`, `wt-fault-2`, whose verdict (`encoding-gap`) is not an agreement (50 ids); 47 of them have a reading-1 and only agreeing reading-2 verdicts. Not agreed: `wt.156-1.weeklyRest.atLeast1440.perWeek` (reading-2: disagree, disagree); `wt-fault-1` (reading-2: encoding-gap); `wt-fault-2` (reading-2: encoding-gap). For `wt.155-1.dailyRest.atLeast720`, `wt.155-2.dailyRest.atLeast660`, `wt.156-1.weeklyRest.atLeast1440.perWeek` the encoding changed after the first reading-2 (the rest deviation was split into a daily and a weekly flag); the later reading-2 record, from the re-read of the changed rows (`data/reading/questions/wt-rules-delta.md`), is the one that judged the current encoding: `wt.155-1.dailyRest.atLeast720` agree, `wt.155-2.dailyRest.atLeast660` agree, `wt.156-1.weeklyRest.atLeast1440.perWeek` disagree.

Quote:

> Delavec, ki dela polni delovni čas, sme izjemoma skleniti pogodbo o zaposlitvi s krajšim delovnim časom z drugim delodajalcem, vendar največ za osem ur na teden

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-leave-floor`: Annual leave as encoded: at least 20 working days, with room for a two-week part

- Basis: reading (proved over the encoding; the encoding is a reading)
- Citation: ZDR-1 Arts. 159(2)–(4), 160(4)–(5), 162(1)
- Status: agreed

Leave is encoded as functions in working days (`SlLaw/Rules/ZDR1/Leave.lean`), not as grid rules. Proved over the encoding, for a worker with a 5-day week:

- `leave_floor_ge_20`: the encoded minimum annual leave is at least 20 working days (159(2), four weeks), whatever the 159(3) category and the number of children under 15 (159(4)).
- `leave_parts_fit`: the encoded minimum annual leave always has room for one part of at least two weeks, 10 working days (162(1)).

Figures as encoded, checked by `decide` examples: four weeks are 20 working days for a 5-day week and 24 for a 6-day week (159(2), 160(4), 160(5)); the 159(3) categories add 3 days once, even if several apply (as read: the text does not add them up); each child under 15 adds 1 day (159(4)); proportional leave is 1/12 per month of employment, half a day or more rounded up (161(1), 161(3)), so 6 months of a 20-day leave give 10 days and 3 months give 5.

Limits: the two theorems are for a 5-day week (a 6-day week only has examples). Leave has floors only; 160(1) lets a collective agreement or contract set longer leave. `leave_parts_fit` is about full-year leave; proportional leave under 161(1) is outside it (see `wt-fault-4`).

Readings on record (`data/reading/working-time/`): this finding rests on the rows of `leaveQuotes` the two theorems use: `leave.159-2.fourWeeks`, `leave.159-2.weeksToDays`, `leave.160-4.workingDays`, `leave.160-5.dayCounts`, `leave.159-3.category`, `leave.159-3.plus3`, `leave.159-4.perChild`, `leave.162-1.longestPart` (8 ids); 8 of them have a reading-1 and only agreeing reading-2 verdicts.

Quote:

> Letni dopust v posameznem koledarskem letu ne sme biti krajši kot štiri tedne, ne glede na to, ali dela delavec polni delovni čas ali krajši delovni čas od polnega.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-fault-3`: Art. 165: seven-day yearly total of paid personal absence against at least one day per event

- Basis: reading (the figures are encoded and their interaction is shown by a Lean example; whether it is a real conflict is a reading)
- Citation: ZDR-1 Art. 165
- Status: candidate

Art. 165 gives a yearly total, "Delavec ima pravico do plačane odsotnosti z dela do skupaj največ sedem delovnih dni v posameznem koledarskem letu zaradi osebnih okoliščin.", and, "Za vsak posamezni primer" of the listed personal circumstances, a minimum: "ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan". Encoded as `maxPaidAbsenceDays = 7` and `minPaidAbsencePerEvent = 1`. A Lean example in `SlLaw/Rules/ZDR1/Leave.lean`, proved by `decide`, shows 8 × 1 = 8 > 7: with eight qualifying events in one calendar year, the per-event minimums add up to more than the yearly total. The encoding does not say which figure governs.

Second reading (record `wt-fault-3` in `data/reading/working-time/faults.jsonl`, verdict `candidate`): the situation is real, though rare, since the listed events can repeat in one year (for example several deaths in the family, or several children starting the first grade). The text does not say which figure governs when the per-event minimums add up to more than seven days. The order of the sentences suggests that the per-event right works inside the yearly total, but the text does not say so, and no other article of ZDR-1 settles it. 9(2) lets a contract or collective agreement grant more, but does not settle the statutory default.

This is a candidate for legal review, not an established conflict. How it resolves may depend on collective agreements or case law outside ZDR-1.

Readings on record (`data/reading/working-time/`): this finding rests on the three 165 rows of `leaveQuotes` and the second reading `wt-fault-3`, whose verdict (`candidate`) is not an agreement (4 ids); 3 of them have a reading-1 and only agreeing reading-2 verdicts. Not agreed: `wt-fault-3` (reading-2: candidate).

Quote:

> Delavec ima pravico do plačane odsotnosti z dela do skupaj največ sedem delovnih dni v posameznem koledarskem letu zaradi osebnih okoliščin. Za vsak posamezni primer - lastne poroke, - smrti zakonca ali zunajzakonskega partnerja ali smrti otroka, posvojenca ali otroka zakonca ali zunajzakonskega partnerja, - smrti staršev – oče, mati, zakonec ali zunajzakonski partner starša, posvojitelj, - hujše nesreče, ki zadane delavca, - spremstva otroka, učenca prvega razreda, v šolo na prvi šolski dan, ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## `wt-fault-4`: Proportional leave under two weeks against "izrabiti najmanj dva tedna" (Arts. 161, 162)

- Basis: reading (the figures are encoded and their interaction is shown by a Lean example; whether it is a real conflict is a reading)
- Citation: ZDR-1 Arts. 161(1), 161(3), 162(1), 162(3)
- Status: candidate

Under 161(1), a worker employed for part of a calendar year has a right to "1/12 letnega dopusta za vsak mesec zaposlitve", rounded under 161(3). 162(1) says "Letni dopust je mogoče izrabiti v več delih, s tem, da mora en del trajati najmanj dva tedna." and 162(3): "…delavec pa je dolžan do konca tekočega koledarskega leta izrabiti najmanj dva tedna". A Lean example in `SlLaw/Rules/ZDR1/Leave.lean`, proved by `decide`, shows that three months of a 20-day leave give 5 days (`proRataDays 20 3 = 5`), fewer than the 10 working days of two weeks for a 5-day week.

Second reading (record `wt-fault-4` in `data/reading/working-time/faults.jsonl`, verdict `candidate`): the situation is real. 162(1) and 162(3) are stated for "letni dopust" in general, and the text does not exclude proportional leave from them; 162(6) and 131(4) deal with proportional leave without adjusting the two-week figures. For 162(1) the question may not arise: the two-week part applies when leave is used "v več delih", so a 5-day entitlement used at once may fall outside it (a reading, not express text). For 162(3) the text does not resolve it: the duty to use at least two weeks by the end of the year cannot be met when the whole entitlement is shorter, and nothing in ZDR-1 scales the figure. The natural answer (use the whole entitlement) rests on general principles, not on the text.

This is a candidate for legal review, not an established conflict.

Readings on record (`data/reading/working-time/`): this finding rests on the 159(2), 161 and 162 rows of `leaveQuotes` that the example uses and the second reading `wt-fault-4`, whose verdict (`candidate`) is not an agreement (6 ids); 5 of them have a reading-1 and only agreeing reading-2 verdicts. Not agreed: `wt-fault-4` (reading-2: candidate).

Quote:

> Delodajalec je dolžan delavcu zagotoviti izrabo letnega dopusta v tekočem koledarskem letu, delavec pa je dolžan do konca tekočega koledarskega leta izrabiti najmanj dva tedna, preostanek letnega dopusta pa v dogovoru z delodajalcem do 30. junija naslednjega leta.

Source: PIS NPB 14 (347057165) sha256 8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6; ZDR-1, Uradni list RS, št. 21/13 with amendments.

## Before publishing

- [ ] Owner sign-off on each finding.
- [ ] Check every quote and citation against the Uradni list RS: ZDR-1 (Uradni list RS, št. 21/13 with amendments), PZ-F (Uradni list RS, št. 33/16) and ZDR-1A (Uradni list RS, št. 52/16).
- [ ] Lawyer review of every finding whose basis is `reading` or that relies on a reading.
- [ ] Owner to revisit the pilot ruling on the weekly rest of 156(1) after the two disagreeing second readings: keep the stricter per-week floor, or model the 14-day average of 156(3) (`wt-consistent`, `wt-coherent`, `wt-unlimited`).
