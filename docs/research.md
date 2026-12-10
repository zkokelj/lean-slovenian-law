# Research: Slovenian law in Lean 4 and a contract-to-Lean checker

Researched 10 Dec 2026. This is the content of the Page "Slovenian law in Lean: research and build plan", as Markdown. No code in this project was written or compiled; the Lean snippets in `docs/lean-sketches.md` are uncompiled illustrations.

## 1. Bottom line

- **Data is open and already partly in git.** PIS publishes every act and every consolidated text (NPB) as structured JSON, article by article and paragraph by paragraph. Official texts are not protected by copyright (Art. 9 ZASP), and the PIS open data on OPSI is CC BY 4.0.
- **Prior work on Slovenian law is text only.** `lexifina/slovenia-law` holds the Constitution, 1,850 register acts with 3,044 versions, and 1,973 more acts in force, as text. It says Lean formalisation comes later.
- **No Lean formalisation of Slovenian law was found** on GitHub or in Legalese's list of legal formalisation projects (checked 9 Dec 2026).
- **The method to copy** splits a mechanical, kernel-proved layer (structure, references) from a reading layer (rules, logic faults), where an LLM reads and a second pass confirms.
- **The contract idea has no public implementation.** Tobi Lütke's post is one sentence with no repo.

## 2. How the existing projects work

| Project | Encoding | What finds faults | LLM role |
|---|---|---|---|
| lexifina/lean-us-law | Official XML (US Code XML, eCFR) parsed by Python into Lean values per section; generated layers for structure, references, faults and rules; hand-written kernel | Kernel theorems that references resolve; scripts and official notes; readings confirmed by a second reading | Per-section reading that types rules and spots logic faults; the readings themselves are not published, only the results with quoted words |
| lean-turkish-law | Citation graph of 35,025 articles in Lean shards; 8 hand-written calculators (holidays, administrative and civil procedure deadlines, notice and leave, severance, juvenile sentencing, tax brackets, inheritance, sentence enforcement) | Graph checks for stale or repealed citations; 101 calculator theorems, 204 theorem declarations in total; 179 Lean-generated golden test vectors matched 1:1 against TypeScript | None stated for the Lean layer; judicial interpretation explicitly out of scope |
| lean-canadian-law | Justice Canada LIMS XML to one Lean value per instrument, English and French | Three kernel theorems per instrument stating its exact fault list, proved by `decide` | An agent named Steward coordinates 70+ AI agents that build and maintain it |
| Catala | Its own language, literate code next to each article; compiles to OCaml, Python, C and Java | Default logic: exceptions override a base case; two firing exceptions raise a conflict error; proof backends check no conflicts and full coverage | None by design; written by lawyer and programmer pairs |

### 2.1 lexifina/lean-us-law

- **Corpus:** 3,235,128 provisions in force (Constitution 147; US Code 757,554; CFR 2,104,096; statutes outside the Code 199,978; presidential instruments 39,556; Supreme Court holdings 6,557; agency guidance 127,240). The blog post describes it as 302,443 sections and 2.6 million subdivisions.
- **Sources:** official XML downloaded from uscode.house.gov and the eCFR API (`tools/usc_parse.py`, `tools/cfr_parse.py`).
- **Build:** Lean 4.35, core only, no `sorry`, no axioms beyond Lean's standard ones, no `native_decide`. The full build compiles a few thousand modules and wants about 30 GB of memory with ten parallel workers.
- **Layers:**
  1. Structure: every section and subdivision as a Lean value, with status.
  2. References: every cross-reference as Lean values; each list carries a theorem, checked by the kernel, that every reference names a provision that exists and is in force.
  3. Faults: failing references, broken designations, "So in original" notes, logic faults found in reading, provisions held unconstitutional.
  4. Rules: every rule each section states, as a typed `Norm` (duty, prohibition, permission, power, right, exemption, definition, penalty, effect, …), quoting its words exactly.
