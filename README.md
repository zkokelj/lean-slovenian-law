<div align="center">

# Slovenian law in Lean 4

### Slovensko pravo v Lean 4

**The articles, paragraphs and cross-references of 2,079 Slovenian acts, as data a proof assistant can check.**

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Lean 4.36](https://img.shields.io/badge/Lean-4.36-informational)](https://lean-lang.org)
![No sorry](https://img.shields.io/badge/sorry-0-success)
![Acts](https://img.shields.io/badge/acts-2079-blue)
![Articles](https://img.shields.io/badge/articles-63%2C398-blue)

**English** · [Slovenščina ↓](#slovenscina)

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/kpis-en-dark.svg">
  <img alt="2,079 acts in Lean, 63,398 articles, 177,459 paragraphs, 85,765 references checked, 30,379 Lean theorems" src="docs/img/kpis-en-light.svg">
</picture>

## The idea

Slovenian statutes are long, heavily amended and full of references to each other: *"prvega odstavka 31. člena tega zakona"*, *"iz prejšnjega odstavka"*, *"14. člena Zakona o delovnih razmerjih"*. After decades of amendments, some of those references point at paragraphs that were repealed, annulled by the Constitutional Court, or never existed. Nobody checks them systematically.

This project turns the law into [Lean 4](https://lean-lang.org) data, so a machine can check the references it finds, and every check can be traced back to the exact words of the official text.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-en-dark.svg">
  <img alt="ZDR-1 Article 94(2) in Slovenian next to the same rule as a Lean function: 15 days, 30 days, at most 60 days" src="docs/img/hero-en-light.svg">
</picture>

> [!IMPORTANT]
> This is a research project, not legal advice. It works on the consolidated texts (NPB) from PIS, which are informational only. Only the *Uradni list RS* is authoritative. Findings are **candidates to review**; none has been checked by a lawyer.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pipeline-en-dark.svg">
  <img alt="Pipeline: 1 Pin the PIS text, 2 Parse, 3 Extract 85,765 references, 4 Prove with the Lean kernel, 5 Read twice" src="docs/img/pipeline-en-light.svg">
</picture>

1. **Pin.** Each act's consolidated text is downloaded once from PIS and stored with its sha256 and version id. Every result traces back to exact bytes.
2. **Parse.** Python turns the text into a tree: article → paragraph → point. It keeps lettered articles (`217.č`), statuses such as *"(črtan)"*, and text that PIS tags as an "error" but is really operative law. Paragraphs are numbered by their position in the article, which in about 140 articles differs from the printed number.
3. **Extract.** It finds the references whose wording it recognises: internal ones (*"… člena tega zakona"*), those to another act (by title or abbreviation), and *"prejšnji člen / odstavek"*. [Not every reference is found](#what-is-not-found).
4. **Prove.** Each act becomes generated Lean code. Theorems checked by the Lean kernel state that every extracted reference resolves, or list exactly the ones that don't. They are about the extracted data: that the extraction itself is right is tested, not proved. No `sorry`, no custom axioms, no `native_decide`.
5. **Read twice.** A proof can say *"this cites an annulled paragraph"*. Whether that is a drafting error or an intended transitional rule takes reading. Each candidate gets two separate readings, and a verdict counts only when both agree.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/layers-en-dark.svg">
  <img alt="Three labels: mechanical (Python, tested), proved (checked by the Lean kernel), reading (two separate readings agree)" src="docs/img/layers-en-light.svg">
</picture>

## The corpus

The civil code of obligations (OZ), companies (ZGD-1), civil and criminal procedure (ZPP, ZKP), the criminal code (KZ-1), employment (ZDR-1), and tax, insolvency, banking, insurance, pensions and public administration law, and every other law in force, from maritime law (PZ) and capital markets to police, schools, energy, the environment and local government: **2,079 acts**: the Constitution (URS) and all of Slovenia's laws in force; 1,285 treaty ratifications, with the ratifying act's own articles only (usually four: ratification, the treaty text, who carries it out, entry into force), not the treaty text itself; and the 42 older laws that PIS lists as no longer in force but still applied, such as the Zakon o obligacijskih razmerjih (ZOR), the 1994 criminal code (KZ) and ZPIZ-1. Their rows in `data/acts.json` carry the PIS "valid until" date.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/acts-en-dark.svg">
  <img alt="Articles per act: ZOR 1,105, OZ 1,060, PZ 1,031, ZGD-1 843, ZZavar-1 692 and more; 2,059 smaller acts hold 51,079 articles" src="docs/img/acts-en-light.svg">
</picture>

| References checked | Count |
|---|---:|
| Internal (*"… člena tega zakona"*) | 54,870 |
| Between acts (*"… člena Zakona o …"*, *"(… člen KZ-1)"*) | 5,311 |
| Relative (*"prejšnji člen"*, *"prejšnjega odstavka"*) | 25,584 |
| **Total** | **85,765** |

<a id="what-is-not-found"></a>
**What is not found.** These are the references our patterns recognise, not all there are. An article cited without naming the act (*"drugega odstavka 161. člena"*) is read only inside parentheses; from a sample of 40 such mentions we estimate that 1,300 to 2,800 internal references are missed this way. *"Zakon, ki ureja …"* is not linked either. Paragraphs cited in another act are recorded but not checked. The known gaps are listed in [`docs/STATUS.md`](docs/STATUS.md).

## What it found

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/finding-en-dark.svg">
  <img alt="ZDR-1 Article 88(5) refers twice to 'the address from the previous paragraph'; 88(4) was annulled by the Constitutional Court; Lean proves the reference, two readings agree it is dangling" src="docs/img/finding-en-light.svg">
</picture>

Most references to repealed text are fine: transitional provisions cite the old wording on purpose. **69** suspicious references were read twice, and the dangling ones reviewed again:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/verdicts-en-dark.svg">
  <img alt="Second readings and review: 14 dangling, 51 intended or harmless, 3 unclear, 1 where the readings differ" src="docs/img/verdicts-en-light.svg">
</picture>

### The 14 dangling references

🔴 **A rule in force relies on text that is gone (9).** Two of them are offences with fines, where the law must say exactly what is punished.

| Where | It says | It points at |
|---|---|---|
| **ZTro-1 103(1) item 6** | an offence, 800 to 10,000 €: *"(drugi odstavek 33. člena)"* | Art. 33, struck |
| **ZZVZZ 95(1) item 1** | an offence, 400 to 12,000 €: duties *"iz 9. člena tega zakona"* | Art. 9, repealed |
| **ZZVZZ 56(3)** | a higher contribution rate for breaking duties *"iz 9. člena"* | Art. 9, repealed |
| **ZTFI-1 332(9)** | *"šesti odstavek 257.a člena tega zakona"* | Art. 257.a, which does not exist |
| **ZTFI-1 365(1) item 3** | *"se smiselno uporablja 338. člen tega zakona"* | Art. 338, struck |
| **ZDR-1 88(5)** | *"naslovu iz prejšnjega odstavka"*, twice | 88(4), annulled by the Constitutional Court (15/17) |
| **ZDru-1 49(2)** | *"evidenčno knjigo iz prejšnjega člena"* | Art. 48, struck |
| **ZVO-2 233(13) item 4** | *"v roku iz prejšnjega odstavka"* | 233(12), repealed; the deadline is in 233(11) |
| **GZ-1 11(3)** | *"zahtevi iz 146. in 150. člena"* | Art. 146, annulled by the Constitutional Court (47/25) |

🟠 **One item of a list is gone (5).** The rule still works through the other items.

| Where | It says | It points at |
|---|---|---|
| **ZIZ 142(3)** | *"(138., 139. in 140. člen)"* | Art. 140, struck |
| **ZFPPIPP 305(1)** | *"v 306., 307. ali 308. členu"* | Art. 307, struck |
| **ZTFI-1 476, 494, 520** | *"… drugega odstavka 118. člena"* | Art. 118, struck: the same leftover in three articles |

🟢 **Cleared on review (3):** two *"ne glede na"* clauses in ZZVZZ 79.b over struck ZSReg Arts. 50 and 52, which have no effect, and a wording slip in ZUTD 161(1) (*"prejšnjega odstavka"* for Art. 160). The reasons are in [`data/reading/refs/review.jsonl`](data/reading/refs/review.jsonl).

Every one is recorded by a theorem the kernel checks. The offence in ZTro-1:

```lean
/-- Internal references to an article not in force, as (citing, cited). -/
theorem ztro1_refs_to_not_in_force :
    (ztro1Refs.filter (fun r => ztro1NotInForceIds.contains r.cited)).map
      (fun r => (r.citing, r.cited)) = [("103", "33")] := by decide +kernel
```

Quotes and both readings: [`results/second_readings.md`](results/second_readings.md). **798** more candidates wait for their readings (561 cite a repealed article, 87 an article that does not exist), and Lean lists 69 references to a paragraph that is missing or not in force (e.g. ZZK-1 249 cites *"petega odstavka 12. člena"*, but Art. 12 has one paragraph).

### What the source data taught us

Turning PIS texts into Lean exposed problems in the texts themselves. The parser handles each one and a test pins it:

- **Operative law tagged as an error.** PIS tags some elements `napaka`, but they hold real text: the 60-day cap on notice in ZDR-1 Art. 94(2) is one.
- **Garbled headers.** *"1. len"* for *"1. člen"*, *"7 člen"* without the dot, *"25. a člen"* and *"5a. člen"* for lettered articles, and a header run into its own first paragraph (*"14. člen Sodnik …"*, ZSS).
- **Letters before the number.** *"a165.a člen"* (ZKP) is not Art. 165.a but a separate article inserted next to it; 38 articles are numbered this way.
- **Repeal in many spellings.** *"(prenehal veljati), (prenehal veljati)"*, *"(črta)"*, or a marker on each paragraph instead of the article.
- **Articles out of place.** ZVRS lists *"34.–37. člen (prenehal veljati)"* between Arts. 28 and 29, while Art. 34 also stands in place with its text.
- **Typos in operative text:** *"Ta zakona začne veljati"*, *"začne, veljati"*.

## The contract checker

The law in Lean is the reference; a contract is what gets checked. The checker compares an employment contract with ZDR-1 and with itself: notice (Art. 94), probation (125), working hours and overtime (143, 144), annual leave (159), pay day (134) and the required contents (31). Each value carries **its clause id and a verbatim quote**; a script reads the number, unit or date from the quote again and rejects a mismatch. Lean decides every outcome. On a [made-up contract with planted problems](docs/examples/contracts/planted.md), 17 checks fail and 2 more fail unless an exception applies ([report](results/contract_planted.md)). Some of them:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/contract-en-dark.svg">
  <img alt="Contract checks, six of 39: five fail (employee notice 90 days over the 60-day cap; employer notice 30 days below the 46-day minimum; probation of 8 months; 42 hours a week; clauses disagree on the employee's notice), one passes" src="docs/img/contract-en-light.svg">
</picture>

A field the contract does not state is never guessed: its checks come out *not stated*, never *passed*. What depends on a collective agreement, a date or an unsettled reading is shown as such. Contracts are entered into the schema by hand; reading them with LLMs is **parked** ([#9](https://github.com/zkokelj/lean-slovenian-law/pull/9), closed unmerged). The results are checks to review, not legal advice, and no lawyer has reviewed the rules. Details and open legal questions: [`docs/contract-checker.md`](docs/contract-checker.md).

## EU law

**References.** Slovenian acts cite EU law all the time. 13,914 citations of 1,745 EU acts in 294 Slovenian acts are typed Lean data with their quotes, checked against a pinned snapshot of Cellar, the database of the EU Publications Office. The kernel proves that every cited act is in the snapshot except in 14 citations, that every cited article is in its act's article list (where one is held) except in 2, and that every written date matches except in 14. Example: ZIUETDS Art. 20 cites Regulation *2016/697* of 27 April 2016, which does not exist; the GDPR, *2016/679*, has that date. These are candidates found in PIS text, not checked against the *Uradni list RS*: [`results/eu_references.md`](results/eu_references.md).

**An EU act in Lean (pilot).** Directive (EU) 2019/1152 on working conditions, from the Slovenian text of the Official Journal: 26 articles and 71 internal references, all proved to cite a provision that exists. No rule of the directive is encoded, and nothing here says whether ZDR-1 transposes it correctly. See [`docs/eu-directive-2019-1152.md`](docs/eu-directive-2019-1152.md).

## What's next

- [x] Every law in force, the Constitution, ratifications and still-applied older laws in Lean (2,079 acts)
- [x] 85,765 references extracted and checked by the kernel
- [x] 69 suspicious references read twice; 14 dangling ones confirmed on review
- [ ] Read the 798 waiting candidates, then publish the list as a report on errors in Slovenian law
- [ ] Read article mentions that name no act (*"drugega odstavka 161. člena"*) and publish how many references are covered
- [ ] Link *"zakon, ki ureja …"* (*"the law that regulates …"*), the most common form of reference left unlinked
- [ ] Check findings against the *Uradni list RS* and the amendment history
- [ ] Decrees and rules (uredbe, pravilniki), then more EU acts in Slovenian, starting with the GDPR

## Why it matters

- 🏛️ **Better legislation.** A ready list of references to repealed, annulled or non-existent provisions, for whoever drafts the next amendment.
- 📑 **Checking consolidated texts.** Successive NPB versions in Lean can be compared with each other and with the amending acts.
- 📝 **Contract review.** Statutory floors, caps and internal contradictions found mechanically, each traced to a clause and a paragraph of law. Employment contracts first, then consumer contracts and obligations.
- ⚙️ **Compliance as code.** Typed rules that payroll and HR software can query: *"what is the minimum notice for this employee today?"*, answered with its legal source.
- 🤖 **Grounding for AI.** An LLM answering questions about Slovenian law can be checked against a structure it cannot hallucinate: an article either exists in the corpus or it doesn't.
- 🎓 **Teaching and research.** A machine-checkable map of how 2,079 Slovenian acts refer to each other.

## Run it

Needs [elan](https://github.com/leanprover/elan) (Lean 4.36, no Mathlib) and [uv](https://docs.astral.sh/uv/).

```bash
lake build                               # build the corpus and check every theorem
uv run pytest -q                         # parser, extractors, golden counts
uv run python -m sltools.gen_lean        # regenerate SlLaw/Gen/ from data/raw/ (byte-identical)
uv run python -m sltools.show ZDR1 94    # print an article as parsed
uv run python -m sltools.contract        # contract checks on the example contracts
uv run python -m sltools.lean_guard      # no sorry, native_decide, axioms or Mathlib
uv run python -m sltools.readme_charts   # regenerate the graphics in this README
```

<details>
<summary><b>Repository map</b></summary>

```
SlLaw/Kernel/      hand-written: what an article, a reference and a resolved reference are
SlLaw/Gen/<act>/   generated: articles, paragraphs, references, certificates, theorems
SlLaw/Gen/EURefs/  generated: citations of EU law, checked against the Cellar snapshot
SlLaw/Gen/EU/      generated: EU acts converted from the Slovenian text
SlLaw/Rules/       ZDR-1 rules in Lean (Art. 94 notice periods, working time, leave)
SlLaw/Contract/    the contract schema and its checks
SlLaw/Logic/       logic kernel vendored from lexifina/lean-us-law (CC0)
tools/sltools/     Python: parse PIS JSON, extract references, generate Lean, reports
data/raw/          pinned PIS texts + SHA256SUMS
data/reading/      the readings behind every reading-based finding
results/           generated reports: findings, second readings, contract checks
docs/STATUS.md     detailed status, data quirks, open questions
```

</details>

## Sources, credits, license

- **Texts:** [PIS, Pravno-informacijski sistem RS](https://pisrs.si). Official legislative texts are not protected by copyright in Slovenia (Art. 9(1)(2) ZASP). PIS open data is CC BY 4.0. Cite the *Uradni list RS*.
- **Inspiration and logic kernel:** [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law), the same idea for US law (CC0, see [`THIRD_PARTY.md`](THIRD_PARTY.md)).
- **License:** code, generated Lean and documentation under [Apache 2.0](LICENSE); attributions in [`NOTICE`](NOTICE).

<br>

<!-- ─────────────────────────────── SLOVENŠČINA ─────────────────────────────── -->

---

---

<a id="slovenscina"></a>

<div align="center">

# 🇸🇮 Slovenska različica

**Členi, odstavki in sklici 2.079 slovenskih zakonov kot podatki, ki jih preveri dokazovalni pomočnik.**

[English ↑](#slovenian-law-in-lean-4) · **Slovenščina**

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/kpis-sl-dark.svg">
  <img alt="2.079 zakonov v Lean, 63.398 členov, 177.459 odstavkov, 85.765 preverjenih sklicev, 30.379 izrekov v Lean" src="docs/img/kpis-sl-light.svg">
</picture>

## Zamisel

Slovenski zakoni so dolgi, velikokrat spremenjeni in polni medsebojnih sklicev: *»prvega odstavka 31. člena tega zakona«*, *»iz prejšnjega odstavka«*, *»14. člena Zakona o delovnih razmerjih«*. Po desetletjih sprememb nekateri sklici kažejo na odstavke, ki so prenehali veljati, ki jih je razveljavilo Ustavno sodišče ali ki jih nikoli ni bilo. Sistematično jih ne preverja nihče.

Projekt pretvori pravo v podatke v jeziku [Lean 4](https://lean-lang.org), tako da lahko stroj preveri sklice, ki jih najde, vsako preverjanje pa je mogoče izslediti do točnih besed uradnega besedila.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-sl-dark.svg">
  <img alt="Drugi odstavek 94. člena ZDR-1 ob istem pravilu kot funkciji v Lean: 15 dni, 30 dni, največ 60 dni" src="docs/img/hero-sl-light.svg">
</picture>

> [!IMPORTANT]
> To je raziskovalni projekt, ne pravni nasvet. Temelji na prečiščenih besedilih (NPB) iz PIS, ki so le informativna. Verodostojen je samo *Uradni list RS*. Ugotovitve so **kandidati za pregled**; nobene ni preveril pravnik.

## Kako deluje

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pipeline-sl-dark.svg">
  <img alt="Postopek: 1 shrani besedilo iz PIS, 2 razčleni, 3 poišči 85.765 sklicev, 4 dokaži z jedrom Lean, 5 dvojno branje" src="docs/img/pipeline-sl-light.svg">
</picture>

1. **Shrani.** Prečiščeno besedilo vsakega zakona se iz PIS prenese enkrat in shrani z vrednostjo sha256 in oznako različice. Vsak rezultat je mogoče izslediti do točnih bajtov.
2. **Razčleni.** Python besedilo pretvori v drevo: člen → odstavek → točka. Ohrani člene s črko (`217.č`), statuse, kot je *»(črtan)«*, in besedilo, ki ga PIS označi kot »napako«, čeprav je v resnici veljavno pravo. Odstavki so oštevilčeni po mestu v členu, kar se v približno 140 členih razlikuje od natisnjene številke.
3. **Poišči sklice.** Poišče sklice, katerih obliko prepozna: notranje (*»… člena tega zakona«*), sklice na drug zakon (po naslovu ali kratici) in *»prejšnji člen / odstavek«*. [Vseh sklicev ne najde](#cesa-ne-najde).
4. **Dokaži.** Iz vsakega zakona nastane koda v Lean. Izreki, ki jih preveri jedro Lean, potrdijo, da vsak izluščeni sklic kaže na obstoječ člen, ali pa naštejejo točno tiste, ki ne. Izreki govorijo o izluščenih podatkih; pravilnost samega luščenja je preverjena s testi, ni pa dokazana. Brez `sorry`, brez lastnih aksiomov, brez `native_decide`.
5. **Dvojno branje.** Dokaz lahko pove, da se *»ta sklic nanaša na razveljavljen odstavek«*. Ali gre za napako ali za namerno prehodno določbo, pa pokaže šele branje. Vsak kandidat dobi dve ločeni branji, ocena pa velja le, če se ujemata.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/layers-sl-dark.svg">
  <img alt="Tri oznake: mehansko (Python, preverjeno s testi), dokazano (preveri jedro Lean), branje (dve ločeni branji se ujemata)" src="docs/img/layers-sl-light.svg">
</picture>

## Zbirka zakonov

Obligacijski zakonik (OZ), gospodarske družbe (ZGD-1), pravdni in kazenski postopek (ZPP, ZKP), kazenski zakonik (KZ-1), delovna razmerja (ZDR-1) ter davki, insolventnost, bančništvo, zavarovalništvo, pokojnine in javna uprava ter vsi drugi veljavni zakoni, od pomorskega prava (PZ) in kapitalskega trga do policije, šol, energije, okolja in lokalne samouprave: **2.079 zakonov**: Ustava (URS) in vsi veljavni slovenski zakoni; 1.285 zakonov o ratifikaciji mednarodnih pogodb, le z lastnimi členi zakona o ratifikaciji (navadno štirimi: ratifikacija, besedilo pogodbe, kdo skrbi za izvajanje, začetek veljavnosti), brez besedila same pogodbe; in 42 starejših zakonov, ki so po PIS prenehali veljati, a se še uporabljajo, na primer Zakon o obligacijskih razmerjih (ZOR), kazenski zakonik iz leta 1994 (KZ) in ZPIZ-1. Njihove vrstice v `data/acts.json` imajo datum »velja do« iz PIS.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/acts-sl-dark.svg">
  <img alt="Členi po zakonih: ZOR 1.105, OZ 1.060, PZ 1.031, ZGD-1 843, ZZavar-1 692 in drugi; 2.059 manjših zakonov ima 51.079 členov" src="docs/img/acts-sl-light.svg">
</picture>

| Preverjeni sklici | Število |
|---|---:|
| Notranji (*»… člena tega zakona«*) | 54.870 |
| Med zakoni (*»… člena Zakona o …«*, *»(… člen KZ-1)«*) | 5.311 |
| Relativni (*»prejšnji člen«*, *»prejšnjega odstavka«*) | 25.584 |
| **Skupaj** | **85.765** |

<a id="cesa-ne-najde"></a>
**Česa ne najde.** To so sklici, ki jih prepoznajo naši vzorci, ne vsi, ki obstajajo. Člen, naveden brez imena zakona (*»drugega odstavka 161. člena«*), se prebere le v oklepaju; po vzorcu 40 takih navedb ocenjujemo, da tako manjka od 1.300 do 2.800 notranjih sklicev. Tudi *»zakon, ki ureja …«* še ni povezan. Odstavki, navedeni v drugem zakonu, so zapisani, a niso preverjeni. Znane vrzeli so naštete v [`docs/STATUS.md`](docs/STATUS.md).

## Kaj je projekt našel

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/finding-sl-dark.svg">
  <img alt="Peti odstavek 88. člena ZDR-1 se dvakrat sklicuje na »naslov iz prejšnjega odstavka«; četrti odstavek je razveljavilo Ustavno sodišče; Lean sklic dokaže, obe branji ga ocenita kot visečega" src="docs/img/finding-sl-light.svg">
</picture>

Večina sklicev na razveljavljeno besedilo je v redu: prehodne določbe se na staro besedilo sklicujejo namenoma. **69** sumljivih sklicev je bilo prebranih dvakrat, viseče pa je še enkrat preveril pregled:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/verdicts-sl-dark.svg">
  <img alt="Drugo branje in pregled: 14 visečih, 51 namernih ali neškodljivih, 3 nejasni, 1, pri katerem se branji razlikujeta" src="docs/img/verdicts-sl-light.svg">
</picture>

### 14 visečih sklicev

🔴 **Veljavno pravilo se opira na besedilo, ki ga ni več (9).** Dva sta v prekrških z globami, kjer mora zakon natančno določiti, kaj se kaznuje.

| Kje | Besedilo | Kaže na |
|---|---|---|
| **ZTro-1 103(1), 6. točka** | prekršek, od 800 do 10.000 €: *»(drugi odstavek 33. člena)«* | 33. člen, črtan |
| **ZZVZZ 95(1), 1. točka** | prekršek, od 400 do 12.000 €: obveznosti *»iz 9. člena tega zakona«* | 9. člen, prenehal veljati |
| **ZZVZZ 56(3)** | višja prispevna stopnja za kršitev obveznosti *»iz 9. člena«* | 9. člen, prenehal veljati |
| **ZTFI-1 332(9)** | *»šesti odstavek 257.a člena tega zakona«* | 257.a člen, ki ga ni |
| **ZTFI-1 365(1), 3. točka** | *»se smiselno uporablja 338. člen tega zakona«* | 338. člen, črtan |
| **ZDR-1 88(5)** | *»naslovu iz prejšnjega odstavka«*, dvakrat | 88(4), razveljavilo Ustavno sodišče (15/17) |
| **ZDru-1 49(2)** | *»evidenčno knjigo iz prejšnjega člena«* | 48. člen, črtan |
| **ZVO-2 233(13), 4. točka** | *»v roku iz prejšnjega odstavka«* | 233(12), prenehal veljati; rok je v 233(11) |
| **GZ-1 11(3)** | *»zahtevi iz 146. in 150. člena«* | 146. člen, razveljavilo Ustavno sodišče (47/25) |

🟠 **Manjka en del naštevanja (5).** Pravilo še deluje prek ostalih.

| Kje | Besedilo | Kaže na |
|---|---|---|
| **ZIZ 142(3)** | *»(138., 139. in 140. člen)«* | 140. člen, črtan |
| **ZFPPIPP 305(1)** | *»v 306., 307. ali 308. členu«* | 307. člen, črtan |
| **ZTFI-1 476, 494, 520** | *»… drugega odstavka 118. člena«* | 118. člen, črtan: isti ostanek v treh členih |

🟢 **Neškodljivi ob pregledu (3):** dve določbi *»ne glede na«* v 79.b členu ZZVZZ nad črtanima 50. in 52. členom ZSReg, ki nimata učinka, in besedna napaka v ZUTD 161(1) (*»prejšnjega odstavka«* namesto 160. člena). Razlogi so v [`data/reading/refs/review.jsonl`](data/reading/refs/review.jsonl).

Vsakega zapiše izrek, ki ga preveri jedro Lean. Prekršek v ZTro-1:

```lean
/-- Internal references to an article not in force, as (citing, cited). -/
theorem ztro1_refs_to_not_in_force :
    (ztro1Refs.filter (fun r => ztro1NotInForceIds.contains r.cited)).map
      (fun r => (r.citing, r.cited)) = [("103", "33")] := by decide +kernel
```

Navedki in obe branji: [`results/second_readings.md`](results/second_readings.md). Na branje čaka še **798** kandidatov (561 se sklicuje na člen, ki je prenehal veljati, 87 na člen, ki ga ni), Lean pa našteje še 69 sklicev na odstavek, ki ga ni ali ne velja (npr. ZZK-1 249 navaja *»petega odstavka 12. člena«*, 12. člen pa ima en odstavek).

### Kaj so pokazali izvorni podatki

Pretvorba besedil PIS v Lean je razkrila napake v samih besedilih. Razčlenjevalnik vsako obravnava, test pa jo zabeleži:

- **Veljavno besedilo, označeno kot napaka.** PIS nekatere elemente označi z `napaka`, vsebujejo pa pravo besedilo: tak je tudi 60-dnevni zgornji odpovedni rok v drugem odstavku 94. člena ZDR-1.
- **Pokvarjeni naslovi členov.** *»1. len«* namesto *»1. člen«*, *»7 člen«* brez pike, *»25. a člen«* in *»5a. člen«* pri členih s črko in naslov, zlit s prvim odstavkom (*»14. člen Sodnik …«*, ZSS).
- **Črke pred številko.** *»a165.a člen«* (ZKP) ni 165.a člen, temveč samostojen člen, vrinjen ob njem; tako je oštevilčenih 38 členov.
- **Različni zapisi prenehanja veljavnosti.** *»(prenehal veljati), (prenehal veljati)«*, *»(črta)«* ali oznaka pri vsakem odstavku namesto pri členu.
- **Členi na napačnem mestu.** ZVRS navaja *»34.–37. člen (prenehal veljati)«* med 28. in 29. členom, 34. člen pa stoji tudi na svojem mestu z besedilom.
- **Tipkarske napake v veljavnem besedilu:** *»Ta zakona začne veljati«*, *»začne, veljati«*.

## Preverjanje pogodb

Pravo v Lean je merilo, pogodba pa je tisto, kar se preverja. Pogodba o zaposlitvi se primerja z ZDR-1 in sama s seboj: odpovedni roki (94. člen), poskusno delo (125.), delovni čas in nadurno delo (143., 144.), letni dopust (159.), plačilni dan (134.) in obvezne sestavine (31.). Vsaka vrednost ima **oznako določbe in dobesedni navedek**; skripta iz navedka znova prebere število, enoto ali datum in neujemanje zavrne. O vsakem izidu odloči Lean. Na [izmišljeni pogodbi s podtaknjenimi napakami](docs/examples/contracts/planted.md) 17 kontrol ne ustreza, 2 pa ne ustrezata, razen če velja izjema ([poročilo](results/contract_planted.md)). Nekaj primerov:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/contract-sl-dark.svg">
  <img alt="Kontrole pogodbe, šest od 39: pet jih ne ustreza (odpovedni rok delavca 90 dni nad mejo 60 dni; odpovedni rok delodajalca 30 dni pod minimumom 46 dni; poskusno delo 8 mesecev; 42 ur na teden; določbi o odpovednem roku delavca si nasprotujeta), ena ustreza" src="docs/img/contract-sl-light.svg">
</picture>

Podatka, ki ga pogodba ne navaja, sistem nikoli ne ugiba: kontrola je takrat *ni navedeno*, nikoli *ustreza*. Kar je odvisno od kolektivne pogodbe, datuma ali nerešenega vprašanja razlage, je tako tudi označeno. Pogodbe se v shemo vnašajo ročno; branje z jezikovnimi modeli je **začasno ustavljeno** ([#9](https://github.com/zkokelj/lean-slovenian-law/pull/9), zaprto brez združitve). Rezultati so kontrole za pregled, ne pravni nasvet, in pravil ni pregledal noben pravnik. Podrobnosti in odprta pravna vprašanja: [`docs/contract-checker.md`](docs/contract-checker.md).

## Pravo EU

**Sklici.** Slovenski zakoni se ves čas sklicujejo na pravo EU. 13.914 navedb 1.745 aktov EU v 294 slovenskih aktih je v Lean zapisanih skupaj z navedki in preverjenih ob shranjenem posnetku zbirke Cellar Urada za publikacije EU. Jedro dokaže, da je vsak navedeni akt v posnetku, razen pri 14 navedbah, da je vsak navedeni člen na seznamu členov akta (kjer ga imamo), razen pri 2, in da se vsak zapisani datum ujema, razen pri 14. Primer: 20. člen ZIUETDS navaja Uredbo *2016/697* z dne 27. aprila 2016, ki ne obstaja; ta datum ima Splošna uredba o varstvu podatkov, *2016/679*. To so kandidati iz besedil PIS, ki niso preverjeni ob *Uradnem listu RS*: [`results/eu_references.md`](results/eu_references.md).

**Akt EU v Lean (poskus).** Direktiva (EU) 2019/1152 o delovnih pogojih, iz slovenskega besedila Uradnega lista EU: 26 členov in 71 notranjih sklicev, za vse je dokazano, da kažejo na obstoječo določbo. Nobeno pravilo direktive ni zapisano kot pravilo in nič tukaj ne pove, ali jo ZDR-1 pravilno prenaša. Glej [`docs/eu-directive-2019-1152.md`](docs/eu-directive-2019-1152.md).

## Naslednji koraki

- [x] Vsi veljavni zakoni, Ustava, zakoni o ratifikaciji in starejši zakoni, ki se še uporabljajo, v Lean (2.079 aktov)
- [x] 85.765 sklicev izluščenih in preverjenih z jedrom Lean
- [x] 69 sumljivih sklicev prebranih dvakrat; 14 visečih potrdil pregled
- [ ] Prebrati 798 čakajočih kandidatov in seznam objaviti kot poročilo o napakah v slovenskih zakonih
- [ ] Prebrati navedbe členov brez imena zakona (*»drugega odstavka 161. člena«*) in objaviti, kolikšen del sklicev je zajet
- [ ] Povezati *»zakon, ki ureja …«*, najpogostejšo obliko sklica, ki še ni povezana
- [ ] Preveriti ugotovitve ob *Uradnem listu RS* in zgodovini sprememb
- [ ] Uredbe in pravilniki, nato še drugi akti EU v slovenščini, najprej Splošna uredba o varstvu podatkov

## Zakaj je to pomembno

- 🏛️ **Boljša zakonodaja.** Seznam sklicev na črtane, razveljavljene ali neobstoječe določbe, pripravljen za pripravljavca naslednje novele.
- 📑 **Preverjanje prečiščenih besedil.** Zaporedne različice NPB v Lean je mogoče primerjati med seboj in s spreminjevalnimi zakoni.
- 📝 **Pregled pogodb.** Zakonski minimumi, zgornje meje in notranja nasprotja, najdeni strojno in vsak povezan z določbo pogodbe ter odstavkom zakona. Najprej pogodbe o zaposlitvi, nato potrošniške pogodbe in obligacije.
- ⚙️ **Skladnost kot koda.** Tipizirana pravila, ki jih lahko vpraša programska oprema za plače in kadre: *»kakšen je danes najkrajši odpovedni rok za tega delavca?«*, z odgovorom in pravno podlago.
- 🤖 **Opora za umetno inteligenco.** Odgovore jezikovnega modela o slovenskem pravu je mogoče preveriti ob strukturi, ki si je ne more izmisliti: člen v zbirki obstaja ali pa ne.
- 🎓 **Poučevanje in raziskovanje.** Strojno preverljiv zemljevid tega, kako se 2.079 slovenskih zakonov sklicuje drug na drugega.

## Zagon

Potrebujete [elan](https://github.com/leanprover/elan) (Lean 4.36, brez Mathlib) in [uv](https://docs.astral.sh/uv/).

```bash
lake build                               # zgradi zbirko in preveri vse izreke
uv run pytest -q                         # razčlenjevalnik, iskanje sklicev, zlate vrednosti
uv run python -m sltools.gen_lean        # ponovno ustvari SlLaw/Gen/ iz data/raw/ (bajtno enako)
uv run python -m sltools.show ZDR1 94    # izpiše razčlenjen člen
uv run python -m sltools.contract        # kontrole na primerih pogodb
uv run python -m sltools.lean_guard      # brez sorry, native_decide, aksiomov in Mathlib
uv run python -m sltools.readme_charts   # ponovno ustvari slike v tem dokumentu
```

## Viri, zahvale, licenca

- **Besedila:** [PIS, Pravno-informacijski sistem RS](https://pisrs.si). Uradna besedila s področja zakonodaje niso avtorskopravno varovana (2. točka prvega odstavka 9. člena ZASP). Odprti podatki PIS so pod licenco CC BY 4.0. Navajajte *Uradni list RS*.
- **Navdih in logično jedro:** [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law), ista zamisel za pravo ZDA (CC0, glej [`THIRD_PARTY.md`](THIRD_PARTY.md)).
- **Licenca:** koda, ustvarjena koda Lean in dokumentacija pod licenco [Apache 2.0](LICENSE); navedbe virov v [`NOTICE`](NOTICE).
