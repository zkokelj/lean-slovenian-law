# Project status and working notes

Starter kit for a project that (1) formalises Slovenian law in Lean 4, in the spirit of `lexifina/lean-us-law`, and (2) builds a contract-to-Lean checker that tests a contract's invariants against the law and against itself.

Status: implementation done for the ZDR-1 NPB 14 audit (milestones M0–M2), for the contract checker on three example contracts (M3), for references to EU law and one EU directive, for a pilot on ZDR-1 Arts. 142–165 (working time, rest and leave), and for the structure and references of 2,079 acts in all: 63,398 articles, 177,459 paragraphs and 85,765 references that the patterns recognise (not every reference there is; see Known gaps). The checker reads its contracts from a schema filled in by hand; reading contracts with LLMs is parked (PR #9, closed unmerged). The findings in `results/findings.md` are candidates pending owner review and a check against the Uradni list RS; none has been reviewed by a lawyer.

## Contents

```
tools/sltools/         Python: parse PIS JSON, extract references, generate Lean, build the report
SlLaw/                 Lean 4: generated data per act (Gen/), audit theorems (Audit/), Art. 94 and
                       working-time/leave rules (Rules/), vendored logic kernel and coupled limits (Logic/)
tests/                 pytest suite for the Python tooling and the committed outputs
results/               findings.md and findings.csv (generated)
data/
  README.md            what each raw file is, how it was fetched, counting rules
  raw/zdr1_npb14.json  ZDR-1 NPB 14 consolidated text as PIS JSON elements (pinned input)
  raw/<act>_*.json     register entry and current text of every other act
  raw/npb/             earlier consolidated texts (Osnovni, NPB 1–13) for the history check
  raw/SHA256SUMS       checksums of the pinned inputs
  reading/             independent reading records per finding; working-time/ for the pilot
docs/                  research notes and Lean sketches
THIRD_PARTY.md         vendored code and its licence
```

Counts (ZDR-1 NPB 14): 243 article headers; 229 internal references (198 explicit + 31 parenthetical), all resolving to existing articles.

## Parser fixes after the review of 27 December 2026

The parser lost articles and misread some statuses, and Lean then proved statements about the wrong data. Counts before and after:

| | Before | After |
|---|---:|---:|
| Articles | 63,354 | 63,398 |
| Articles not in force | 4,368 | 4,419 |
| Paragraphs | 177,459 | 177,459 |
| Internal references | 54,789 | 54,870 |
| References between acts | 5,298 | 5,311 |
| Relative references | 25,584 | 25,584 |
| All references | 85,671 | 85,765 |
| Internal references to a missing article | 128 | 122 |
| Internal references to an article not in force | 303 | 308 |
| References between acts to a missing article | 117 | 119 |
| References between acts to an article not in force | 538 | 551 |
| Theorems | 29,160 | 29,160 |
| Candidates waiting for a reading | 777 | 798 |

- **44 lost articles.** The header was not recognised, so the article's text joined the article before it (the paragraph count does not change). 38 of them have a letter *before* the number: "a11. člen" (ZZVN) is an article inserted before Art. 11, "a165.a člen" (ZKP) one inserted before Art. 165.a. Four stand after the article they are named for (ZIZ a42.b, ZDavP-2 a255.ao, ZSKZDČEU-1 a77.b and b77.b); all keep the order of the text. They are in ZIZ, ZKP, ZDoh-2, ZDavP-2, ZIL-1, ZDIJZ, ZN, ZSKZDČEU-1, ZSV, SZ-1, ZON, ZRev-2, ZPCP-2, ZZad, ZVojI, ZZdrS, ZVrt, ZUNPEOVE, ZRLI, ZOZP, ZOPNN, ZFO-1 and ZZVN, and their id keeps the letter (`a165.a`). The other six: "25. a člen" (ZLPP), "35. b člen" and "66. a člen" (ZZZPB), "5a. člen" (ZPOPSR), "3.eaa člen" (ZKZ), and ZPPOLS "25.e člen", which PIS tags as a section heading.
- **48 articles recorded as in force that are not:** 21 in ZVCP-1, whose paragraphs are each marked "(prenehal veljati)"; 16 in ZPlaP with a doubled marker; ZJF 9.b, 9.č and 9.d, ZDSS-1 28, ZUJF 152, ZTFI 49 and ZJC 11 (every paragraph marked); ZDavP-2 150 "(črta)"; ZS 23 (no closing bracket); ZISDU-3 380 and ZIUOPDVE 52, where the marker follows the title. When the paragraphs carry different markers, the most frequent one gives the status. "(delno prenehal veljati)" stays in force. Three of the recovered articles are struck, which makes 51 more not in force.
- **References.** 38 numbered references to an article "tega zakona" were missed for their spelling; 32 are read now ("297. a člena", "37.b. člena", "110 člena", "43.členom", "29. Člena", "tega zakon", …). Lists with a comma before "in" ("15., 16., in 17. člena") now keep all their items, not only the last. "a165.a člena" was read as 165.a.
- **Still not read**, on purpose: numbers in words (ZSIRB 10, ZLKSDL 3, ZDDPO-2 67.n), open ranges ("88. in nadaljnjih členov", ZIL-1 85, twice), "7/a členu tega zakona" (ZDen 3, where "tega zakona" is an older act in a list), and lists that end in "tega člena tega zakona" (KZ-1 14, ZKP 154).
- **Candidates.** 28 are new and 7 are gone. New: 17 cite an article now known to be repealed or struck; 9 name a lettered article not in force, which the candidate script overlooked ("49.a člen" has no dot after the letter); one is a reference read for the first time (ZPCP-2 131 → 33.a); one moved from ZZad 48 to the recovered a48.a. Gone: five that called ZLPP 25.a or ZPPOLS 25.e missing, the ZZad 48 one, and "prejšnji člen" in ZSV, which stands in the recovered a79.d and not in 79.č. The 69 candidates with readings are unchanged, byte for byte. None of the new ones has been read.
- **Tests.** `test_no_header_is_lost` compares every header-like element outside quotations, ratifications included, with the parsed articles, using a wider pattern than the parser's. No ratification had lost an article.

The sections below keep the totals of their own time; the tables of single acts are up to date.

## Known gaps

- **Article mentions with no act named** ("drugega odstavka 161. člena") are read only inside parentheses. In a random sample of 40 the review judged about 17 to be internal, which suggests 1,300 to 2,800 missed internal references. They are not listed anywhere yet.
- **Paragraph numbers are positions.** `citedPar` and the paragraph theorems count paragraphs in order; the printed number "(2)" is not in Lean. In 143 articles of 90 acts the two differ, because PIS splits a paragraph or leaves one unnumbered, and 133 internal references with a paragraph point into such articles.
- **Paragraphs cited in another act** are stored (`XRef.citedPar`) but no theorem checks them.
- **Several paragraphs in one reference** ("prvi in tretji odstavek 5. člena") are read as a reference to the article, without the paragraphs.
- **Lean proves facts about the extracted data.** That the extraction is complete or right is not proved; it is tested.

## Further acts

Generated by the same parser and proved in `SlLaw/Audit/<act>.lean`; every internal reference resolves to an existing article in each act.

| Act | Text | Articles (lettered) | Not in force | Internal references (explicit + parenthetical) | Cite an article not in force |
|---|---|---|---|---|---|
| ZVPot-1 | NPB 1 | 266 (17) | 1 | 538 (437 + 101) | none |
| ZGD-1 | NPB 24 | 843 (134) | 24 | 1,584 (1,420 + 164) | 695(6) → 244 (struck); 281.b → 579.a only via the range "579. do 673.a" |
| ZPP | NPB 30 | 554 (51) | 62 | 302 (215 + 87) | none |
| OZ | NPB 4 | 1,060 (1) | 2 (184 annulled, 376 struck) | 0 | none |

OZ refers to its own articles only with relative phrases ("prejšnji člen"), which are resolved separately (see Relative references). The ZGD-1 hit has had no second reading and is not in the findings report.

### Core acts (data/acts.json)

57 more acts (13,043 articles, 17,448 internal references), listed with their PIS id and pinned text in `data/acts.json`. The generator writes `SlLaw/Gen/<act>/{Articles,Refs,Facts}.lean`; `Facts.lean` states the article count, the articles not in force, the references that cite a missing article (`<act>_refs_unresolved`) and those that cite an article not in force (`<act>_refs_to_not_in_force`). The values are what the Python extractor found; the kernel checks them against the generated data (`decide +kernel`, through the index certificates in `SlLaw/Kernel/Refs.lean`). In every act the article numbers run without gaps (whole numbers; lettered articles are checked against the headers of the text).

| Act | Text | Articles | Not in force | Internal references | Cite an article not in force: directly | only via a range ("N. do M.") | Cite an article found only in the notes | Cite a missing article |
|---|---|---|---|---|---|---|---|---|
| ZIZ | NPB 37 | 382 | 8 | 237 | 142 → 140 | 148 → 140 | – | – |
| ZUP | NPB 14 | 361 | 15 | 130 | – | – | – | – |
| ZUS-1 | NPB 6 | 104 | 8 | 40 | – | – | – | – |
| KZ-1 | NPB 14 | 400 | 3 | 188 | – | – | – | – |
| ZKP | NPB 46 | 670 | 51 | 933 | – | 429 → 438 | – | – |
| ZP-1 | NPB 28 | 274 | 10 | 146 | 221 → 19 | – | – | – |
| ZDDV-1 | NPB 20 | 251 | 5 | 655 | – | – | – | – |
| ZDoh-2 | NPB 36 | 180 | 2 | 291 | – | – | – | – |
| ZDavP-2 | NPB 32 | 629 | 51 | 823 | 241 → 222, 413 → 347, 414 → 347 | 171 → 169 | – | – |
| ZPIZ-2 | NPB 27 | 506 | 4 | 867 | – | – | – | – |
| ZVOP-2 | NPB 2 | 127 | 2 | 113 | – | – | – | – |
| SPZ | NPB 2 | 272 | 9 | 32 | – | – | – | – |
| ZFPPIPP | NPB 27 | 611 | 14 | 1446 | 305 → 307 | 313 → 307 | – | – |
| ZJN-3 | NPB 8 | 123 | 1 | 383 | – | – | – | – |
| ZVZD-1 | Osnovni | 85 | 0 | 70 | – | – | – | – |
| ZUTD | NPB 18 | 226 | 4 | 165 | – | – | – | – |
| ZLS | NPB 36 | 155 | 33 | 18 | – | – | – | – |
| DZ | NPB 8 | 306 | 0 | 86 | – | – | – | – |
| ZPOmK-2 | NPB 2 | 148 | 0 | 221 | – | – | – | – |
| ZTFI-1 | NPB 5 | 588 | 64 | 1027 | 365 → 338, 476 → 118, 494 → 118, 520 → 118, 550 → 226, 551 → 226, 552 → 226, 557 → 64 | 561 → 535 | – | 332 → 257.a |
| ZZK-1 | NPB 10 | 267 | 45 | 267 | 246 → 180, 246 → 181, 249 → 179, 249 → 183, 249 → 44 | – | – | – |
| ZASP | NPB 14 | 240 | 32 | 119 | – | – | – | – |
| ZIL-1 | NPB 10 | 175 | 3 | 282 | – | – | – | – |
| ZPPDFT-2 | NPB 5 | 209 | 3 | 851 | 189 → 5 | – | – | – |
| ZZavar-1 | NPB 6 | 692 | 31 | 1502 | – | 536 → 60 | – | – |
| ZSReg | NPB 14 | 76 | 6 | 98 | – | – | – | – |
| ZNP-1 | Osnovni | 224 | 0 | 37 | – | – | – | – |
| ZD | NPB 10 | 256 | 21 | 23 | – | – | – | – |
| ZST-1 | NPB 9 | 48 | 1 | 57 | – | 30 → 21 | – | – |
| ZOdv | NPB 10 | 115 | 18 | 43 | 73 → 28, 74 → 28 | – | – | – |
| ZDSS-1 | NPB 6 | 82 | 10 | 7 | – | – | – | – |
| ZUstS | NPB 8 | 97 | 1 | 25 | – | – | – | – |
| ZDIJZ | NPB 14 | 70 | 5 | 105 | – | – | – | – |
| ZDDPO-2 | NPB 23 | 128 | 10 | 218 | 81 → 32 | – | – | – |
| ZTro-1 | NPB 5 | 126 | 3 | 288 | 103 → 33 | – | – | – |
| ZZVZZ | NPB 42 | 147 | 25 | 150 | 56 → 9, 95 → 9, 103 → 24, 103 → 25 | – | – | – |
| ZSDP-1 | NPB 9 | 125 | 0 | 126 | – | – | – | – |
| ZMinP | NPB 2 | 8 | 0 | 8 | – | – | 8 → 9, 8 → 10 | – |
| ZKolP | NPB 1 | 31 | 0 | 4 | – | – | – | – |
| ZSDU | NPB 4 | 114 | 1 | 54 | – | – | – | – |
| ZJF | NPB 22 | 173 | 35 | 78 | 107 → 80.j, 111 → 78, 111 → 79 | 107 → 80.i | – | – |
| GZ-1 | NPB 5 | 160 | 1 | 248 | 11 → 146 | – | – | – |
| ZUreP-3 | NPB 9 | 357 | 5 | 381 | 339 → 40 | – | – | – |
| ZVO-2 | NPB 6 | 321 | 71 | 1125 | 264 → 183, 264 → 145 | – | – | – |
| ZEKom-2 | NPB 2 | 323 | 5 | 853 | – | – | – | – |
| ZTuj-2 | NPB 20 | 209 | 2 | 537 | 10.a → 10.b | – | – | – |
| ZDru-1 | NPB 4 | 54 | 8 | 42 | – | – | – | – |
| ZPacP | NPB 3 | 95 | 0 | 142 | – | – | – | – |
| ZSPJS | NPB 42 | 94 | 70 | 46 | 45 → 40, 46 → 13, 46 → 12, 47 → 2, 47 → 7, 47 → 10, 47 → 11, 47 → 13, 47 → 17, 47 → 21, 47 → 24, 47 → 38, 50 → 5, 51 → 34 | – | – | – |
| ZUJF | NPB 27 | 254 | 43 | 13 | – | – | – | – |
| ZPrCP | NPB 14 | 121 | 0 | 27 | – | – | – | – |
| ZPreZP-1 | NPB 1 | 58 | 0 | 24 | – | – | – | – |
| ZBan-4 | Osnovni | 522 | 0 | 944 | – | – | – | – |
| ZMed-1 | Osnovni | 116 | 0 | 281 | – | – | – | – |
| ZJU-1 | NPB 1 | 191 | 5 | 175 | 172 → 151, 187 → 151 | – | – | – |
| ZN | NPB 18 | 165 | 1 | 143 | – | – | – | – |
| ZViS-1 | Osnovni | 202 | 0 | 254 | – | – | – | – |

None of these hits has had a second reading or a check against the Uradni list. Many sit in transitional provisions, which often cite the earlier wording on purpose; a hit "only via a range" comes from a range such as "136. do 147. člena" that happens to include an article not in force. "Only in the notes" means the cited article is one of the original transitional provisions that the NPB reproduces in its notes, not in the body (ZMinP Art. 8 → Arts. 9 and 10). ZSPJS was largely replaced by ZSTSPJS in 2024, so 70 of its 94 articles are marked as no longer in force. ZTFI-1 Art. 332(9) cites "šesti odstavek 257.a člena tega zakona", and the act has no Art. 257.a.

### Batch 1 of the full corpus (100 acts from data/pis/)

`tools/sltools/add_acts.py` takes the next laws from the local PIS cache (`data/pis/`, every law in force): not ratifications, not official consolidated texts (UPB), not already in the corpus, largest first. It pins each register entry and latest text in `data/raw/` and appends them to `data/acts.json`. Batch 1 added the 100 largest: 17,700 articles, from PZ (1,031) down to ZDLov-1 (95). The corpus is now 162 acts, 33,693 articles, 99,042 paragraphs, 54,036 references and 2,821 theorems; `lake build` passes.

- Two parser fixes, both tested: an article header with »…« in its inline title was taken for quoted text and its article lost (ZPotK-3 Art. 38); a header without the dot ("244 člen", ZPlaSSIED NPB 3) was not recognised. No act already in the corpus changed.
- Three titles are now shared by two acts of the corpus (Zakon o varstvu okolja: ZVO-1 and ZVO-2; Zakon o trgu finančnih instrumentov: ZTFI and ZTFI-1; Zakon o veterinarstvu: ZVet and ZVet-1). A reference by title is resolved only when its Uradni list citation names one of them; otherwise it is left unresolved as ambiguous (11, all in older acts citing the 1993 ZVO or the old ZVet).
- 371 new reference candidates (citing an article not in force or missing) wait in `data/reading/refs/pending.jsonl`; none has had a reading. `candidates.jsonl` keeps the 69 read twice.

### The four excluded acts (2,079 acts)

The 4 acts left out in `data/excluded.json` are in the corpus now; the file is empty.
- ZVRS (NPB 19) gives "34.-37. člen (prenehal veljati)" between Arts. 28 and 29, and Art. 34 again in place with its text ("Ta zakon začne veljati …"). `parse.misplaced_stubs` moves a status-only header that is out of sequence (its number above the next article's) to its number's place, and drops it when an article with that number stands elsewhere. ZVRS has Arts. 1-37: Art. 34 in force, Arts. 35-37 repealed. Where Arts. 35-37 stood in the 1993 text is not checked (pisrs.si was not reachable from the build machine); their place after Art. 34 follows the numbering only.
- Three ratifications get their headers repaired before the treaty is cut off (`treaty._repair_headers`, only up to the announcement and kept only when the act then reads as a ratification): "1. len" for "1. člen" (ZAKO1121, BITPODM), the header "1. člen" tagged napaka (ZAKO610, BUSFPI). The announcement may also end in "jeziku:" without "glasi" (ZAKO8918, BHRSUZP). Each has Arts. 1-4.
- No other act's generated Lean changed. 9 references from other acts now resolve to ZVRS (ZTuj-2, ZF, ZIUSVP), one goes to ZVRS as an older act with the same title.

The corpus was then 2,079 acts: 63,354 articles, 177,459 paragraphs, 85,671 references and 29,160 theorems; `lake build` passes (16,686 jobs). Every act of the PIS cache is in except the 11 UPB texts and the 3 acts with no text in PIS.

### The Constitution and the last laws (2,075 acts)

`add_acts` took only PIS ids starting with ZAKO, so 16 acts in force were missed: the Constitution (Ustava Republike Slovenije, URS, PIS id USTA1: 174 articles and 3.a, 62.a, 70.a, 74.a), two laws implementing EU regulations (ZIUDPNP, ZIUZGOI), a decree listed among the laws (USTA18) and 12 ratifications (ids NACR…, NAVO…, SKLE…, URED…). They are in now. The genitive of a title now declines "Ustava" and "Uredba" ("… 90. člena Ustave Republike Slovenije"); 7 references from other acts to the Constitution resolve. Most laws cite it as "člena ustave" without the full title, and some of those mean the 1974 constitution, so a bare "ustave" is not matched. The corpus is 2,075 acts: 63,302 articles, 177,364 paragraphs, 85,656 references and 29,103 theorems; `lake build` passes (16,654 jobs).

Every act of the PIS cache is now in the corpus except: the 11 official consolidated texts (UPB), whose acts are in the corpus with their latest NPB; the 4 acts in `data/excluded.json`; and 3 acts with no text in PIS (ODLU215, ZAKO6728, ZAKO8488).

### Treaty ratifications (2,059 acts)

`add_acts --ratifications` adds the 1,270 ratification acts in force. Only the ratifying act's own articles are parsed (`tools/sltools/treaty.py`); the treaty text is left out. A ratification act is recognised by its Art. 1 ("Ratificira se …") and by a paragraph of its leading articles that announces the treaty text ("… se v izvirniku v slovenskem in angleškem jeziku glasi:*"). The treaty text runs from that announcement to the act's own closing articles (3., 4., …, up to "Ta zakon začne veljati …" or, for a government decree, "Ta uredba začne veljati …"). Some texts give the whole act first and the treaty after it; there the treaty is left out after the act's last article and signature. The corpus is 2,059 acts: 63,039 articles, 176,892 paragraphs, 85,624 references and 28,888 theorems; `lake build` passes (16,526 jobs, about 5 minutes from scratch).

- 1,154 ratifications have four articles, 93 five, the rest two to eight. No act already in the corpus changed.
- 7 keep only Arts. 1-2: PIS gives no closing articles (the text ends inside the treaty: ZAKO3197, ZAKO4235, ZAKO4549, ZAKO660, ZAKO7893) or no header for Art. 3 (ZAKO3796, ZAKO6471).
- 3 are left out (`data/excluded.json`): "1. len" for "1. člen" (ZAKO1121), no "1. člen" header (ZAKO610), and an announcement without "glasi" (ZAKO8918).
- No new references between acts: laws cite the treaties, not the ratifying acts' own articles. The treaties themselves are not in the corpus.

### Laws no longer in force but still applied (789 acts)

`add_acts --no-longer-in-force` adds the 42 laws whose PIS register entry has a "valid until" date (velja do) and no end of use: PIS lists them as no longer in force but still applied. Among them are the Zakon o obligacijskih razmerjih (ZOR, 1,105 articles, now the largest act), the 1994 criminal code (KZ), ZPIZ and ZPIZ-1, ZS, ZSS, SZ and ZZK. One date is ahead (ZSKREP, valid until 30 June 2029): that act is in force until then. Each row in `data/acts.json` carries `valid_until`; it is in the act's Lean doc comments ("ZOR (NPB 7, valid until 1991-06-25)") and in `results/crossrefs.csv` ("resolved; act valid until …"). The corpus is 789 acts: 57,843 articles, 171,502 paragraphs, 85,606 references (54,775 internal, 5,282 between acts, 25,549 relative) and 12,372 theorems; `lake build` passes (6,366 jobs).

- Same titles again (KZ and KZ-1, ZPIZ, ZPIZ-1 and ZPIZ-2, ZS and ZS-1, SZ and SZ-1, ZZK and ZZK-1, ZVO). A reference by title with no Uradni list citation now goes to the one twin in force, as it did while the older act was not in the corpus, unless the citing act has the title too (KZ-1 Art. 377 cites the old KZ as "Kazenskega zakonika"; it stays ambiguous). With a citation, 60 references that were counted as "other act with the same title" now resolve to the older act they name (28 of them from ZS-1 to articles of the old ZS that are repealed).
- One more PIS quirk: a header run into the article's first paragraph in one element ("14. člen Sodnik …", ZSS NPB 26; "7 člen Revizijski organ …", ZZPLP). It is taken as the header only for the next article number. No act already in the corpus changed.
- 94 references between acts cite an article missing from the cited act's text (47 before). 79 of them cite an article that appears in the cited act's PIS text only inside a note: older NPB texts keep the transitional provisions there (ZPIZ-1 Arts. 390-455, ZLPP Arts. 44-50, ZSDH-1 Art. 79). 776 reference candidates wait for a reading.
- The earlier note below said 40 such laws; the register filter finds 42, counting the two whose date is recent or ahead (ZZSISZ, ZSKREP).

Not yet in the corpus at this point: the treaty ratifications (see above).

### Batches 5-6: every law in force (747 acts)

Batch 5 (100 acts) and a last batch (186 small acts) complete the laws in force from the PIS cache, except treaty ratifications, official consolidated texts (UPB) and ZVRS (excluded). The corpus is 747 acts: 53,086 articles, 160,141 paragraphs, 81,123 references (52,041 internal, 4,809 between acts, 24,273 relative) and 11,711 theorems; `lake build` passes (6,030 jobs).

- ZDVP NPB 3 tags the header "6. člen" as npb; such an element is read as a header.
- A quote opened by a paragraph and left unclosed by PIS now ends at the act's own next article ("N. člen" with no », N one more than the last). This recovered ZIUOPDVE after Art. 21 and ZOAIS Arts. 190-240, which batch 1 had silently lost; the no-gaps test could not see it because the lost articles were at the end. A scan of all 747 acts for plain next-article headers outside the notes found no other act cut short (ZIntPK's notes lack their heading line but close properly).
- 47 references between acts cite an article missing from the cited act's text (27 of them transitional provisions kept only in the notes: ZSDH-1 Art. 79, ZGJS); 627 reference candidates wait for a reading.
- Finding references between acts took 140 s with 461 acts because each act's pattern was recompiled for every lookup; it is compiled once now (10 s). The Python suite runs in about 1.5 minutes.

Not yet in the corpus: 1,285 treaty ratifications, and the 40 laws PIS marks as no longer in force but still applied.

### Batches 2-4 (299 more acts)

Batches 2-4 added 299 more laws (7,500, 4,800 and 3,300 articles; smaller acts as the batches go on). The corpus is now 461 acts: 49,192 articles, 144,319 paragraphs, 77,285 references and 7,588 theorems; `lake build` passes (3,742 jobs, about a minute when only the new acts build). 286 laws in force remain (3,721 articles), not counting treaty ratifications.

- More PIS quirks, each handled narrowly and tested: a bare "35. člena" header (ZAgrS); "66. člen" after "… tako, da se glasi:" without its » (ZZLPPO, where a note's article had been added to the act); a missing "1. člen" line (ZFZ, whose first paragraphs are now Art. 1). No act already in the corpus changed.
- ZVRS is left out (`data/excluded.json`): its PIS text lists Arts. 34-37 twice, and the parser does not guess which copy is right.
- A decree with the force of a law and no abbreviation in its title (ZAKO4611) is found by its title.
- Another title is shared: Zakon o financiranju občin (ZFO and ZFO-1).
- 36 references between acts cite an article missing from the cited act's text. 27 of them cite transitional provisions that PIS keeps only in the notes after the consolidated text: ZSDH-1 Art. 79 (24, from the yearly budget implementation acts ZIPRS) and ZGJS Arts. 69, 73, 76 (3, from ZZLPPO). The rest are listed in `results/crossrefs.csv`.
- 564 reference candidates wait for a reading in `data/reading/refs/pending.jsonl`.
- The Python test suite takes about 1.5 minutes (it took 5 before each act's cross-reference pattern was compiled only once).

### References between acts

`tools/sltools/xrefs.py` finds references from one act of the corpus to an article of another: "<list> člen…" followed by the other act's title in the genitive ("14. člena Zakona o delovnih razmerjih", "kazenskega zakonika") or its abbreviation ("(157. člen KZ-1)"). An amending act is not the act ("ZDR-1A", "Zakona o spremembah … Zakona o …"). When a Uradni list citation follows the title and its first number is not one of the act's own (from the register and the list of component acts at the head of the NPB), the reference is to an older act with the same title (the 2002 ZDR, ZDoh-1, ZUreP-1) and is not resolved. Descriptive references ("zakon, ki ureja delovna razmerja") are not recognised.

`SlLaw/Gen/CrossRefs.lean` holds the references per cited act; the kernel checks which cite a missing article (none) and which an article not in force. `results/crossrefs.csv` lists every match with its result.

- Before batch 1: 512 references from 26 acts to 28 others (most cited: ZGD-1 151, KZ-1 121, ZDDPO-2 59); 16 more went to older acts with the same title, and every one cited an existing article. After batch 1: 2,030 references; 146 go to an older act with the same title or are ambiguous; four cite a missing article (PoZ 127 → ZVO-1 184; ZPOmK-2 144 → ZKme-2 177.a; ZURE 94 → EZ-2 316; ZVO-1 167 → ZVO-1 172, its own 2006 consolidated text).
- Eleven cite an article not in force: ZPIZ-2 333.c → ZZavar-1 604 (struck); ZPIZ-2 429 → ZUJF 179(3) (repealed); ZZVZZ 79.b → ZSReg 50 and 52 (struck); ZUJF 159, 162, 163 → ZSPJS 5, 16, 17 (repealed); ZN 129 → ZD 107 and 117 (repealed). Several sit in transitional or amending provisions; none has had a second reading.

### Relative references

`tools/sltools/relrefs.py` resolves "prejšnji člen", "prejšnjega odstavka", "prejšnjih dveh odstavkov" and the like: an article reference cites the article(s) right before the citing one in document order (from an unlettered article, skipping articles inserted later: in ZTuj-2 Art. 11, "prejšnji člen" is Art. 10, not 10.a or 10.b), a paragraph reference the paragraph(s) before the one it stands in. A plural without a number ("prejšnjih odstavkov") cites all earlier paragraphs; for articles it is left out. In the 62 acts: 6,988 relative references (1,129 to articles, 5,859 to paragraphs).

`SlLaw/Gen/Relative.lean` holds the article references; the kernel checks that each cited article stands before the citing one (`prevOk`, with `cited_before_of_prevOk` in `SlLaw/Kernel/Relative.lean`) and which are not in force. Paragraph references are checked in `Paragraphs.lean` (see Paragraphs). `results/relative.csv` lists the five with something to look at:

| Act | Article | Words | Check |
|---|---|---|---|
| ZDR-1 | 88(5) | "na naslovu iz prejšnjega odstavka" | 88(4) is "(razveljavljen)" |
| ZVO-2 | 233(13) | "prejšnjega odstavka" | 233(12) is "(prenehal veljati)" |
| ZUTD | 161(1) | "v postopku preverjanja iz prejšnjega odstavka" | first paragraph: there is no paragraph before |
| ZDru-1 | 49(2) | "evidenčno knjigo iz prejšnjega člena" | Art. 48 is struck |

None has had a second reading; a reference may have been left on purpose, or mean an article other than the one before (ZUTD 161 may mean Art. 160).

### Paragraphs

Paragraph numbers in this project are positions (the first, second, … paragraph of the article), not the printed numbers; see Known gaps. Each act has `SlLaw/Gen/<act>/Paragraphs.lean`: the status of every paragraph of every article (49,288 paragraphs in the 62 acts; "(črtan)", "(prenehal veljati)" and "(razveljavljen)" as a paragraph's whole text give its status). With it the kernel checks references to paragraphs (`SlLaw/Kernel/Paragraphs.lean`):

- **Explicit references with a paragraph** ("tretjega odstavka 59. člena tega zakona", 7,586 of them): 18 cite a paragraph that the cited article, in force, does not have; 8 cite a paragraph that is not in force.
  - Missing paragraph: ZGD-1 346 → 345.a(4), 626 → 636(5), 686 → 294(5); ZP-1 221 → 203(3) and 204(2), 223 → 52(4); ZDavP-2 241 → 234(9), 366 → 365(5), 409 → 51(5); ZPIZ-2 156 → 29(2), 422 → 334(3); ZFPPIPP 372 → 281(3); DZ 301 → 281(4); ZTFI-1 543 → 442(5); ZZK-1 249 → 12(5); ZUreP-3 97 and 108 → 125(6); ZTuj-2 151 → 20(5).
  - Paragraph not in force: ZDR-1 217 → 89(3) (annulled); ZDavP-2 114 and 117.a → 111(2); ZFPPIPP 443 → 442(6); ZPacP 87 → 15(9); ZSPJS 52 → 49(1); ZUJF 250 → 143(6).
- **Relative references to paragraphs** (6,443, one per cited paragraph): `relParOk` checks that each cited paragraph comes before the citing one (`relParOk_cited_before`); one "prejšnjega odstavka" stands in a first paragraph (ZUTD 161(1)); two cite a paragraph not in force (ZDR-1 88(5) → 88(4), ZVO-2 233(13) → 233(12)).

A paragraph count can be off where PIS splits or joins paragraphs differently from the Uradni list; none of these has had a second reading yet.

### Second readings of reference candidates

`uv run python -m sltools.candidates` collects the reference candidates with verbatim quotes and PIS element indexes (`data/reading/refs/candidates.jsonl`): internal references to an article not in force (by number, not only through a range) or to a missing one, references between acts to an article not in force, and relative references with nothing or something not in force before them. Two readers checked each one separately against the pinned texts (`reading-1-*.jsonl`, `reading-2-*.jsonl`); `uv run python -m sltools.refreadings` compares them into `results/second_readings.md`. `uv run python -m sltools.show <act> <article>` prints an article with its element indexes.

Of 69 candidates, the two readings agree on 67:
- **16 dangling** in the two readings; a later review changed two of them to harmless (ZZVZZ 79.b → ZSReg 50 and 52), which leaves **14** (an operative provision points at content that no longer exists), among them ZDR-1 88(5) → 88(4), annulled in 2017 (Uradni list RS, št. 15/17); ZTFI-1 332(9) → 257.a, which never existed in the text; ZTFI-1 476, 494 and 520 → struck 118(2); GZ-1 11(3) → 146, annulled (Uradni list RS, št. 47/25); ZZVZZ 56(3) and 95(1) → repealed 9; ZIZ 142(3) → 140; ZFPPIPP 305(1) → 307; ZTro-1 103(1) → 33(2); ZVO-2 233(13) → 233(12); ZDru-1 49(2) → 48; ZZVZZ 79.b(8) → ZSReg 50 and 52.
- **48 intended**: transitional, time-limited or end-of-validity provisions (e.g. ZGD-1 695(6), the euro changeover; all of ZSPJS 45–51).
- **3 unclear**: ZDavP-2 241 (headed "(črtan)" but still with text), ZTFI-1 552 and 557.
- They differ on ZJU-1 172 and ZUTD 161.

One reading found an extraction error (ZTuj-2 11 "prejšnjem členu" means Art. 10, not the later-inserted 10.b); the extractor was fixed. These are readings, not proofs; nothing has been checked against the Uradni list or by a lawyer. The paragraph findings (see Paragraphs) have not been read yet.

## Contract checker (M3)

Three made-up contracts are in `docs/examples/contracts/`: `clean` (37 checks pass), `planted` (17 fail, 2 fail unless a condition holds, 1 open) and `new_hire` (no stated service; nothing fails, 9 not stated). `SlLaw/Contract/Duration.lean` holds periods without turning months into days, `Schema.lean` the contract and the collective-agreement input, `Checks.lean` the checks. The rules are in `SlLaw/Rules/ZDR1/` (`Art94`, `ContractTerms`, `WorkingTime`, `Leave`). `uv run python -m sltools.contract` validates the JSON, compares each value with its quote, and writes the Lean modules, the reports and `Parity.lean` (1,200 cases on which the kernel must agree with Python). Second reading of the new rules: 42 of 44 answers agree; `c.94.employeeShorter` and `c.144.agreementYear` are open. Weekly rest (156) is not checked, by owner decision. Extraction is by hand. The script cannot tell whether a quote was filed under the right field. Format, limits and open legal questions: `docs/contract-checker.md`.

These are checks to review, not legal advice.

## EU law

**References from Slovenian acts.** 13,914 citations of EU law in 294 acts, checked against a Cellar snapshot of 2026-12-27. Regenerate offline with `uv run python -m sltools.euref_gen`; refetch with `sltools.euref_cellar` (see `data/eu/refs/README.md`). On a fresh sample of 100 articles, 127 of 127 citations were right (first sample, before fixes: 205 of 209); one automated reading, no second reading. Open: check the 30 candidate citations against the Uradni list; 54 unresolved citations. Treaty articles and EU acts named without a number are not covered.

**EU acts.** `tools/sltools/formex*.py` turns Formex XML from Cellar into `SlLaw/Gen/EU/<act>/`, with checks in `SlLaw/Kernel/EuActs.lean`. Converted: Directive (EU) 2019/1152 (CELEX 32019L1152, UL L 186, 11.7.2019, str. 105): 26 articles, 5 chapters, 52 recitals, 71 internal references (0 unresolved), 29 references to 13 other acts (listed, not checked in Lean). Structure and cited numbers equal the English text. References were hand-checked in one reading, with no independent second one. Next: GDPR; a trial run resolved 743 of 745 references.

## Working-time pilot (ZDR-1 Arts. 142–165)

The pilot encodes the working-time, rest and leave articles as typed rules and proves facts about that encoding:

- `SlLaw/Rules/ZDR1/WorkingTime.lean`: 18 rules (floors and ceilings on full time, overtime, the working day, breaks, daily and weekly rest, complementary work, working days a week, working time in a week), with guards for exceptions and deviation flags, and three couplings that make the working day and its rest fit into 24 hours and the week's work and rests into 7 days. Each rule, guard and measure quotes its Slovenian words (`wtQuotes`).
- `SlLaw/Rules/ZDR1/Leave.lean`: annual leave and paid personal absence as functions in working days (`leaveQuotes`).
- `SlLaw/Audit/ZDR1WorkingTime.lean`: on well-formed situations with no deviation flag set, the encoded rules never put a floor above a ceiling (`wt_consistent`), every rule applies somewhere (`wt_no_dead_rules`), the rest floors always fit the couplings (`wt_coherent`), the core limits are always in force (`wt_complete`), and exactly two coupling quantities can be unlimited (`wt_uncapped`); for leave, `leave_floor_ge_20` and `leave_parts_fit`. In the encoding only full time carries both a floor and a ceiling (`wt_two_sided`), so `wt_consistent` bears on that quantity only; the other results are `wt_coherent` and `wt_complete`.
- `data/reading/working-time/`: the inventory of every paragraph of Arts. 142–165, the reading of each encoded row and the readings of candidate interactions (see `data/README.md`).

These theorems are about the encoding, and the encoding is a reading of the text. The report lists them as `wt-*` findings with basis `reading`. Rules the encoding leaves out (averages, deviations, schedules, open standards, procedural duties) are listed in `wt-out-of-model`.

The pilot builds on the logic kernel of [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law) (`Logic/Kernel/`, CC0-1.0), vendored under `SlLaw/Logic/Kernel/` from commit `07d1dc154aefdea4e156a0fdb794ed8ac71d43cc` with only a provenance comment added and import paths rewritten; see `THIRD_PARTY.md`. `SlLaw/Logic/Coupled.lean` (limits on sums of quantities) is this project's extension.

## Reproduce

```
uv run python -m sltools.gen_lean
uv run python -m sltools.contract
source ~/.elan/env && lake build
uv run pytest -q
uv run python -m sltools.report
uv run python -m sltools.lean_guard           # no sorry, native_decide, axioms or Mathlib in the sources
lake env lean tools/AxiomAudit.lean           # which axioms the built theorems rest on
```

A clean `lake build` takes about 5 to 10 minutes on the owner's machine. `.github/workflows/ci.yml` runs all of this on pull requests and on pushes to main; it has not run on GitHub yet.

## Milestones at a glance

- **M0** Setup, pin data.
- **M1** Ingest ZDR-1 NPB 14 into Lean; theorem that all extracted internal references resolve (243 article headers).
- **M2** Encode ZDR-1 Art. 94 notice periods.
- **M3** Contract checker on a sample employment contract (clean, planted-problem and new-hire variants): done.
- **M4+** Cross-act references (title and abbreviation forms: done), relative references (articles and paragraphs: done), core acts (structure and internal references of 61 acts: done), full corpus, "errors in law" report, EU layer.

## Open questions

Decisions taken provisionally; each says what was chosen, so it can be confirmed or changed.

**Data and versions**

1. **Which text to pin when a newer NPB is not yet in use.** Chosen: the highest-numbered NPB in the register entry. ZVPot-1 NPB 1 is in use from 2026-12-12 (the original text is pinned too); ZKP NPB 46 from 2027-01-01. Alternative: the text in use on the day of saving.
2. **Official PISRS API token.** Requested by the owner via `https://pisrs.si/swagger` ("Pridobivanje pravic za dostop do API-ja"). Until it arrives, texts are fetched in the owner's Chrome session, because pisrs.si answers `curl` with HTTP 407.
3. **Where raw texts live for the full corpus.** At about 0.5 MB per act, all acts in force would be roughly 1 GB. Chosen for now: raw JSON in git under `data/raw/`. Options: Git LFS, a GitHub release asset, or only checksums in git.

**Parsing**

4. **Notes after the last article.** NPB texts end with notes on amending acts. Text in »…« is excluded; other note text is still attached to the last article, so a reference in a note counts as one from that article. Measured over all 62 acts: 2 references come from such text, both from the ZST-1 tariff (an annex of the act). Option: detect where the notes start and keep them apart.
5. **Transitional provisions reproduced in the notes** (ZUS-1, SPZ, OZ, ZPIZ-2, …) are quoted, so they are not counted as articles (OZ: 1,060 articles, Arts. 1060–1062 only in the notes). Confirm that the body of the NPB, not the original act, is what we count.
6. **Ranges and lettered articles.** "65. do 67. člena" is expanded numerically (65.a, 66.a are not included); a range ending in a lettered article ("579. do 673.a") follows document order and includes them. Confirm, or switch all ranges to document order (this would change the ZDR-1 reference counts).
7. **Status marker as title.** A marker on its own line ("(črtan)") is kept as the title (ZDR-1 Art. 181) unless the article already has one (OZ Art. 184); a marker on the header line is not. Kept for byte-identical ZDR-1 output; could be made uniform.
8. **References in parentheses that name another act** are recognised by a heuristic (the group continues after "… člen…", or an abbreviation such as "ZBan-3", or "Zakona", "Uredbe", "Uradnega lista" follows). Misses are possible.

**Findings to review** (second readings of the reference candidates: see Second readings)

9. **ZGD-1 Art. 695(6) → Art. 244 (struck)**, and the direct hits in the core-acts table above (ZIZ, ZP-1, ZDavP-2, ZFPPIPP, ZTFI-1, ZZK-1). Many are in transitional provisions that cite earlier wording on purpose. Which should get a second reading and a history check?
10. **ZTFI-1 Art. 332(9)** cites "šesti odstavek 257.a člena tega zakona"; the act has no Art. 257.a.
11. **ZDR-1 Art. 156(1), weekly rest**: the encoding keeps a 24-hour floor in every week; both readings see a 14-day average. Follow-up: model the average.

**Added with the second batch of acts**

12. **Acts with a newer version not yet in use.** ZPotK-3 and ZS-1 are valid but not yet applied, while ZPotK-2 and ZS are no longer valid but still applied; ZBan-3 and ZPlaSS are no longer valid. Chosen: none of the six added for now (ZBan-4 is in). Options: add the version in use, the new one, or both.
13. **References to articles found only in the notes** (ZMinP Art. 8 → Arts. 9, 10) count as unresolved in `Facts.lean`. Option: give such articles their own status (e.g. "only in the notes of the original act") so they resolve.
14. **Kinds of PIS elements.** Points and indents at every level (`crkovna_tocka_za_odstavkom`, `alinea_za_stevilcno_tocko`, …) are kept as items; `rocni_vnos`, `opombe` and `priloga` as text of the current paragraph; signature lines (`podpisnik`, `evidencna_stevilka`, `kraj_datum_sprejetja`) are skipped. Before this, unknown kinds were dropped, so ZDoh-2, ZFPPIPP, ZJN-3, ZPIZ-2 and ZZK-1 gained references. Confirm the skipped kinds.
15. **References between acts.** Only title-in-genitive and abbreviation forms are recognised; "zakon, ki ureja …" and local abbreviations ("v nadaljnjem besedilu: ZDR") are not. A title without a Uradni list citation is taken as the current act, though some old texts may mean an older act with the same title. Option: a lookup for "ki ureja …" phrases.
16. **Unclosed quotation marks.** A » now carries over to the next element only if the element starts with it. Before, one unclosed » in ZTuj-2 Art. 31(2) hid 157 articles, and one in ZPIZ-2's notes hid Arts. 430, 430.a and 431.

**Next steps**

17. **Relative references.** "prejšnjih členov" without a number is left out; "prejšnjega in tega člena" and references to points and indents ("prejšnje točke", "prejšnje alineje") are not handled. Paragraph references are checked by the kernel too (see Paragraphs).
18. Which acts to add next. The contract checker (M3) is done for three example contracts; an extraction step run by LLMs was tried and is parked (PR #9, closed unmerged; the code is on `ziga/feat/llm_extraction`); next would be more fields (probation against Art. 125, working time, annual leave). References between acts are done (see above); second readings of the candidate findings are not done yet.