- **Fault families:** reference, numbering, wording, logic, outdated.
- **Fault counts** (README `results/`): 65,233 faults total; 33,989 reference, 263 numbering, 21,772 wording, 1,516 logic, 7,693 outdated. By basis: 26,188 proved in Lean; 7,538 mechanical; 31,507 reading confirmed by a second reading.
- **The "2,365" figure:** the blog post says "2,365 logic errors hold on a second reading", broken down as semantic 2,290 (conflicting figures 992, conflicting rules 722, conflicting definitions 63, circular definition 346, vacuous condition 167), reference 55, text 13, temporal 6, designation 1.
- **Logic theory** (`Logic/`): a body of law is sound when it is consistent, complete, live, meetable, defined, determined and faithful. `sound_iff_no_fault` proves soundness iff none of the fault kinds is present. Each fault is a structure carrying its **witness** (the case and the rules), and a theorem turns the witness into the failure statement, often by `decide`. There is a grid search (`Logic/Kernel/Grid`) that finds clashes over the thresholds the provisions name, with no witness given.
- **Bill linting:** lexifina encoded a bill's amendment instructions by hand, applied them in Lean to the official text, and re-ran the checks. H.R. 930 as introduced gave nine findings from seven errors; the revised bill gave `[]`.
- **Limits (their own words):** a theorem proves a statement about the text as it was read; it does not prove that the reading is right.
- **Licence:** CC0.

### 2.2 lean-turkish-law (mfurkanakinci)

- Separates three levels: Level 1 structural representation (citation graph of 949 primary instruments, 35,025 articles, 9,451 secondary regulations, 37,986 checked citations); Level 1.5/2 temporal applicability and propositional translation of closed rules (executable calculators); Level 3 semantic and judicial interpretation, explicitly out of scope.
- Includes a pure-Lean text-to-value reader (`TrLaw.TextReader`) that reads verbatim Turkish clauses into numbers, and finds impossible calendar dates.
- Live interactive explorer: https://derleme.mfurkan.dev
- Its eight calculators include the Turkish Labour Act (4857 İş Kanunu) notice and annual leave rules, a close parallel to ZDR-1 Art. 94.

### 2.3 lean-canadian-law (richardsondx)

- The author says: "I formalized Canadian federal law in Lean. 266,332 sections of the federal Acts and regulations, in English and in French, plus the Constitution Acts and the Charter. 987,199 subdivisions. 207,638 cross-references were checked by the Lean kernel, and found 2,854 references that point nowhere." Tobi Lütke quoted this post ("We've got some work to do").
- Pipeline: a tool reads LIMS XML and writes one Lean value per instrument. For each instrument, three theorems state the exact fault list, proved by `decide`. Each reference carries its target's position in the list it should appear in, so the kernel does one list lookup and one string comparison per reference.
- Also checks English/French structural divergence.

### 2.4 Catala (Inria)

- A domain-specific language for deriving faithful-by-construction algorithms from legislative texts, based on **default logic**: a definition gives the base case, and `exception definition … under condition …` overrides it.
- Semantics of a default term: evaluate all exceptions; exactly one fires → its value; two or more → conflict error; none → evaluate the base case (or empty).
- Compiler chain: Surface → Desugared → Scopelang → Dcalc (default calculus) → Lcalc → Scalc, with backends for OCaml, Python, C and Java.
- Related: DGFiP (French tax authority) has used the Mlang DSL in production for most computations since 2023 (ECOOP Academy handout, 2026).

### 2.5 The Tobi Lütke contract example

> "A candidate sent back our employment offer converted to Lean and flagged all the invariants today. 2026 really is a totally different game."
> — Tobi Lütke on X, 10 Dec 2026

That is all that is public: no repo, no write-up, no list of invariants. The idea: turn each clause into a typed field and each promise into a proposition, then let Lean decide whether they hold together.

## 3. Has anyone done Slovenia?

| Project | What it is | Status |
|---|---|---|
| lexifina/slovenia-law | Slovenian law as git history: Constitution and Elections Act with every version; 1,850 register acts with 3,044 versions; 1,973 more acts in force, current text only. Read from PIS's JSON interface. One file per article | Text, not Lean |
| slovenia-law `vulnerabilities/` | 4,774 detector flags (2,837 lapsed time limits, 1,616 dead currencies, 114 references to repealed placeholders, 94 duplicate numbering, 48 repeal gaps, 37 retroactive dates, 13 publisher notes, 11 same-day conflicts, 3 references to deleted provisions, 1 empty period). A model reviewed 132 of the strongest; 13 survived; checked by hand, none of the 13 is a drafting mistake; two other flags are open. Reports 25 live references to articles now "(črtan)" or "(prenehal veljati)" | Reusable list; its parsing pitfalls are documented |
| Caretaker-Sage37/slolex-engine | "Local-first neuro-symbolic verification … engine for Slovenian & continental law", using s(CASP), Clingo and Z3. Created 9 Dec 2026, 0 stars | Not Lean |
| RAG / MCP repos | Ansvar-Systems/Slovenian-law-mcp, pipeworx-io/mcp-slovenia-law, jurisatlas/si-legal-mcp, tesis/law-assistent, aljaz-ferenc/pravni-vodnik-backend, OpenLegalCore/slovenia-pisrs-ingest, lexifina/slovenia-law-caselaw | Retrieval and ingestion, no formal checks |
| TFL AI (Tax-Fin-Lex), IUS-INFO LEXI | Commercial Slovenian legal AI: contract risk review, compliance checks, case-law search, RAG over their own databases | No proofs |
| legalese/legal-formalization-resources | List of Lean projects in Europe (UK, Austria, Switzerland, Sweden, Norway, Poland, France, Spain, Georgia, EU AI Act/GDPR) | No Slovenian entry |

