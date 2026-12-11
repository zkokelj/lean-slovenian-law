# Slovenian law in Lean 4

**Every article, paragraph and cross-reference of 62 Slovenian acts, as data a proof assistant can check.**

Slovenian statutes are long, heavily amended and full of references to each other: "*prvega odstavka 31. člena tega zakona*", "*iz prejšnjega odstavka*", "*14. člena Zakona o delovnih razmerjih*". After decades of amendments, some of those references point at paragraphs that were repealed, annulled by the Constitutional Court, or never existed. Nobody checks them systematically.

This project turns the law into [Lean 4](https://lean-lang.org) data and lets the Lean kernel check every reference. It also uses the same machinery to check employment contracts against the Employment Relationships Act (ZDR-1).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/kpis-dark.svg">
  <img alt="62 acts in Lean, 16,000 articles, 49,288 paragraphs, 27,560 references checked, 1,129 Lean theorems" src="docs/img/kpis-light.svg">
</picture>

> [!IMPORTANT]
> This is a research project, not legal advice. It works on the consolidated texts (NPB) from the state's legal information system PIS, which are informational only. Only the *Uradni list RS* is authoritative. Findings below are **candidates to review**; none has been checked by a lawyer.

---

## What is in it

| | |
|---|---|
| **The corpus** | 62 acts, including the codes of obligations (OZ), companies (ZGD-1), civil and criminal procedure (ZPP, ZKP), the criminal code (KZ-1), employment (ZDR-1), tax, insolvency, banking, insurance, pensions, public administration and more. Every article, paragraph, point and status ("*(črtan)*", "*(prenehal veljati)*", "*(razveljavljen)*") is Lean data. |
| **The references** | 20,060 internal references ("*… člena tega zakona*"), 512 references between acts, and 6,988 relative references ("*prejšnji člen*", "*prejšnjega odstavka*"). The Lean kernel checks that each one lands on an article and a paragraph that exist, and flags those that land on text no longer in force. |
| **The findings** | 69 suspicious references, each read twice, separately. Both readings agree that **16 point at law that no longer exists**. Another 26 references cite a paragraph that is missing or no longer in force, still waiting for their second reading. |
| **A rule in Lean** | ZDR-1 Art. 94 (minimum notice periods) as a Lean function, with the verbatim Slovenian text it rests on and theorems about it. |
| **A contract checker** | An employment contract read into a fixed schema, where every value quotes its clause. Lean decides whether the notice periods meet Art. 94 and whether the contract contradicts itself. |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/acts-dark.svg">
  <img alt="Bar chart of articles per act. Largest: OZ 1,060, ZGD-1 843, ZZavar-1 692, ZKP 669, ZDavP-2 628; 42 smaller acts hold 6,065 articles" src="docs/img/acts-light.svg">
</picture>

## How it works

```mermaid
flowchart LR
    A["PIS<br/>consolidated text<br/>(JSON, pinned + sha256)"] --> B["Parser<br/>(Python)"]
    B --> C["Articles, paragraphs,<br/>points, statuses"]
    B --> D["References:<br/>internal, between acts,<br/>relative"]
    C --> E["Generated Lean<br/>SlLaw/Gen/…"]
    D --> E
    E --> F{"Lean kernel<br/>decide"}
    F -->|proved| G["Every reference resolves,<br/>or the exact list<br/>of the ones that don't"]
    G --> H["Two separate<br/>readings"]
    H -->|both agree| I["Finding<br/>(to review)"]
```

1. **Pin the source.** Each act's consolidated text is downloaded once from PIS and stored with its sha256 and the NPB version id, so every result can be traced back to exact bytes.
2. **Parse.** Python turns PIS elements into a tree: article → paragraph → point/indent. It keeps the awkward parts: lettered articles (`217.č`), text PIS tags as `napaka` ("error") that is really operative law, unclosed quotation marks, and status markers.
3. **Extract references.** Regular expressions find every "*N. člen… tega zakona*", every reference to another act by its title in the genitive or its abbreviation, and every "*prejšnji člen / odstavek*". Relative references are resolved by position, with care for articles inserted later.
4. **Generate Lean.** Each act becomes Lean modules under `SlLaw/Gen/<act>/`: the list of articles, the status of every paragraph, the references and a certificate for each one. Generated files are never edited by hand, and regenerating gives byte-identical output.
5. **Prove.** A small hand-written kernel (`SlLaw/Kernel/`) defines what it means for a reference to resolve. For each act, theorems proved by `decide` state that every reference resolves, and list exactly which ones cite something missing or not in force. No `sorry`, no custom axioms, no `native_decide`.
6. **Read twice.** A proof can say *"Art. 88(5) refers to the paragraph before it, and that paragraph is annulled"*. Whether that is a drafting error or an intended transitional rule takes reading. Each candidate gets two separate LLM readings against the pinned text, and a verdict counts only when both agree.

### What Lean proves, and what it doesn't

```mermaid
flowchart TB
    subgraph P["proved: checked by the Lean kernel"]
        P1["Reference X cites article Y, paragraph k"]
        P2["Y exists / Y(k) exists / Y(k) is marked annulled"]
    end
    subgraph M["mechanical: Python, tested"]
        M1["The parser read the PIS text correctly"]
        M2["The regex found the reference"]
    end
    subgraph R["reading: two agreeing readings"]
        R1["This is a drafting error,<br/>not an intended transitional rule"]
    end
    M --> P --> R
```

Every finding carries one of these three labels, plus its site, the verbatim Slovenian words and the source hash. A proof is a proof about the extracted data. It says nothing about the law's meaning, and the project never presents a reading as proved.

## Findings so far

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/verdicts-dark.svg">
  <img alt="Second readings of 69 suspicious references: 16 dangling, 48 intended, 3 unclear, 2 where the readings differ" src="docs/img/verdicts-light.svg">
</picture>

Most references to repealed text are fine: transitional provisions that cite the old wording on purpose. Some are not. A few of the 16 where both readings agree:

| Where | What it says | What it points at |
|---|---|---|
| **ZDR-1 88(5)** | delivery to "*naslov iz prejšnjega odstavka*", twice | 88(4), annulled by the Constitutional Court in 2017 (Uradni list RS, št. 15/17) |
| **ZTFI-1 332(9)** | "*šesti odstavek 257.a člena tega zakona*" | Art. 257.a, which does not exist in the text |
| **ZTFI-1 476(5), 494(2), 520(1)** | supervisory measures "*iz drugega odstavka 118. člena*" | Art. 118, struck; the same leftover appears in three articles |
| **GZ-1 11(3)** | requests "*iz 146. in 150. člena tega zakona*" | Art. 146, annulled (Uradni list RS, št. 47/25) |
| **ZZVZZ 95(1)** | a fine (400 to 12,000 €) for breaching a duty "*iz 9. člena*" | Art. 9, repealed |

The full list with quotes and both readings is in [`results/second_readings.md`](results/second_readings.md). Paragraph-level findings (e.g. ZZK-1 249 citing "*petega odstavka 12. člena*", while Art. 12 has one paragraph) are in [`docs/STATUS.md`](docs/STATUS.md#paragraphs).

Here is how one of them looks in Lean. The theorem is generated, and the kernel checks it:

```lean
/-- References to a paragraph not in force, as (citing, cited, paragraph). -/
theorem zdr1_refs_par_not_in_force :
    ((zdr1Refs.zip zdr1ParTargets).filter (citesParNotInForce zdr1Articles zdr1Paragraphs)).map
      (fun p => (p.1.citing, p.1.cited, p.1.citedPar.getD 0)) = [("217", "89", 3)] := by
  decide +kernel
```

## The contract checker

The law in Lean is the reference. A contract is the thing being checked.

```mermaid
flowchart LR
    K["Employment contract"] --> L["Read into a fixed schema<br/>each value + clause id<br/>+ verbatim quote"]
    L --> Q{"Quote check:<br/>words really in<br/>that clause?"}
    Q -->|yes| N["Lean instance"]
    Q -->|no| X["rejected"]
    N --> J{"Lean decides<br/>ZDR-1 Art. 94<br/>+ consistency"}
    J --> O["Report: each failure →<br/>contract clause +<br/>ZDR-1 paragraph"]
```

The statutory minimum notice is a plain Lean function. The sectoral collective agreement is an explicit parameter, not a hidden default:

```lean
def minNotice (r : Reason) (years : Nat) (over : Bool) (sectoral : Option Nat := none) : Nat :=
  match r with
  | .probation => 7                                   -- 94(1)
  | .fault => 15                                      -- 94(4)
  | .byEmployee => if years = 0 then 15 else 30       -- 94(2)
  | .businessOrIncapacity =>                          -- 94(3)
    if years = 0 then 15
    else if years = 1 ∨ (years = 2 ∧ over = false) then 30
    else if years > 25 ∨ (years = 25 ∧ over = true) then
      match sectoral with
      | none => 80
      | some s => max 60 s
    else min 60 (30 + 2 * (years - 2))
```

On a [made-up contract with planted problems](docs/examples/contracts/planted.md), Lean finds exactly the three that were planted ([full report](results/contract_planted.md)):

| Check | Clause | Basis | |
|---|---|---|---|
| Employee notice is at most 60 days | 7(1): "*… odpovedni rok 90 dni.*" | ZDR-1 94(2) | ❌ fails |
| Employer notice meets the minimum for 10 years of service (46 days) | 7(2): "*… odpovedni rok 30 dni.*" | ZDR-1 94(3) | ❌ fails |
| All clauses agree on the employee's notice | 7(1) says 90 days, 8(1) says 45 | the contract itself | ❌ fails |

A field the contract does not state is never guessed. Its checks come out as *not stated*, never as *passed*.

**In progress:** reading real contracts (`.docx`, `.txt`) with two different LLMs through OpenRouter. Only the fields both models agree on, with quotes that check, reach Lean. Everything else is reported as disputed.

## Why this matters: use cases

- **Legislative quality.** A list of references that point at repealed, annulled or non-existent provisions, ready for whoever drafts the next amendment. Today these are found by accident.
- **Consolidation checks.** With successive NPB versions in Lean, each new consolidated text could be checked against the previous one and against the amending acts. ZDR-1 already has its earlier versions pinned for this.
- **Contract review.** Employment contracts first, then consumer contracts (ZVPot-1) and obligations (OZ): statutory floors, caps and internal contradictions found mechanically, each traced to a clause and a paragraph of law.
- **Compliance as code.** Typed rules (duties, prohibitions, minimums, deadlines) that software can query: a payroll or HR system asking "what is the minimum notice for this employee today?" and getting an answer with its legal source.
- **Grounding for AI.** Language models answering questions about Slovenian law can be held to a structure they cannot hallucinate: an article either exists in the Lean corpus or it doesn't.
- **Teaching and research.** A machine-checkable map of how Slovenian statutes refer to each other, across 62 acts and 27,000+ references.

## Run it yourself

Requirements: [elan](https://github.com/leanprover/elan) (Lean 4.36, no Mathlib) and [uv](https://docs.astral.sh/uv/).

```bash
lake build                                   # builds the Lean corpus and checks every theorem
uv run pytest -q                             # parser, extractors, golden counts, generated-file checks
uv run python -m sltools.gen_lean            # regenerate SlLaw/Gen/ from data/raw/ (byte-identical)
uv run python -m sltools.show ZDR1 94        # print an article as parsed, with PIS element indexes
uv run python -m sltools.contract            # contract checks on the example contracts
uv run python -m sltools.readme_charts       # regenerate the charts in this README
```

## Repository map

```
SlLaw/Kernel/      hand-written: what an article, a reference and a resolved reference are
SlLaw/Gen/<act>/   generated: articles, paragraphs, references, certificates, theorems
SlLaw/Rules/       ZDR-1 rules in Lean (Art. 94 notice periods, working time, leave)
SlLaw/Contract/    the contract schema and its checks
SlLaw/Logic/       logic kernel vendored from lexifina/lean-us-law (CC0)
tools/sltools/     Python: parse PIS JSON, extract references, generate Lean, reports
data/raw/          pinned PIS texts + SHA256SUMS
data/reading/      the readings behind every reading-based finding
results/           generated reports (findings, second readings, contract checks)
docs/STATUS.md     detailed status, data quirks, open questions
```

## Sources and credits

- **Texts:** [PIS, Pravno-informacijski sistem RS](https://pisrs.si). Official texts in the legislative, administrative and judicial field are not protected by copyright in Slovenia (Art. 9(1)(2) ZASP). PIS open data is published under CC BY 4.0. Consolidated texts are informational only; cite the *Uradni list RS*.
- **Inspiration and logic kernel:** [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law), which does this for US law (CC0, see [`THIRD_PARTY.md`](THIRD_PARTY.md)).
- **Lean:** [lean-lang.org](https://lean-lang.org).

## License

The code, the generated Lean and the documentation are licensed under the [Apache License 2.0](LICENSE); see [`NOTICE`](NOTICE) for attributions. The texts of the law come from PIS (CC BY 4.0) and are not protected by copyright in Slovenia. The vendored logic kernel is CC0.

Nothing here is legal advice. Findings are checks to review, and they are only as good as the consolidated text they were computed from.
