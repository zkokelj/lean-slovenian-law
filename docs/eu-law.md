# EU law: how it connects to Slovenian law, and what to reuse

Researched 27 Dec 2026, before any of it was built. Items 1 and 2 of the plan in section 7 are now done, and the measured counts replace the estimates here: see `docs/STATUS.md` (EU law). Not legal advice; no lawyer has checked it.

## Short answer

1. **The connection is large and mostly checkable.** Outside treaty ratifications, 292 of our acts cite EU law 13,552 times, naming 1,733 EU acts. Whether a cited act or article exists, and whether it is in force, can be checked by machine. Whether a directive is *correctly transposed* cannot: that needs legal reading.
2. **Convert the EU texts ourselves; use existing Lean as a cross-check.** Three serious Lean projects on EU law exist. None contains Slovenian text, which our verbatim quotes need.
3. **First steps:** check the EU references already in our corpus, then convert Directive (EU) 2019/1152 (working conditions).

## 1. How EU law connects to Slovenian law

| EU source | Effect in Slovenia | Checkable by machine | Needs reading |
|---|---|---|---|
| Regulation | Applies directly, without national reception (Art. 288 TFEU; 34/73 *Variola*). National acts add authorities, procedure and penalties | The act exists, is in force, and has the cited article | Whether the national act contradicts or wrongly repeats it |
| Directive | Binds the State as to the result; cannot by itself impose obligations on an individual (152/84 *Marshall*) | The act named as transposed exists or is repealed; Slovenia notified a measure | Whether transposition is complete and correct |
| Decision | Binding; if it names addressees, only on them | Existence and status | Scope and effect |
| Charter | Binds states only when implementing EU law (Art. 51) | Little | Nearly everything |

Primacy (6/64 *Costa*, 106/77 *Simmenthal*) means that a national court **disapplies** a conflicting national rule; the rule is not repealed. Art. 3.a(3) of the Constitution gives effect in Slovenia to acts adopted within organisations to which it transferred sovereign rights, under those organisations' own legal order.

Consequences for the model (our inference):

- Do not put directive rules and Slovenian rules in one `Consistent` check. They bind different parties.
- A numeric mismatch between a directive and a Slovenian act is a `reading` finding, never `proved`.
- A directive minimum tests ZDR-1, not normally a private contract directly.

## 2. Links already in our data

| | Citations | Acts | Distinct EU acts | Citations of a specific article |
|---|---:|---:|---:|---:|
| Acts other than ratifications | 13,552 | 292 | 1,733 | 4,396 |
| Ratifications (treaty text) | 2,438 | 75 | 631 | 136 |
| All | 15,990 | 367 | 2,153 | 4,532 |

- Of the 13,552, 2,582 sit in "zadnjič spremenjena z …" tails and 1,832 inside another EU act's title. That leaves 9,138 real citations and short-name definitions, to 966 EU acts.
- Cited by the most acts: GDPR (25), 651/2014 (20), 2023/2859 (16), 575/2013 (16).
- 170 laws appear to name directives they transpose (552 pairs). This is a heuristic; only ZDR-1 was checked by hand.
- **Precision:** 50 of 50 sampled citations were correct. **Recall was not measured.** Known misses: about 150 citations without a suffix, 215 article lists where only the last article is caught, and named forms such as "Splošna uredba".
- The PIS register has EU fields (`celex`, `rokZaPrenos`), but they are empty in all 2,093 cached acts.

An extractor must handle: `2016/679/EU`, `(EU) 2016/679`, `(EU) št. 575/2013`, `93/104/EGS`; number/year order for older regulations; one keyword governing a list; inflected forms; both `6. člena Uredbe X` and `člen 4(1) Uredbe X`.

### Leads found

**Numbers of EU acts that do not exist.** All five wordings were confirmed in our pinned PIS texts. The intended act is inferred. The *Uradni list* has not been checked, so the error may be only in PIS.

