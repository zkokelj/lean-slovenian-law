# Directive (EU) 2019/1152 in Lean

Directive (EU) 2019/1152 on transparent and predictable working conditions, Slovenian text, as Lean data: its structure and its references. No rule of the directive is encoded. This is the first EU act in the repository and the trial run for a pipeline meant to take the GDPR next. Not legal advice; no lawyer has checked it.

## What was converted

| | Count |
|---|---:|
| Articles | 26 |
| Units below articles | 88: 47 numbered paragraphs, 4 unnumbered subparagraphs, 37 points (5 of them nested) |
| Chapters | 5 |
| Recitals (separate list, numbers only) | 52 |
| Annexes | 0 |
| Internal references | 71: 44 name the article, 24 name only a paragraph or point, 3 say "tega člena" or "ta odstavek" |
| References to chapters | 2 |
| References to other acts | 29, to 13 acts: 6 in the articles, 20 in the recitals, 3 in the preamble's first citation |

- **Counting references:** one per cited unit. "točk (a) do (e), (g), (k), (l) in (m) člena 4(2)" is nine.
- **Position and label:** every unit has its position among its siblings (`pos`) and its printed label (`addr`), because labels can repeat.
- **Subparagraphs** are units only where there are several. A point is normally cited without its subparagraph, and the check allows for that.
- **Left out:** 15 footnotes, which only give Official Journal citations and full titles, and the signatures.

**Source.** Formex XML from Cellar, CELEX `32019L1152`, UL L 186, 11.7.2019, str. 105, retrieved 27 December 2026. The Slovenian and English files are in `data/eu/acts/32019L1152/`, with sha256, URL and request headers in `source.json`. Cellar builds a new zip for every request, so the zip's hash changes; the hashes are of the XML files inside, which came back identical in three downloads. This is the act as published in 2019, not a consolidated text.

| File | Content |
|---|---|
| `SlLaw/Kernel/EuActs.lean` | Definitions and checks for EU acts, hand-written |
| `SlLaw/Gen/EU/Dir2019_1152/{Articles,Refs,Facts}.lean` | Generated data and theorems |
| `data/eu/acts/32019L1152/refs.csv` | Every reference with its quoted words, and what was not extracted |
| `tools/sltools/formex*.py` | Parser, reference extractor, generator, fetcher, cross-checks |

## Running it

```sh
uv run python -m sltools.formex_lean                          # regenerate, offline
lake build SlLaw.Gen.EU.Dir2019_1152.Facts
uv run pytest tests/test_formex.py tests/test_formex_refs.py
uv run python -m sltools.formex_check                         # Slovenian against English
uv run python -m sltools.formex_check --lean-eu-law DIR       # also against a clone of lean-eu-law
uv run python -m sltools.formex_fetch 32019L1152              # fetch and pin again (network)
```

To add an act: fetch it, then add a line to `ACTS` in `formex_lean.py`. The XML parser refuses any file with a DOCTYPE, so no entity or DTD is loaded, and accepts only plain `.xml` names from the zip. An XML element it does not know is an error.

## What the theorems say

All are in `Facts.lean`, proved by `decide +kernel`, with no `sorry`, own axioms or `native_decide`.

| Theorem | Statement about the generated data |
|---|---|
| `refs_unresolved` | The list of internal references that do not name exactly one existing unit is empty |
| `refs_exist` | So each of the 71 cites an article of the act and, where it names one, a paragraph or point in it |
| `refs_article_missing`, `refs_paragraph_missing` | The same for articles and numbered paragraphs, through the checks used for Slovenian acts (`Refs.lean`, `Paragraphs.lean`) |
| `refs_placed` | Each reference stands in a unit that exists |
| `chapter_refs_resolve` | Both cited chapters exist |
| `units_ordered`, `repeated_labels`, `paragraphs_consecutive` | Units nest properly, no label repeats, paragraphs run 1, 2, 3 |
| `chapters_partition` | Each article is in exactly one chapter, in order |

They do not say:

- that the parser or extractor read the text correctly. The checks below are the evidence for that;
- that a reference points to the *right* provision, only that the provision exists;
- anything about the other acts cited, or about whether this directive is in force. `status := .inForce` on an article means only that the text does not mark it as deleted;
- anything about Slovenian law.

## Cross-checks

**Slovenian against English.** No difference in articles, units, printed labels, chapters, recital numbers or footnotes. The numbers and point labels occurring in each unit and recital are also the same in both languages, so neither language cites a different number.

