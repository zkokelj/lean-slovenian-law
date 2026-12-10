# CLAUDE.md — Slovenian law in Lean 4 + contract-to-Lean checker

Read this first. Background, sources and evidence are in `docs/research.md`; the raw PIS data is in `data/` (see `data/README.md`).

## Goal

Two linked products, in this order:

1. **Contract-to-Lean checker (MVP first).** Upload a Slovenian employment contract. An LLM extracts the clauses into a fixed typed schema. Lean checks the contract against statutory rules (starting with ZDR-1 Art. 94 notice periods) and checks the contract for internal contradictions. Every finding names its clause and the law article it rests on.
2. **Slovenian law corpus in Lean 4.** Like `lexifina/lean-us-law`: every article, paragraph and cross-reference as Lean data, with kernel-proved theorems about structure and references, and a reading layer of typed rules with candidate logic faults.

The owner builds this with you (Claude Code). Market context, business angles and risks are in `docs/research.md` §8–9.

## Key decisions and constraints

- **Lean 4.36.x, core only.** No Mathlib for now. No `sorry`, no custom axioms, no `native_decide`. Use `decide` and ordinary proofs. (lexifina/lean-us-law: Lean 4.35, core only, no `sorry`; lean-turkish-law: Lean 4.36.0, zero `sorry`, zero Mathlib.)
- **Two layers:**
  1. **Mechanical layer (generated):** structure (act, člen, odstavek, točka, alineja), statuses such as `(prenehal veljati)`, and cross-references. Python reads PIS JSON (or OPSI XML) and generates Lean modules. Kernel theorems prove facts such as "every internal reference names an existing article".
  2. **Reading layer (LLM, verified):** rules as typed values (duty, prohibition, permission, numeric minimums and caps, deadlines), each quoting the words it rests on. Found by reading, kept only when a second, separate reading confirms it. Never mark a reading-only finding as "proved".
- **The kernel is hand-written and small** (modelled on `lexifina/lean-us-law` `Logic/Kernel/Law.lean`: `Rule`, `Law`, `clash`, `Consistent`, fault witnesses). Everything else is generated or imported as data.
- **Contracts:** the LLM only translates into a fixed schema, quoting each field's clause. Lean is the judge. Missing fields stay empty and are never guessed.
- **Reproducibility:** pin each build to a PIS NPB version id and record the sha256 of the input JSON. Record the Uradni list citation next to the NPB label.
- **Language:** code, docs and identifiers in English; legal quotes verbatim Slovenian from PIS.

## Data sources

| Source | URL | Notes |
|---|---|---|
| PIS register entry | `https://pisrs.si/api/rezultat/zbirka/id/ZAKO5944` | ZDR-1 = PIS id `ZAKO5944`. Lists `besedilo.npbVerzije[]` with NPB labels and text ids |
| PIS consolidated text (NPB) | `https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/<text id>` | ZDR-1 NPB 14 = `347057165`. Returns `{data: [ {id, vsebina, struktura, css}, … ]}` |
| Official PISRS API | `https://pisrs.si/swagger/navodila` | Needs a token: request via `/api-access/request-access` (email + organisation). Daily refresh, usually by 7:00 |
| OPSI consolidated texts (XML) | `https://podatki.gov.si/dataset/dzpreciscena-besedila-zakonov` | 4.7 MB XML, CC BY 4.0 |
| OPSI basic data on SI regulations | `https://podatki.gov.si/dataset/osnovni-podatki-o-predpisih-rs` | CC BY 4.0, via the PISRS API |
| EUR-Lex / Cellar (EU law in SL) | `https://publications.europa.eu/webapi/rdf/sparql`, FMX4 via document notice | Free reuse under Decision 2011/833/EU (attribution) |
| lexifina/slovenia-law | `https://github.com/lexifina/slovenia-law` | Existing per-article git history of SI law (text only). Use for comparison, not as source of truth |

The two PIS `/api/rezultat/…` endpoints are the internal JSON behind the website, not the documented token API. They answered without a token on 10 Dec 2026, but they are not a documented contract. Prefer the token API for anything durable.