## 4. Slovenian data sources

| Source | What you get | Access | Terms |
|---|---|---|---|
| PIS JSON behind pisrs.si | Register entry per act (dates, SOP, kratica) and every NPB as typed elements | `https://pisrs.si/api/rezultat/zbirka/id/<ID>` and `https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/<text id>`; both answered without a token on 10 Dec 2026. Per lexifina, robots.txt allows everything except `/iskanje` | Free use; NPB informational only |
| Official PISRS API | Register, NPB, drafts, repealed acts, EU acts register, local acts | Token on request (email + organisation) via `/api-access/request-access`; docs https://pisrs.si/swagger/navodila; daily refresh, usually by 7:00 | CC BY 4.0 on OPSI |
| OPSI: Prečiščena besedila zakonov | Official (UPB) and unofficial consolidated texts as XML (4.7 MB) | Download from podatki.gov.si | CC BY 4.0 |
| OPSI: Osnovni podatki o predpisih RS | Basic data on SI regulations with links to EU acts | Via PISRS API | CC BY 4.0 |
| Uradni list RS | The only authoritative text, as PDF (PIS links e.g. `https://pisrs.si/api/uradni-list/objava/u2013021.pdf` for ZDR-1) | Public | Official texts not protected (Art. 9 ZASP) |
| EUR-Lex / Cellar | EU acts in Slovenian, Formex XML (FMX4), metadata | Public SPARQL `https://publications.europa.eu/webapi/rdf/sparql` and REST; SOAP web service needs EU Login | Free reuse under Decision 2011/833/EU (attribution) |
| lexifina/slovenia-law | Per-article Markdown with git history and `In-force` trailers; also MCP and REST | `git clone` | Law text not protected; repo work CC0 |

lexifina/slovenia-law documents the PIS JSON interface it uses:
- register entry: `https://pisrs.si/api/rezultat/zbirka/id/<ID>`, and `/zbirka/sop/<SOP>` for amending acts;
- which act produced each NPB: `https://pisrs.si/api/povezave/med-si-akti/<register element id>`;
- the text of each version as a list of elements: `https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/<text id>`.

## 5. Structure and cross-references (ZDR-1 NPB 14, own analysis)

ZDR-1 register entry: Uradni list RS, št. 21/13, 78/13 – popr., 47/15 – ZZSDT, 33/16 – PZ-F, 52/16, 15/17 – odl. US, 22/19 – ZPosS, 81/19, 203/20 – ZIUPOPDVE, 119/21 – ZČmIS-A, 202/21 – odl. US, 15/22, 54/22 – ZUPŠ-1, 114/23, 136/23 – ZIUZDS in 70/25 – ZUTD-I. The register lists NPB versions Osnovni and NPB 1 … NPB 14; NPB 14 (text id 347057165) is the last listed and the one analysed.

NPB 14 has 1,596 elements:

| Element type (`struktura`) | Count | Meaning |
|---|---:|---|
| `odstavek` | 714 | Paragraph (numbered (1), (2) …, or unnumbered) |
| `clen` | 476 | Article number line plus title line |
| `alinea_za_odstavkom` | 212 | Indent (alineja) under a paragraph |
| `stevilcna_tocka` | 99 | Numbered point (točka) |
| `oddelek` | 35 | Section |
| `odsek` | 20 | Subsection |
| `pododdelek` | 14 | Subsection |
| `napaka` | 12 | Trailing sentences after an indent list (see below) |
| `poglavje` | 10 | Chapter |
| `naslov` | 2 | Title |
| `opozorilo` | 1 | The "informational only" warning |
| `npb` | 1 | "(neuradno prečiščeno besedilo št. 14)" |

