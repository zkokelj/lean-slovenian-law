# data/

Raw files downloaded on 10 Dec 2026 during research. Nothing here was modified.

## raw/

| File | What it is | Fetched with |
|---|---|---|
| `zdr1_register.json` | PIS register entry for Zakon o delovnih razmerjih (ZDR-1), PIS id `ZAKO5944`: title, abbreviation, Uradni list citation, dates, the list of NPB versions with text ids (`besedilo.npbVerzije`) | `curl -s -o data/raw/zdr1_register.json https://pisrs.si/api/rezultat/zbirka/id/ZAKO5944` |
| `zdr1_npb14.json` | ZDR-1 unofficial consolidated text no. 14 (NPB 14), as a list of 1,596 elements `{id, vsebina, struktura, css}` under `data` | `curl -s -o data/raw/zdr1_npb14.json https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/347057165` |

sha256 at packaging time:

```
4a2d542d39cbde2bfc1f34a6866c7b60e0823aec7ab800efad9b0cd31b7c5a0f  zdr1_register.json
8458c5802e61033d376c4230991434e4e3eb3e2a8c1313638feed9f0781f54b6  zdr1_npb14.json
```

Both endpoints are the internal JSON behind the pisrs.si website; they answered without a token on 10 Dec 2026. The documented PISRS API needs a token (https://pisrs.si/swagger/navodila). To refresh, re-run the commands; if PIS publishes a newer NPB, the text id changes and the register entry lists it.

NPB text ids from the register entry (`besedilo.npbVerzije`):

| Label | Text id |
|---|---|
| Osnovni | 11435208 |
| NPB 1 | 11468167 |
| NPB 2 | 10924029 |
| NPB 3 | 19994516 |
| NPB 4 | 5175139 |
| NPB 5 | 9622413 |
| NPB 6 | 10304873 |
| NPB 7 | 10012957 |
| NPB 8 | 9904696 |
| NPB 9 | 5259536 |
| NPB 10 | 9708994 |
| NPB 11 | 9788393 |
| NPB 12 | 19985789 |
| NPB 13 | 9350787 |
| NPB 14 | 347057165 |

### Element types in `zdr1_npb14.json`

`odstavek` 714, `clen` 476, `alinea_za_odstavkom` 212, `stevilcna_tocka` 99, `oddelek` 35, `odsek` 20, `pododdelek` 14, `napaka` 12, `poglavje` 10, `naslov` 2, `opozorilo` 1, `npb` 1.

- 243 article-number lines (6 of them, Arts. 218–223, with inline `<div>(prenehal veljati)</div>`).
- 158 internal references `N. člen… tega zakona`, all resolving (naive research count; superseded by "Reference counts, NPB 14" below).
- 101 relative references "prejšnji odstavek/člen" (naive research count; superseded below).
- `napaka` elements can hold real trailing sentences (Art. 94(2), 94(3)); don't drop them.

## Further acts (data/raw/, saved 2026-12-11)

The register entry and the latest consolidated text of four more acts. On 11 Dec 2026 pisrs.si answered `curl` with HTTP 407 (from its own Apache server, for every page). The files were fetched in the owner's Chrome session from the same `/api/rezultat/...` URLs, bundled into one download with the sha256 of each response computed in the browser, and unpacked here; the unpacked bytes match those digests. sha256 of every file is in `raw/SHA256SUMS`; `tests/test_pinned.py` checks that each text id is listed under its label in the register entry.

| Act | PIS id | Register file | Text | Text id | Elements |
|---|---|---|---|---|---|
| Zakon o varstvu potrošnikov (ZVPot-1), Uradni list RS, št. 130/22 in 1799/26 | `ZAKO7054` | `zvpot1_register.json` | Osnovni (`zvpot1_osnovni_10337714.json`) | 10337714 | 1,830 |
| ZVPot-1 | `ZAKO7054` | | NPB 1 (`zvpot1_npb01_662020552.json`), start of use 2026-12-12 | 662020552 | 2,017 |
| Zakon o gospodarskih družbah (ZGD-1) | `ZAKO4291` | `zgd1_register.json` | NPB 24 (`zgd1_npb24_603422892.json`), start of use 2026-07-24 | 603422892 | 6,164 |
| Zakon o pravdnem postopku (ZPP) | `ZAKO1212` | `zpp_register.json` | NPB 30 (`zpp_npb30_161587001.json`) | 161587001 | 2,261 |
| Obligacijski zakonik (OZ) | `ZAKO1263` | `oz_register.json` | NPB 4 (`oz_npb04_4903572.json`) | 4903572 | 4,769 |

ZVPot-1 NPB 1 (with ZVPot-1A) applies from 12 Dec 2026, so the original text, in force on the day of saving, is kept as well. Older versions are not saved; fetch them only when a finding needs the history. Uradni list citations are in each register entry (`evidencniPodatki.citat`).

Parser quirks found in these texts (handled in `tools/sltools/parse.py`, tested in `tests/test_parse.py`):

- The title can stand on the header line ("14. člen (označevanje in upoštevanje cen)", ZVPot-1), in the next element tagged `clen`, `del` or `napaka`, or, in OZ, in a `clen` element without parentheses *before* the header ("Uporaba tega zakonika", then "1. člen"). ZPP articles mostly have no title.
- Status markers: "(prenehal veljati)", "(črtan)" (also inside a `napaka` element, ZPP Art. 121) and "(razveljavljen)" (OZ Art. 184, annulled by the Ustavno sodišče; Lean status `annulled`).
- A letter before the number is a separate article inserted next to that one: "a11. člen" (ZZVN) stands before Art. 11, "a165.a člen" (ZKP) before Art. 165.a; four stand after it (ZIZ: 42.b, a42.b, 42.c). The letter stays in the id (`a165.a`); 38 articles have one.
- Lettered headers with a space or a letter before the dot: "25. a člen" (ZLPP), "5a. člen" (ZPOPSR). The id has the usual spelling (`25.a`).
- An article is also not in force when each of its paragraphs is a status marker (ZVCP-1), or when the marker is doubled (ZPlaP), "(črta)" (ZDavP-2 Art. 150), lacks its bracket (ZS Art. 23) or follows the title (ZISDU-3 Art. 380).
- Suffixes of two or three letters: ZGD-1 Art. 70.da, ZKZ Art. 3.eaa. A reference range may end in a lettered article ("579. do 673.a", ZGD-1 Art. 281.b); it is expanded in document order.
- Items also come as `alinea` and `crkovna_tocka`; `tabela` text is kept as trailing text.
- OZ calls itself "zakonik": internal references end in "tega zakonika". The body of OZ has no numbered internal reference; it uses relative ones ("prejšnji člen").
- Text inside »…« is new wording for another act (an amending article) or, in the notes at the end, a quotation of an earlier act; it is kept as text, is never taken for an article (OZ notes quote Arts. 1060–1062), and its references are not internal ones.
- Notes after the last article (amending acts' transitional provisions) are still attached to the last article.

Article counts: ZVPot-1 NPB 1 266, ZGD-1 NPB 24 843, ZPP NPB 30 554, OZ NPB 4 1,060. Lean data is generated for all four (`SlLaw/Gen/<act>/`, theorems in `SlLaw/Audit/<act>.lean`). For ZGD-1, ZPP and OZ the generator also writes the index of each cited article (`<act>RefTargets`), so the kernel checks one lookup per reference (`SlLaw/Kernel/Refs.lean`). Not yet reviewed: ZGD-1 Art. 695(6) cites Art. 244, which is struck (`zgd1_refs_to_not_in_force`); the other hit, 281.b → 579.a, comes only from the range "579. do 673.a".

## Core acts (data/acts.json, saved 2026-12-11)

57 acts, fetched the same way as the four above (owner's Chrome session, one bundle, sha256 per response checked on unpacking; 1.5 s between requests). For each act `data/acts.json` records the PIS id, title, register file, the text file and its NPB label and text id, and PIS's start-of-use date where given; the text is the highest-numbered NPB in the register entry. One of them starts later than the day of saving: ZKP NPB 46 (2027-01-01). `tests/test_pinned.py::test_corpus_manifest` checks each text against its register entry. PIS ids were checked against the register title; ZPOmK-2, ZTFI-1 and ZZK-1 were found through `/api/rezultat/zbirka/sop/<SOP>` with the Uradni list SOP number. The other 36 (added later the same day) were found with the PIS quick search in the browser (abbreviation, title ending "(<abbr>)"), and only those PIS marks "Veljaven predpis" were kept.

The NPB of an act whose original transitional and final provisions are reproduced in the notes (ZUS-1, SPZ, OZ, ZPIZ-2, …) quotes them inside »…«; they are not counted as articles of the body.

## NPB history (data/raw/npb/)

The original text and NPB 1–13 of ZDR-1, saved by the owner from the browser on 2026-12-10 from `https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/<id>` (one file per text id). Fetching the same URLs with `curl` via the sandbox proxy failed, so they were saved by hand. Each file has the same shape as `zdr1_npb14.json` (`{"data": [...], "error": null}`, more than 1,000 elements). NPB 14 is `raw/zdr1_npb14.json` above. sha256 of every file is in `raw/SHA256SUMS` (paths relative to `data/raw/`) and checked by `tests/test_pinned.py`.

| Label | Text id | File |
|---|---|---|
| Osnovni | 11435208 | `npb/zdr1_osnovni_11435208.json` |
| NPB 1 | 11468167 | `npb/zdr1_npb01_11468167.json` |
| NPB 2 | 10924029 | `npb/zdr1_npb02_10924029.json` |
| NPB 3 | 19994516 | `npb/zdr1_npb03_19994516.json` |
| NPB 4 | 5175139 | `npb/zdr1_npb04_5175139.json` |
| NPB 5 | 9622413 | `npb/zdr1_npb05_9622413.json` |
| NPB 6 | 10304873 | `npb/zdr1_npb06_10304873.json` |
| NPB 7 | 10012957 | `npb/zdr1_npb07_10012957.json` |
| NPB 8 | 9904696 | `npb/zdr1_npb08_9904696.json` |
| NPB 9 | 5259536 | `npb/zdr1_npb09_5259536.json` |
| NPB 10 | 9708994 | `npb/zdr1_npb10_9708994.json` |
| NPB 11 | 9788393 | `npb/zdr1_npb11_9788393.json` |
| NPB 12 | 19985789 | `npb/zdr1_npb12_19985789.json` |
| NPB 13 | 9350787 | `npb/zdr1_npb13_9350787.json` |

`tools/sltools/history.py` reads all 15 texts and traces Arts. 9(3), 181 and 222 (table in `results/findings.md`, finding `pis-npb-222-lag`). Older texts carry the amending acts' transitional provisions at the end, including quoted article headers such as `»222. člen`; the history code only treats headers that start with the article number as the act's own.

## Reference counts, NPB 14

Counted by `tools/sltools/refs.py` and pinned as golden constants in `tests/test_refs.py`:

| Kind | Count | What is counted |
|---|---|---|
| explicit | 198 | one per cited article per occurrence of `<list> člen… tega zakona`; lists and ranges expanded (`126. do 130.` is 5); `tega zakona` also closes a chain such as `s 85. členom in tretjim odstavkom 89. člena tega zakona` |
| parenthetical | 31 | one per cited article in 21 `( … člen …)` groups that name no act, all in Arts. 146, 217, 217.a, 217.b, 217.c |
| relative | 102 | matches of `[Pp]rejšnj\w+ (odstav\w*\|člen\w*)` |
| external | 2 | Art. 141.a (`Zakona o čezmejnem izvajanju storitev`), Art. 229 (old ZDR 218.–223.) |

How checked (10 Dec 2026): every `N. člen…` segment in the normalised text was confirmed to fall in exactly one of explicit, parenthetical or external; all 31 parenthetical refs and 20 random explicit refs (`random.seed(20261210)`) were read against the normalised text and all matched. A strict reading (no chains, separators only `,`/`in`/`ali`/`do`) gives 189 explicit; the 9 extra come from chains in Arts. 49(2), 114(2), 217(1) and 217.a(1) and from the separators `oziroma`, `v povezavi z` (Art. 13(2)) and `in iz` (Art. 189). The literal relative pattern `prejšnj\w+ (odstavk\w*\|člen\w*)` gives 99; it misses nominative `prejšnji odstavek` (Arts. 97, 215) and sentence-initial `Prejšnji odstavek` (Art. 210).

One explicit ref targets a repealed article: Art. 9(3) cites 222. (Art. 222 is "prenehal veljati"). No ref targets the struck Art. 181 or a non-existent article.

## Working-time readings (reading/working-time/)

Readings for the pilot on ZDR-1 Arts. 142–165 (working time, rest, leave), from NPB 14. Each record is one JSON line with a `finding` id and a `reader`. The questions put to the second reader are in `reading/questions/wt-*.md`; the second reader saw only the question file and `raw/zdr1_npb14.json`, not the first reading.

| File | Lines | What they are |
|---|---|---|
| `inventory.jsonl` | 4 | id `wt-inventory`. `reading-1` and `reading-2`: two independent inventories of every paragraph of Arts. 142–165 (85 sites), each entry with `site`, `kind` (floor, ceiling, coupling, exception, definition, out-of-model, non-numeric), verbatim `quote`, and for out-of-model a `reason` (average, schedule, open-standard, procedural, deviation, or `other:<text>`). `reconciled`: the inventory the encoding uses (106 entries), reading-1 with the owner's rulings applied; entries at sites where the two readings differ carry a `provenance:` note, and out-of-model entries state their figures in `notes`. Last line: a `reading-2` verdict `agree` that accepts the reconciled list; it is not a further independent reading. |
| `rules.jsonl` | 135 | One id per row of `wtQuotes` (`SlLaw/Rules/ZDR1/WorkingTime.lean`) and `leaveQuotes` (`SlLaw/Rules/ZDR1/Leave.lean`). `reading-1`: `site`, verbatim `quote`, the `encoding` in words, `notes`. `reading-2`: `verdict` `agree` or `disagree` with `notes` (60 ids, `reading/questions/wt-rules.md`). After the rest-deviation split, the changed rows were read again (9 ids, `reading/questions/wt-rules-delta.md`); those later `reading-2` lines are appended and are the ones that judged the current encoding. `reading/questions/wt-rules.md` is kept current with the encoding; the 60-id reading-2 answered it as of commit 47fae11. Reading-1 lines for the three changed rest rows (155-1, 155-2, 156-1) were updated in place (ruling T7-4) and those rows were re-read in the delta (`wt-rules-delta.md`). The delta question text for the two 158(3) rows (`wt.dev.dailyRest.158-3`, `wt.dev.weeklyRest.158-3`) states a conclusion ("so this flag is independent of …"); those rows should be re-asked neutrally before any change that would flip `wt-consistent` or `wt-coherent` to agreed. |
| `faults.jsonl` | 8 | ids `wt-fault-1` to `wt-fault-4`, one candidate interaction each (`reading/questions/wt-fault-<n>.md`). `reading-1`: the observation from the encoding side, with `verdict` the kind of observation (`unlimited-quantity`, `figure-interaction`), `site`, `quotes`, `observation`. `reading-2`: `verdict` one of `not-a-fault`, `encoding-gap`, `candidate`, `unclear`, with `quotes` and `notes`. |

Readers: `reading-1` is the reading the encoding was built from; `reading-2` is the separate, blind reading; `reconciled` is the owner-approved merge of the two inventories. Neither reading is a legal review.

Contract checker rules (`reading/contract-rules.jsonl`, questions in `reading/questions/contract-rules.md`): 44 questions on ZDR-1 Arts. 9, 31, 73, 94, 125, 134, 143, 144, 157, 159, 160 and OZ 62, each with a short fixed form of answer. The second reader got only the question file (statute text and questions), not the first reading or the encoding. The `verdict` is set by comparing the two `answer` fields, not by either reader. The answers are the same for 42; `c.94.employeeShorter` and `c.144.agreementYear` differ and are open. See `docs/contract-checker.md`.

Agreement (`tools/sltools/readings.py`, `agreed()`): an id is agreed when it has a `reading-1` record and at least one `reading-2` record with a `verdict`, every such verdict is `agree`, and no record says `disagree`. A `reading-2` line without a verdict (an inventory) is evidence only. Fault verdicts are never `agree`, so a fault id is never agreed.

Retired ids. Four ids still have records in `rules.jsonl` but are no longer rows of the Lean tables: `wt.dev.rest.158-2` and `wt.dev.rest.158-3` (split into `wt.dev.dailyRest.*` and `wt.dev.weeklyRest.*`), `wt.m.overtimeBan.protection` and `wt.m.overtimeBan.older` (replaced by `wt.m.overtimeBan.protection185` and `wt.m.overtimeBan.older199`). The report reads the current ids from the Lean tables, so retired records never affect a status.

Open split: `wt.156-1.weeklyRest.atLeast1440.perWeek` has two `disagree` verdicts. 156(3) takes the 24-hour weekly rest as an average over 14 consecutive days; the encoding keeps a stricter floor in every 7-day period. That floor is kept for this pilot by an owner ruling; it is open for the owner to revisit after the two disagreeing second readings (see "Before publishing" in `results/findings.md`). Findings that rest on it are `candidate`.

## Reference READMEs (not tracked; local copies live in the ignored handoff folder)

Copies of project READMEs used as research sources:

| File | Source |
|---|---|
| `lexifina_README.md`, `lexifina_REPORT.md`, `lexifina_REPRODUCE.md`, `lexifina_Logic_README.md`, `lexifina_Godel_README.md` | https://github.com/lexifina/lean-us-law |
| `sl_README.en.md`, `slovenia_law_README.md`, `sl_REPRODUCE.md`, `sl_FRESHNESS.en.md`, `sl_LICENSE`, `sl_vuln_README.en.md` | https://github.com/lexifina/slovenia-law |
| `gl_leanproofs_README.md` | https://github.com/lexifina/global-law/tree/main/lean-proofs |
| `turkish_README.md` | https://github.com/mfurkanakinci/lean-turkish-law |
| `canada_README.md` | https://github.com/richardsondx/lean-canadian-law |
| `legalese_list.md` | https://github.com/legalese/legal-formalization-resources |

Fetched with `curl -s https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>`. They are copies for offline reading; the live repos may have changed since.

## Licence of the law text

Official texts in the legislative, administrative and judicial field are not protected by copyright in Slovenia (Art. 9(1)(2) ZASP), per lexifina/slovenia-law `LICENSE`. PIS consolidated texts carry an "informational only" warning; only the Uradni list RS is authoritative.

## `pis/` — every law in force (local cache, not tracked)

Every act that PIS lists as a law, downloaded from PIS on 13–14 Dec 2026 in the owner's Chrome session (pisrs.si answers `curl` with HTTP 407). For each act the register entry (`/api/rezultat/zbirka/id/<id>`) and its current text (`/api/rezultat/neuradno-precisceno-besedilo/<text id>`): the newest NPB, or the original text ("Osnovni") when PIS has none; when the newest NPB starts later than the day of download, the NPB before it as well. Requests 1.5 s apart; none failed.

Two lists were used:

1. The in-force list of lexifina/slovenia-law (`data/veljavni-predpisi.csv`, last changed 8 Dec 2026): 1,973 acts, in 11 bundles. Its one `USTA` id, USTA18, is a government decree, not the Constitution.
2. PIS's own advanced search (Register predpisov; Vrsta akta: Zakoni, Osnovni brez novele), read through `/api/filter/filter` one publication year at a time (PIS stops a cursor at 1,000 results): 2,065 laws. The 119 of them not on list 1, and the Constitution (USTA1, NPB 12), were fetched as `pis_missing_01.json.gz`.

The cache now holds 2,093 acts: all 2,065 laws in PIS's search, the Constitution, and 27 acts on list 1 that the search leaves out (17 government decrees, 9 official consolidated texts such as ZKP-UPB1, and ZZSISZ, no longer in force since 1 Dec 2026). By PIS status: 2,039 in force, 11 in force but not yet applied, 40 no longer in force but still applied, 2 published without a start date, 1 no longer in force. Three have no text in PIS (ODLU215; ZAKO6728 and ZAKO8488, ratifications whose text is only in the Uradni list PDF).

`uv run python -m sltools.pisbundle <bundles>` checks the sha256 of every file (computed in the browser) before writing `pis/<PIS id>/register.json` and `pis/<PIS id>/<label>_<text id>.json`, plus `pis/index.json` (acts by PIS id, with title, abbreviation, texts and bundle) and `pis/SHA256SUMS` (4,194 files). The cache is not tracked because of its size; acts move into `data/raw/` and `data/acts.json` batch by batch as they are parsed.

### From the cache into the corpus

`uv run python -m sltools.add_acts --count 100` lists the next batch (largest laws in force first, no ratifications, no UPB texts, nothing already in the corpus); `--write` copies each act's register entry and latest text from `data/pis/` into `data/raw/`, adds them to `SHA256SUMS` and appends them to `data/acts.json`. Then regenerate with `uv run python -m sltools.gen_lean` and `uv run python -m sltools.candidates`. Batch 1 (14 Dec 2026): 100 acts. `--no-longer-in-force` picks instead the laws whose register entry has a "valid until" date (`veljaDo`) and no end of use, which PIS lists as no longer in force but still applied; their rows carry `valid_until` (42 acts, 16 Dec 2026). `--ratifications` picks the ratification acts in force; only their own articles are parsed, not the treaty text (`tools/sltools/treaty.py`), and their rows carry `"ratification": true` (1,282 acts, 16 Dec 2026). Any PIS id is taken, not only ZAKO…: the Constitution is USTA1.