**Licence.** Official texts in the legislative, administrative and judicial field are not protected by copyright in Slovenia (Art. 9(1)(2) ZASP). The PIS open data on OPSI is CC BY 4.0. NPB texts carry a warning that they are informational only; only the Uradni list RS is authoritative.

## Data quirks (found in ZDR-1 NPB 14, `data/raw/zdr1_npb14.json`)

- **The `napaka` element.** PIS tags some elements `napaka` ("error"), but they contain real text: sentences that follow an indent list but belong to the same paragraph. In Art. 94:
  - 94(2), after the two indents: "S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni."
  - 94(3), after the two indents: "Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni." and "Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni."
  - There are 12 `napaka` elements in ZDR-1 NPB 14, some of them only whitespace. **Never drop `napaka` elements. Attach them to the current paragraph.**
- **Article headers.** 476 `clen` elements = 243 article-number lines + 243 title lines like `(minimalni odpovedni roki)`. Of the 243 article numbers, 6 (Arts. 218–223) carry inline HTML `<div>(prenehal veljati)</div>` in the same element. Strip inline HTML before matching.
- **Lettered articles.** ZDR-1 has `65.a, 67.a, 67.b, 141.a, 142.a, 167.a, 168.a, 189.a, 189.b, 217.a, 217.b, 217.c, 217.č`. Keep the suffix, including `č`. lexifina/slovenia-law reports losing 364 č/š/ž articles because its build split on `# N. člen`; don't repeat that.
- **Non-breaking spaces.** Text uses `\u00a0` (e.g. `94.\u00a0člen`). Normalise before regexes.
- **Internal references.** 158 matches of `N. člen(a/…) tega zakona`, all resolving to existing articles; 75 of them carry an ordinal paragraph ("prvega odstavka 31. člena tega zakona"). Plus 101 relative references ("prejšnji odstavek/člen"), which need the current position to resolve.
- **External references** name another act in the genitive (`14. člena Zakona o delovnih razmerjih` inside another act). They need an act-title/abbreviation lookup; out of scope until M4.

## Conventions

- Provision ids: `ArtId := String` holding `"94"`, `"217.č"`. A provision key is `(act, article, paragraph?, point/indent?)`.
- Generated Lean goes under `SlLaw/Gen/…` and is never edited by hand; regenerate it instead.
- Each fault or rule carries: kind, site (citation), quoted Slovenian words, basis (`proved` / `mechanical` / `reading`), and source (PIS NPB id + sha256).
- Lexifina's basis labels: proved = kernel theorem; mechanical = script or official note; reading = found and confirmed by a second reading.
- Tests: golden counts for ZDR-1 NPB 14 (243 article headers, 158 internal `tega zakona` references, 0 unresolved).

## Suggested repo layout

```
lean-sl-law/
  CLAUDE.md
  README.md
  lean-toolchain              # leanprover/lean4:v4.36.0
  lakefile.lean               # no Mathlib
  SlLaw.lean
  SlLaw/
    Kernel/                   # hand-written: Law, Rule, Norm, Fault witnesses
    Gen/ZDR1/                 # generated structure + references
    Rules/ZDR1/               # reading-layer rules (e.g. Art94.lean)
    Contract/                 # contract schemas + invariants
  tools/                      # Python: fetch, parse PIS JSON, extract refs, generate Lean
  data/raw/                   # pinned PIS JSON (+ sha256 list)
  data/reading/               # LLM readings and second-reading verdicts (jsonl)
  results/                    # faults.csv, reports
  docs/
```

## Milestones and acceptance criteria

### M0 — Setup and data
- `lean-toolchain` pins Lean 4.36.x; project builds with `lake build` on an empty skeleton.
- Fetch ZDR-1 register entry and NPB 14 (or newer) from PIS; store raw JSON and sha256.
- Request the official PISRS API token (owner action).
- **Done when:** `lake build` passes; `data/raw/` holds the pinned JSON plus checksums; a short `data/README.md` note records which NPB version was used.