- **243 article-number lines.** Six of them (Arts. 218–223) carry inline `<div>(prenehal veljati)</div>`. 28 elements in total contain inline HTML.
- **Lettered articles in ZDR-1:** 65.a, 67.a, 67.b, 141.a, 142.a, 167.a, 168.a, 189.a, 189.b, 217.a, 217.b, 217.c, 217.č.
- **Internal references:** 158 matches of `N. člen(a/…) tega zakona`, all resolving to existing articles; 75 carry an ordinal paragraph ("prvega odstavka 31. člena tega zakona").
- **Relative references:** 101 ("prejšnji odstavek", "prejšnji člen").
- **Reference grammar:** `[prvega|drugega|…] odstavka N. člena tega zakona`; `iz N. člena`; `v skladu z N. členom`; `X. točke`; `Y. alineje`. External references name the act in the genitive.
- **The `napaka` trap.** Art. 94 (minimalni odpovedni roki) in NPB 14, as elements:

```
clen      | 94. člen
clen      | (minimalni odpovedni roki)
odstavek  | (1) V primeru odpovedi pogodbe o zaposlitvi v času poskusnega dela s strani delavca ali delodajalca zaradi neuspešno opravljenega poskusnega dela je odpovedni rok sedem dni.
odstavek  | (2) V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok:
alinea_za_odstavkom | - do enega leta zaposlitve pri delodajalcu 15 dni,
alinea_za_odstavkom | - od enega leta zaposlitve pri delodajalcu 30 dni.
napaka    | (whitespace)
napaka    | S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni.
odstavek  | (3) V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok:
alinea_za_odstavkom | - do enega leta zaposlitve pri delodajalcu 15 dni,
alinea_za_odstavkom | - od enega do dveh let zaposlitve pri delodajalcu 30 dni.
napaka    | (whitespace)
napaka    | Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni.
napaka    | (whitespace)
napaka    | Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni.
odstavek  | (4) V primeru odpovedi pogodbe o zaposlitvi s strani delodajalca iz krivdnega razloga je odpovedni rok 15 dni.
odstavek  | (5) Za dobo zaposlitve pri delodajalcu se šteje tudi doba zaposlitve pri njegovih pravnih prednikih.
```

- **Known pitfall from lexifina/slovenia-law:** its build starts a new file at `# N. člen`; 364 articles lettered č/š/ž sit in the file of the article lettered c/s/z, and 502 headings written without a space before the bracket ("31. člen(črtan)") sit at the end of the previous article's file.

## 6. Suggested architecture

```
PIS JSON / OPSI XML (pinned, hashed)
   → Parser (Python): act → člen → odstavek → točka/alineja
   → Reference extractor: Slovenian reference grammar + act-title lookup
   → Lean generator: one module per act
Hand-written kernel: Rule, Law, Fault, Norm
LLM reading: rules + candidate faults, with quoted words
   → Second reading: confirm or reject
lake build: proved faults + checked rules
   → Results: faults.csv, explorer, contract checker API
```

Keep the kernel hand-written and small; generate everything else. Keep everything an LLM produced as data carrying its quoted words, so `lake build` checks the claims but never trusts the reading.

## 7. Contract-to-Lean checker design

