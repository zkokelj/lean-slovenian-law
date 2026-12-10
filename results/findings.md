# ZDR-1 audit: findings (NPB 14)

Informational check, not legal advice. NPB is unofficial; only Uradni list RS is authoritative.

An automated check of the unofficial consolidated text of the Employment Relationships Act (Zakon o delovnih razmerjih, ZDR-1). The text was parsed from the PIS JSON, internal references were extracted with Python, and facts about the extracted data were checked in Lean 4.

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

## Before publishing

- [ ] Owner sign-off on each finding.
- [ ] Check every quote and citation against the Uradni list RS: ZDR-1 (Uradni list RS, št. 21/13 with amendments), PZ-F (Uradni list RS, št. 33/16) and ZDR-1A (Uradni list RS, št. 52/16).
- [ ] Lawyer review of every finding whose basis is `reading` or that relies on a reading.