**Hand reading.** The enacting terms were read and the internal references listed before the extractor was run; the list is in `tests/test_formex_refs.py`. The extractor found the same 71, with no extra and none missing: precision and recall 71/71. The two chapter references and 26 other-act references in the articles and recitals were checked the same way after the run and are also complete.

Two limits. It was one reading, by the same agent that wrote the extractor, not an independent second one. And the extractor was written with this text in view, so 100% here says little about other acts.

Two phrases are deliberately not extracted, since they point back to something already named: "navedene točke" (Art. 4(3)) and "navedenega člena" (recital 46).

The CELEX numbers of all 13 other acts exist in Cellar (checked 27 December 2026). All were in force except 91/533/EGS, which this directive repeals.

**GustavFredrikson/lean-eu-law** (commit `00018d6`, from English Markdown). Both have the same 26 articles. Every difference in units:

| Article | Here | There | Why |
|---|---|---|---|
| 4 | 20 points | 17 | It flattens nested points and keeps one of each label. So (c)(i), (m)(i) and point (i) share one entry, and (c)(ii) and (m)(ii) another |
| 11 | Subparagraphs 1 and 2 | Paragraphs 1 and 2 | Convention: the article has two unnumbered paragraphs |
| 1(5) | Subparagraphs 1 and 2 | One, called `sp-1` | Convention: it counts only the ones after the first |
| 2, 3, 13, 14, 16, 17, 19, 22 to 26 | No paragraph, because none is numbered | `p-1` | Convention |

References: 71 here, 14 there. All 14 are also found here. The rest is missing there for reasons visible in its `tools/eu_refs.py`:

- It reads "Article 4" but not the plural "Articles 12 and 13". That loses 19 of the 31 pairs of citing and cited article: 1→7, 9, 10, 12, 13; 14→8 to 13; 22→6 to 13.
- It never gets a paragraph or point of an internal reference: its pattern needs a letter or digit right after the closing bracket, so "Article 4(2)" becomes "Article 4".
- It does not read references without an article number ("paragraph 1", "this Article").

## Beside ZDR-1

**A first reading: not proved, not checked by a second reader, and not a judgement on whether transposition is correct or complete.** The table puts provisions side by side that appear to concern the same thing. "Not found" means only that this reading found nothing in ZDR-1; other acts, collective agreements and case law were not searched. ZDR-1 Art. 1(1), point 16, names this directive.

The directive binds Member States, so its minimums are a check on ZDR-1, not rules for a private employment contract. ZDR-1 is quoted from NPB 14, which is informational; only the Uradni list RS is authoritative. Quotes are checked against the pinned texts by a test; " … " marks an omission.