| Where | Text says | Probably meant |
|---|---|---|
| ZBan-4 97(2) | "Uredbe Sveta (ES) št. 139/2024 z dne 20. januarja 2004" | 139/2004 |
| ZViS-1 3 | "Direktivi … 2025/36/ES z dne 7. 9. 2005" | 2005/36 |
| ZIUETDS 20 | "Uredbe (EU) 2016/697 … z dne 27. aprila 2016" | 2016/679 (GDPR) |
| ZMedPri-1 37 | "Uredbe 2017/246/EU" | 2017/746 |
| ZORR 13 | "Uredbe 2022/1060/EU … z dne 24. junija 2021" | 2021/1060 |

**References to EU acts no longer in force:** 431 citations in 100 laws, 100 of them to a specific article. For example, ZOP cites Regulation 715/2009, repealed by 2024/1789, 22 times. These are not automatically faults, because repealing acts usually redirect old references.

## 3. Getting EU law in Slovenian

Cellar, the EU Publications Office's open database, needs no key. Reuse is allowed under Decision 2011/833/EU, normally with the source acknowledged.

```sh
curl -L -H 'Accept: application/zip;mtype=fmx4' -H 'Accept-Language: slv' \
  http://publications.europa.eu/resource/celex/32016R0679
```

| Act | Slovenian formats | Structure |
|---|---|---|
| GDPR, original and consolidated (`02016R0679-20160504`) | Formex XML, XHTML, PDF | 99 articles, 372 paragraphs with ids |
| 2019/1152 | Formex XML, XHTML, PDF | 26 articles |
| 2003/88 | HTML and PDF only | No article markup; needs a second parser |

Status query, POSTed to `https://publications.europa.eu/webapi/rdf/sparql` with `Accept: text/csv`. Use about 150 ids per query; 400 returned a 403.

```sparql
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?c (SAMPLE(?f) AS ?inforce) (SAMPLE(?rc) AS ?repealedby) WHERE {
 VALUES ?c {"32009R0715"^^xsd:string}
 ?w cdm:resource_legal_id_celex ?c .
 OPTIONAL {?w cdm:resource_legal_in-force ?f}
 OPTIONAL {?r cdm:resource_legal_repeals_resource_legal ?w . ?r cdm:resource_legal_id_celex ?rc}
} GROUP BY ?c
```

- Use the in-force flag, not the end date: 117 of 799 acts flagged as not in force have a future or 9999 end date.
- Pick consolidated versions by date, because future-dated ones exist. They have no legal effect; cite the Official Journal act as well.
- **Transposition notices join to PIS.** Each carries the Slovenian act's SOP number (`cdm:measure_national_implementing_reference_member-state`), which matches the PIS register's `sop`: `72019L1152SVN_215745` is ZDR-1, 2013-01-0784. Of 926 notified laws, 248 join directly, or 503 through amending acts. The notices are noisy and do not prove transposition: only 366 of our 552 declared pairs appear.

## 4. Existing Lean for EU law

