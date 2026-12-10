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
