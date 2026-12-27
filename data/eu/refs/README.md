# data/eu/refs/

What the acts in `data/raw/` cite of EU law, and what the EU's own database says about it. All files are generated except `sample.json`.

| File | What it is | Written by |
|---|---|---|
| `acts.jsonl` | One line per cited EU act that Cellar has: CELEX number, kind, Slovenian title (empty where Cellar has none), date, in-force flag (`null`: none given), repealing acts | `sltools.euref_cellar status` |
| `articles.jsonl` | Article numbers of acts cited by article, where structured Slovenian text (Formex) exists; `sources` gives the versions read with their sha256, `missing` the cited articles that none of them has, `versions_without_formex` the consolidated versions that could not be read | `sltools.euref_cellar articles` |
| `snapshot.json` | Snapshot date, how many ids were asked for, those Cellar does not have, and those held under CELEX sector 4 | `sltools.euref_cellar status` |
| `SHA256SUMS` | sha256 of every raw response; the responses themselves are not tracked | `sltools.euref_cellar` |
| `citations.csv` | Every citation without its quote (the quotes are in `SlLaw/Gen/EURefs/`): place, act, articles, role, date, and whether it was found by number, by a short name or by a back reference | `sltools.euref_gen` |
| `unresolved.csv` | Citations left open, with the reason; nothing is guessed | `sltools.euref_gen` |
| `sample.json` | Two random samples of articles read by hand, with what they cite and how the extractor did | by hand; `sltools.euref_sample score` |

## Regenerate (offline)

```
uv run python -m sltools.euref_gen
```

## Refetch from Cellar (network)

```
uv run python -m sltools.euref_cellar status
uv run python -m sltools.euref_cellar articles
uv run python -m sltools.euref_gen
```

Raw responses are kept in `data/pis/eu-cellar/` (not tracked) and reused, so a second run asks only for what is missing. For a fresh snapshot, move that folder away first. Queries go out in batches of 150 ids with a pause between requests; 400 ids in one query got HTTP 403. The `SHA256SUMS` of a later fetch will differ where Cellar has changed.

## Limits

- An article counts as missing only if neither the original act nor any consolidated version read has it, versions of a coming date included. Versions without Slovenian Formex cannot be read and are listed.
- A list such as "(77. člen, 63.b člen Izvedbene uredbe …)" may begin with the Slovenian act's own articles. Where the EU act lacks one of the earlier articles, only the last part is kept and the list goes to `unresolved.csv`.
- The in-force flag is Cellar's. An act without a repealing act may simply have expired.
- The date is the document date in Cellar; where the Slovenian title gives another date, both are accepted.
- Titles of Slovenian acts and chapter headings are not read, and neither are the 1,285 ratifications of treaties.

Source: Cellar, Publications Office of the European Union, © European Union, reused under Commission Decision 2011/833/EU. Only the Official Journal of the European Union is authentic.
