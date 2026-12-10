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
- 158 internal references `N. člen… tega zakona`, all resolving.
- 101 relative references "prejšnji odstavek/člen".
- `napaka` elements can hold real trailing sentences (Art. 94(2), 94(3)); don't drop them.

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