| | [GustavFredrikson/lean-eu-law](https://github.com/GustavFredrikson/lean-eu-law) | [ValentinStrach/eu-law-lean](https://github.com/ValentinStrach/eu-law-lean) | [pzauner/eu-law-lean](https://github.com/pzauner/eu-law-lean) |
|---|---|---|---|
| Commit read | `00018d6` | `04a541f2` | `765994f` |
| Content | Generated structure and 265,962 references for 47,957 acts | Hand-written rules; 1,768 of 1,963 basic acts started | Hand-written rules with checked quotes; 66 acts |
| Language | English | English | German |
| Lean | 4.35.0 | 4.36.0 | 4.36.0 |
| Mathlib / `sorry` / axioms / `native_decide` | none | none | none |
| Licence | CC0 | Apache-2.0 | MIT |
| **Use for us** | **Cross-check of structure** | **Port single employment modules** | **Method for checking quotes** |

Coverage figures are the projects' own. We read the repos but did not build them or check their rules legally.

Why not add one as a Lake dependency:

- **lean-eu-law** uses a different kernel and act slugs instead of CELEX ids, drops recitals and annexes, and loses some nested points (GDPR Art. 4: 29 items against 33 in the official XML). Also, 1,150 of its proved references to repealed acts point to acts Cellar flags as in force. A proof is only as good as its input data, and that applies to us too.
- **ValentinStrach/eu-law-lean** changes fast, and its records show no act reviewed by a person. It covers 2019/1152, 98/59, 2001/23, 1999/70 and 2008/104 fully and 2003/88 partly. Port one module at a time, record it in `THIRD_PARTY.md`, and re-read it against the Slovenian text.
- **pzauner/eu-law-lean** covers selected articles only, quoting German.

Set aside: `UALNT/lean-danish-law` (133 EU acts in Danish) and `dapreco/daprecokb` (GDPR in LegalRuleML) have no licence. We found no EU law in Lean with Slovenian text; GitLab, Codeberg and private repos were not searched.

## 5. Fit with our code

- **Reusable:** `SlLaw/Kernel/Refs.lean`, `Paragraphs.lean`, `XRefs.lean` (with CELEX as the act id), the vendored logic kernel, `lean_quotes.py` and most of `gen_lean.py`.
- **To add:** a Formex parser; an extractor for EU-style references ("točka (f) člena 6(1)"); nested point paths; separate lists for recitals, annexes and chapters; dates for in force and applies from.
- **Language versions are equally authentic.** Slovenian and English structure matched for 2019/1152 and the AI Act. In the GDPR, the Slovenian Art. 14(2) carries the label "(c)" twice where English has (c) and (d). Store position as well as label, and report differences instead of resolving them silently.

Minimal data model:

- `EuAct`: celex, kind, Slovenian title, inForce, repealedBy, snapshot date, sha256, article list where needed.
- `EuRef`: citing act, article and paragraph; celex; EU article; role (citation, short-name definition, amendment tail, inside a title, declared transposed, implementing); quote.
- `Nim`: celex and PIS id, and whether matched directly or through an amending act.

## 6. ZDR-1 and the contract checker

ZDR-1 Art. 1 lists 17 directives. Main numeric parallels (comparison is a first reading only):

| Topic | EU rule | ZDR-1 |
|---|---|---|
| Daily rest | 2003/88 Art. 3: 11 h | 155: 12 h, or 11 h with an uneven schedule |
| Weekly rest | 2003/88 Art. 5: 24 h + 11 h; Art. 16(a): reference period up to 14 days | 156: 24 h + daily rest; 14-day average |
| Weekly hours | 2003/88 Art. 6: 48 h average; Art. 16(b): over 4 months; Art. 19: 6 or 12 months in some cases | 143: 40 h; 144(3): +8 h, averaged over up to 6 months |
| Annual leave | 2003/88 Art. 7: 4 weeks | 159(2): 4 weeks |
| Probation | 2019/1152 Art. 8: 6 months | 125(2): 6 months |
| Carers' leave | 2019/1158 Art. 6: 5 days | 167.a: 5 days |

- **Weekly rest:** the directive also allows the 14-day reference period that our per-week floor leaves out. This is relevant when the deferred Art. 156 average is taken up.
- **Working hours:** ZDR-1's 6-month averaging against the directive's 4-month default is the best candidate for a reading. It is not an established breach; the derogations in Arts. 17–19 and 22 need a lawyer.
- **Notice periods (Art. 94):** no EU numeric counterpart was found in the directives read.

## 7. Recommended plan

1. **EU reference check** on the acts we already have. Pin a status snapshot of the 966 cited EU acts and generate `EuAct` and `EuRef`. Lean proves that each cited act exists, listing the exceptions; references to acts not in force go in a report. Add a check that the cited date matches the act, which catches typos that hit another real act.
   *Done when:* the five leads above come out automatically, and recall is measured on a hand-read sample.
2. **Convert Directive 2019/1152** from Slovenian Formex: structure and internal references only.
   *Done when:* its tree equals the English one, every internal reference resolves by `decide +kernel`, differences from lean-eu-law are explained, and regeneration is byte-identical.
3. **Directive 2003/88**, which needs the HTML parser and sits behind the working-time rules already encoded.
4. **Rules for employment directives**, porting single modules where useful, each with a second reading against the Slovenian text.

GDPR, the AI Act, MiCA and DORA come after that; the pipeline for step 2 is the same.

## Still open

- Whether the five wrong numbers are also in the *Uradni list*.
- Extractor recall, and the 170-law transposition count.
- Whether the three Lean projects build in our setup, and whether their rules are correct.
- Whether the official PISRS API (token needed) carries the EU links that the register leaves empty.