| Topic | Directive 2019/1152 | ZDR-1 | Note from the first reading |
|---|---|---|---|
| Duty to inform | **4(1)** »da se od delodajalcev zahteva, da delavce obvestijo o bistvenih vidikih delovnega razmerja« | **31(1)** »Pogodba o zaposlitvi mora vsebovati:«; **17(1)** »Pogodba o zaposlitvi se sklene v pisni obliki.« | ZDR-1 works through the content of the written contract |
| Parties | **4(2)(a)** »identiteto strank v delovnem razmerju;« | **31(1)** »podatke o pogodbenih strankah z navedbo njunega prebivališča oziroma sedeža« | |
| Place of work | **4(2)(b)** »kraj opravljanja dela; kadar ni stalnega ali glavnega kraja opravljanja dela, načelo, da je delavec zaposlen na različnih krajih« | **31(1)** »kraj opravljanja dela; če ni naveden točni kraj, velja, da delavec opravlja delo na sedežu delodajalca« | Different wording where there is no fixed place |
| Work | **4(2)(c)** »naziv, zahtevnost, vrsto ali kategorijo dela, za katerega je delavec zaposlen« | **31(1)** »naziv delovnega mesta oziroma vrsto dela, s kratkim opisom dela« | |
| Start date | **4(2)(d)** »datum začetka delovnega razmerja;« | **31(1)** »datum nastopa dela« | |
| Fixed term | **4(2)(e)** »datum prenehanja ali predvideni čas trajanja delovnega razmerja;« | **31(1)** »čas, za katerega je sklenjena pogodba o zaposlitvi, razlog za sklenitev pogodbe o zaposlitvi za določen čas« | ZDR-1 also asks for the reason |
| User undertakings (agency work) | **4(2)(f)** »identiteto podjetij uporabnikov, takoj, ko so znana;« | Not in Art. 31; Arts. 59 to 63 on agency work were not compared | |
| Probation as information | **4(2)(g)** »trajanje in pogoje morebitne poskusne dobe;« | **125(1)** »V pogodbi o zaposlitvi se delavec in delodajalec lahko dogovorita o poskusnem delu.« | Not a separate item in Art. 31(1) |
| Training as information | **4(2)(h)** »morebitno pravico do usposabljanja, ki ga zagotovi delodajalec;« | **31(1)** »določilo o usposabljanju, ki ga zagotovi delodajalec« | |
| Paid leave | **4(2)(i)** »trajanje plačanega dopusta, do katerega je delavec upravičen« | **31(1)** »določilo o letnem dopustu oziroma načinu določanja letnega dopusta« | |
| Ending the relationship | **4(2)(j)** »postopek, ki ga morata delodajalec in delavec upoštevati, vključno s formalnimi zahtevami in dolžino odpovednih rokov« | **31(1)** »dolžino odpovednih rokov« | Art. 31(1) names the notice periods, not the procedure |
| Pay | **4(2)(k)** »plačilo, vključno z začetnim osnovnim zneskom, morebitne druge sestavine, navedene ločeno, ter pogostost in način izplačevanja« | **31(1)** »določilo o znesku osnovne plače delavca v eurih«, »plačilnem obdobju, plačilnem dnevu in o načinu izplačevanja plače« | |
| Predictable working time | **4(2)(l)** »dolžino delavčevega običajnega delovnega dne ali tedna ter morebitne ureditve nadurnega dela in pripadajočega plačila« | **31(1)** »določilo o dnevnem ali tedenskem delovnem času in razporeditvi delovnega časa« | Overtime is not named in Art. 31(1) |
| Unpredictable work | **4(2)(m)** »načelu, da je urnik dela spremenljiv, številu zajamčenih plačanih ur in plačilu za delo, opravljeno poleg teh zajamčenih ur;« | Not found | See Arts. 10 and 11 below |
| Collective agreements | **4(2)(n)** »morebitne kolektivne pogodbe, ki urejajo delovne pogoje delavca« | **31(1)** »navedbo kolektivnih pogodb, ki zavezujejo delodajalca oziroma splošnih aktov delodajalca« | |
| Social security | **4(2)(o)** »identiteto nosilcev socialne varnosti, ki so prejemniki socialnih prispevkov, vezanih na delovno razmerje« | **11(2)** »Delodajalec je dolžan delavca prijaviti v obvezno pokojninsko, invalidsko in zdravstveno zavarovanje … in mu izročiti fotokopijo prijave v 15 dneh od nastopa dela.« | A copy of the registration, not a contract item |
| Information by reference | **4(3)** »podane v obliki sklica na zakone in druge predpise ali kolektivne pogodbe, ki urejajo navedene točke« | **31(2)** »v sedmi, deveti, deseti, enajsti in dvanajsti alineji prejšnjega odstavka, stranki lahko sklicujeta na zakone, kolektivne pogodbe oziroma splošne akte delodajalca« | ZDR-1 also allows reference to the employer's own acts |
| When to inform | **5(1)** »v obdobju, ki se začne prvi delovni dan in konča najpozneje sedmi koledarski dan« | **17(2)** »pisni predlog pogodbe o zaposlitvi praviloma tri dni pred predvideno sklenitvijo, pisno pogodbo o zaposlitvi pa ob njeni sklenitvi« | |
| Work abroad | **7(1)** »državo ali države, v katerih naj bi se delo v tujini opravljalo, in njegovo predvideno trajanje;« | **209(1)** »trajanju dela v tujini«, »pogojih vrnitve v Slovenijo« | The country is not a separate item in Art. 209(1) |
| Probation: length | **8(1)** »države članice zagotovijo, da trajanje take poskusne dobe ne presega šest mesecev« | **125(2)** »Poskusno delo traja največ šest mesecev.« | Same number |
| Probation: fixed term | **8(2)** »trajanje take poskusne dobe sorazmerno s pričakovanim trajanjem pogodbe in naravo dela« | **125(2)** »se trajanje poskusnega dela določi sorazmerno trajanju te pogodbe in naravi dela« | |
| Probation: renewal | **8(2)** »V primeru podaljšanja pogodbe za enako funkcijo in naloge se v okviru novega delovnega razmerja ne določi nova poskusna doba.« | **125(2)** »Če se sklene nova zaporedna pogodba o zaposlitvi za določen čas za isto delo, ne sme vključevati poskusnega dela.« | |
| Probation: extension | **8(3)** »se poskusna doba lahko ustrezno podaljša glede na trajanje odsotnosti z dela« | **125(2)** »Poskusno delo se lahko podaljša v primeru začasne odsotnosti z dela.« | The directive ties the extension to the length of absence |
| Parallel employment | **9(1)** »da delodajalec delavcu ne prepove zaposlitve pri drugih delodajalcih zunaj urnika dela« | **147(1)** »vendar največ za osem ur na teden, po poprejšnjem soglasju delodajalcev, pri katerih je zaposlen s polnim delovnim časom« | Worth a second reading together with 9(2). Art. 66 covers several part-time jobs |
| Parallel employment: limits | **9(2)** »na podlagi objektivnih razlogov, kot so zdravje in varnost, varovanje poslovne skrivnosti, celovitost javnega sektorja ali preprečevanje nasprotij interesov« | **39(1)** »delavec ne sme brez pisnega soglasja delodajalca za svoj ali tuj račun opravljati del ali sklepati poslov, ki sodijo v dejavnost, ki jo dejansko opravlja delodajalec« | |
| Minimum predictability | **10(1)** »delo poteka v okviru vnaprej določenih referenčnih ur in dni«, »delodajalec delavca o delovni nalogi obvesti vnaprej v razumnem roku« | **148(4)** »Delodajalec mora pisno obvestiti delavce o začasni prerazporeditvi delovnega časa najmanj en dan pred razporeditvijo delovnega časa« | ZDR-1 speaks of rescheduling set hours, not of reference hours |
| Right to refuse an assignment | **10(2)** »ima delavec pravico delovno nalogo odkloniti brez neugodnih posledic« | Not found for this case | |
| Late cancellation | **10(3)** »da je delavec upravičen do nadomestila, če delodajalec po določenem razumen roku prekliče delovno nalogo« | Not found for this case | "razumen roku" is how the Official Journal prints it |
| On-demand contracts | **11** »Kadar države članice dovolijo uporabo pogodb za delo na zahtevo ali podobnih pogodb o zaposlitvi, sprejmejo enega ali več od naslednjih ukrepov« | Not found | It applies only if a Member State allows such contracts |
| Request for another form of work | **12(1)** »delavec z vsaj šestmesečno delovno dobo pri istem delodajalcu« | **49(6)** »po poteku šestih mesecev od sklenitve pogodbe o zaposlitvi oziroma po poteku poskusnega dela, ko traja dlje kot šest mesecev« | |
| Reply to the request | **12(2)** »da delodajalec poda obrazložen pisni odgovor iz odstavka 1 v enem mesecu od zahteve« | **49(5)** »mora delodajalec pisno utemeljiti svojo odločitev najkasneje v 30 dneh« | One month against 30 days |
| Repeated requests | **12(1)** »Države članice lahko omejijo pogostost zahtev, ki sprožijo obveznost iz tega člena.« | **49(7)** »le, če je od predhodno podanega predloga preteklo najmanj eno leto« | |
| Mandatory training: cost | **13** »tako usposabljanje delavcu zagotovi brezplačno« | **170(4)** »nosi stroške tega izobraževanja, izpopolnjevanja in usposabljanja delodajalec« | ZDR-1 ties this to the reasons in 170(2) |
| Mandatory training: time | **13** »se šteje kot delovni čas ter, kadar je mogoče, poteka med delovnim časom« | **170(4)** »Čas izobraževanja, izpopolnjevanja in usposabljanja iz prejšnjega stavka se šteje v delovni čas.« | "Kadar je mogoče … med delovnim časom" has no counterpart in 170(4) |

## Next: the GDPR

The Slovenian GDPR went through the same code in a trial that is not committed: 99 articles, 173 recitals, 745 internal references, and its theorems built in about 12 seconds. Its references have not been checked by hand. Left to do:

- Two references do not resolve. One is a lead (Art. 43(3), below). The other, in Art. 49(3), is an extractor gap: "drugi pododstavek navedenega odstavka" means the paragraph named just before.
- "tega poglavja", sections ("oddelek") and annexes are not extracted.
- Acts named only by a phrase ("navedene direktive") get no CELEX number.
- Acts from about 2024 on, such as the AI Act, also cite in the order "člen 5(1), prvi pododstavek, točka (h)", which is not read yet.

Leads from the trial, comparing Slovenian with English. None is checked against corrigenda:

- **Art. 43(3)** cites "točke (c) odstavka 1 tega člena", but Art. 43(1) has only points (a) and (b). English says point (b).
- **Art. 64(3)** cites paragraphs 5 and 6 for the draft decision and its circulation. English says paragraphs 1 and 5.
- **Recital 106** cites "Uredbe (EU) št. 182/2001". English says 182/2011.
- **Art. 14(2)** prints the label "(c)" twice. English has (c) and (d).