1. **Ingest:** contract DOCX/PDF → text, split into numbered clauses.
2. **LLM extracts:** fills a fixed schema (e.g. `EmploymentContract`) with each field's clause id and exact quote; unknowns stay empty.
3. **Lean decides:** invariants against statute modules (ZDR-1 Art. 94, later ZVPot-1 withdrawal periods, OZ) and internal consistency (dates ordered, amounts sum, termination branches don't overlap).
4. **Explain:** each failed proposition maps back to its clause and to the law article, with a suggested rewrite drafted by the LLM and re-checked by Lean.
5. **Human sign-off:** a lawyer reviews the schema mapping once per contract type, not per contract.

The LLM is a translator into a fixed type, not the judge. Because the schema is closed, a wrong extraction shows up as a wrong quote a reviewer can see.

## 8. Phased plan

Effort figures are rough estimates from the research, not measurements.

| Phase | Scope | Deliverable | Effort (estimate) |
|---|---|---|---|
| 0. Data | Request PISRS token; parser for PIS JSON; pin NPB 14 of ZDR-1 | Typed JSON of one act, hashed | 2–4 days |
| 1. One law | ZDR-1 structure + all internal references in Lean, kernel theorem per list | Green `lake build`, fault list (likely empty or tiny) | 1–2 weeks |
| 2. Contract MVP | Employment contract schema, Art. 94 + working time and leave rules; LLM extraction; web upload | Checker that flags illegal or contradictory clauses | 3–5 weeks |
| 3. Core corpus | ZDR-1, ZVPot-1, OZ, ZPP, ZGD-1 structure + cross-act references | Cross-law reference report | 1–2 months |
| 4. Full corpus | All ~1,970 acts in force via PIS, reading layer with second reading | Slovenian "errors in law" report + explorer | 3–6 months, LLM cost included |
| 5. EU layer | AI Act, MiCA, DORA in Slovenian from Cellar; obligation schemas | Compliance checker for fintech | Ongoing |

Phases 1 and 2 can run in parallel; the contract MVP only needs a few verified articles.

## 9. Business angles and risks

| Angle | Who pays | Why it fits |
|---|---|---|
| Contract checker for SI SMEs and HR | SMEs, payroll and HR agencies, accountants | Automatable end to end; employment contracts are standardised and ZDR-1 is the anchor |
| Proof-backed review for law firms | Law firms, in-house legal | Sits beside TFL AI or LEXI as the verifier they lack; could be an API |
| EU AI Act / MiCA / DORA formalisation | Fintech and crypto firms, CASPs | The owner's day-job domain; obligations map to the `Norm` duty/prohibition model |
| Slovenian "errors in law" report | Free, as a launch | Lexifina's US post drove the virality |
| Bill linting for the Državni zbor | Government (slow sales) | Lexifina's H.R. 930 demo shows the format |

Risks:
- Lexifina may ship Slovenian Lean first; it already holds the corpus and says Lean is next.
- NPB texts are unofficial; findings must cite the Uradni list to be credible.
- The internal PIS JSON can change without notice; use the token API and hash inputs.
- Open-textured terms (utemeljen razlog, dobra vera) can't be decided; mark them as outside the model.
- Collective agreements (kolektivne pogodbe) override many ZDR-1 minimums, so a contract verdict needs the sector's agreement.
- Legal liability: position it as a check, not advice, and keep a lawyer in the loop.
- Incumbents TFL AI and IUS-INFO own distribution to lawyers; compete on proofs and automation, or partner.

## 10. Recommended first step

Request the PISRS API token. Pull ZDR-1 NPB 14 from PIS and generate its 243 article headers and 158 internal references as Lean, with a kernel theorem that every reference resolves. Then encode Art. 94 and check one sample employment contract against it.

## 11. Sources

- lexifina/lean-us-law — https://github.com/lexifina/lean-us-law
- Formally detecting logical errors in US law (Lexifina blog, 5 Dec 2026) — https://lexifina.com/blog/logical-errors-in-us-law
- lexifina/slovenia-law — https://github.com/lexifina/slovenia-law
- Vulnerabilities in Slovenian law — https://github.com/lexifina/slovenia-law/blob/main/vulnerabilities/README.en.md
- lexifina/global-law — https://github.com/lexifina/global-law
- mfurkanakinci/lean-turkish-law — https://github.com/mfurkanakinci/lean-turkish-law
- richardsondx/lean-canadian-law — https://github.com/richardsondx/lean-canadian-law
- Legal formalization resources (Legalese) — https://github.com/legalese/legal-formalization-resources
- Catala compiler architecture — https://assets.catala-lang.org/api-doc/catala/
- Turning Catala into a Proof Platform for the Law — https://inria.hal.science/hal-03447072
- Formal methods meet legal implementations (handout, 2026) — https://rmonat.fr/data/pubs/2026/2026-07-03_ecoop_academy_handout.pdf
- Tobi Lütke's post — https://x.com/i/status/2130828621879406691
- PISRS API za razvijalce — https://pisrs.si/swagger/navodila
- ZDR-1 register entry (PIS JSON) — https://pisrs.si/api/rezultat/zbirka/id/ZAKO5944
- ZDR-1 NPB 14 (PIS JSON) — https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/347057165
- Prečiščena besedila zakonov (XML) — https://podatki.gov.si/dataset/dzpreciscena-besedila-zakonov
- Osnovni podatki o predpisih RS — https://podatki.gov.si/dataset/osnovni-podatki-o-predpisih-rs
- Retrieving EUR-Lex in machine-readable formats — https://eur-lex.europa.eu/content/tools/Retrieval_machine-readable_formats.pdf
- Commission Decision 2011/833/EU on reuse — https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32011D0833
- slolex-engine — https://github.com/Caretaker-Sage37/slolex-engine
- TFL AI for lawyers — https://www.tax-fin-lex.si/tfl-ai/pravni-ai/za-odvetnike
- IUS-INFO LEXI — https://iusinfo.si/promocija/lexi
