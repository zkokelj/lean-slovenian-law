# Research notes: Slovenian law in Lean (10 Dec 2026)
Scope changed by user: research only, no PoC build. Lean 4.36.0 was installed via elan (~/.elan) before the change; nothing compiled.

Files here: lexifina_* (lean-us-law READMEs, tree), sl_* (lexifina/slovenia-law), turkish_README.md, canada_README.md,
legalese_list.md, pis_zako5944.json (PIS register entry ZDR-1), npb14.json (ZDR-1 NPB 14 text as PIS JSON elements).

PIS endpoints that answered without a token (10 Dec 2026):
- https://pisrs.si/api/rezultat/zbirka/id/ZAKO5944  (register entry, NPB version ids)
- https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/347057165 (NPB 14 elements: struktura + vsebina)
Official API (pisrs.si/swagger) needs a token via /api-access/request-access (email + organisation).

ZDR-1 NPB 14 stats (own analysis): 1,596 elements; 243 articles; 158 "N. člen(a) tega zakona" refs, all resolve;
101 relative refs "prejšnji odstavek/člen"; 12 'napaka' elements carrying trailing sentences after bullet lists (e.g. 94(2),(3)).
Superseded: the naive counts above (12 napaka "carrying trailing sentences", 158 refs, 101 relative) are superseded by results/findings.md.