### M1 — Ingest ZDR-1 into Lean
- Parser: PIS JSON elements → a tree (article → paragraph → indent/point), keeping `napaka` text in its paragraph, lettered articles, and `(prenehal veljati)` status.
- Reference extractor: all `… N. člen… tega zakona` references with the citing article.
- Generator: `SlLaw/Gen/ZDR1/` with `zdr1Articles : List ArtId` and `zdr1Refs : List (ArtId × ArtId)`.
- **Done when:**
  - The parser reports **243 article headers** for NPB 14.
  - The extractor finds **158** internal `tega zakona` references.
  - Lean compiles `theorem zdr1_refs_resolve : zdr1Refs.all (fun r => zdr1Articles.contains r.2) = true := by decide`, and it is true.
  - Art. 94 contains all three trailing `napaka` sentences.
  - Regenerating from the same JSON gives byte-identical Lean.

### M2 — Encode ZDR-1 Art. 94 notice periods
Minimum notice in days, by who terminates and the reason, and by completed years with the employer (successors included, 94(5)):

| Case | Paragraph | Rule (NPB 14 wording summarised) |
|---|---|---|
| During probation, failed probation (employee or employer) | 94(1) | 7 days |
| Regular termination by employee, under 1 year | 94(2) | 15 days |
| Regular termination by employee, 1 year or more | 94(2) | 30 days; contract or collective agreement may set longer, **max 60 days** |
| Employer, business reason or incapacity, under 1 year | 94(3) | 15 days |
| Employer, business reason or incapacity, 1 to 2 years | 94(3) | 30 days |
| Employer, business reason or incapacity, over 2 years | 94(3) | 30 + 2 days per completed year, **max 60** |
| Employer, business reason or incapacity, over 25 years | 94(3) | **80 days**, unless a sector-level collective agreement sets another period, never below 60 |
| Employer, fault reason | 94(4) | 15 days |

- Encode as a Lean function plus a statement of the agreed-period caps.
- Model the sectoral collective agreement as an explicit parameter, not a hidden default.
- **Done when:** the function is in `SlLaw/Rules/ZDR1/Art94.lean` with each case's quoted words; boundary tests by `decide` (e.g. years 0, 1, 2, 3, 25, 26; see sketch); a note records the reading and a second-reading check.

### M3 — Contract checker on a sample employment contract
- Write a clearly labelled **example** Slovenian employment contract, plus one variant with planted problems (e.g. employee notice 90 days, over the 60-day cap in 94(2); employer notice below the statutory minimum for the years of service).
- Define a closed schema (e.g. `Offer` / `EmploymentContract`) with notice by employee, notice by employer, probation length, pay day, and so on, each with its clause id and quote.
- Invariants: each contractual notice is at least the Art. 94 minimum for the case; an agreed employee notice is at most 60 days; internal checks (dates valid, no contradictory termination clauses).
- LLM step: contract text → schema JSON → generated Lean instance. The LLM must quote its source clause.
- **Done when:** Lean decides the clean example satisfies the invariants and the planted one does not, and the report maps each failure to the contract clause and to the ZDR-1 paragraph.

### M4 and later
- Cross-act references (act title lookup), relative references ("prejšnji odstavek"), other core acts (ZVPot-1, OZ, ZPP, ZGD-1).
- Full corpus of acts in force from PIS, with a reading layer and second reading.
- A Slovenian "errors in law" report and explorer (PR launch).
- EU layer: AI Act, MiCA, DORA in Slovenian from Cellar, for fintech compliance.

## What NOT to do

- Don't add Mathlib unless the owner asks; don't use `sorry`, custom axioms or `native_decide`.
- Don't hand-edit generated Lean.
- Don't drop `napaka` elements or lettered articles.
- Don't treat NPB as authoritative; cite the Uradni list number.
- Don't present LLM-found logic faults as proved.
- Don't formalise open-textured standards (utemeljen razlog, dobra vera) as decidable; mark them as outside the model.
- Don't give legal advice in outputs; phrase findings as checks to review.
- Don't scrape PIS aggressively; it is a public government service. Cache and pin.
