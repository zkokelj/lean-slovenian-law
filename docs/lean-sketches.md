# Lean sketches (UNCOMPILED)

> **These are illustrative sketches only. None of them was compiled or checked by Lean.** They show the intended shape of the encoding so Claude Code can start from a concrete design. Expect to adjust syntax and types.

Facts taken from ZDR-1 NPB 14 (`data/raw/zdr1_npb14.json`): the eight reference pairs below really occur in it (citing → cited); the Art. 94 figures are quoted from it in `CLAUDE.md`. Everything else is design.

## 1. Lexifina's kernel pattern (from lexifina/lean-us-law `Logic/Kernel/Law.lean`, CC0, shortened)

```lean
structure Rule (Case Out : Type) where
  cite   : String := ""        -- the provision, as cited
  covers : Case → Prop         -- the cases the rule covers
  yields : Case → Out          -- what it yields there

structure Law (Case Out : Type) where
  rules : List (Rule Case Out)
  clash : Out → Out → Prop     -- outcomes that cannot both hold

def Law.Consistent (L : Law Case Out) : Prop :=
  ∀ c o₁ o₂, L.Yields c o₁ → L.Yields c o₂ → ¬ L.clash o₁ o₂
-- Each fault is a structure carrying its witness (the case + the two rules),
-- and a theorem turns it into ¬ law.Consistent, checked with `by decide`.
```

## 2. PIS JSON shape (actual data)

```
GET https://pisrs.si/api/rezultat/zbirka/id/ZAKO5944
  → register entry: naslov, kratica "ZDR-1", sop, veljaOd 2013-04-12,
    besedilo.npbVerzije [Osnovni, NPB 1 … NPB 14] with text ids

GET https://pisrs.si/api/rezultat/neuradno-precisceno-besedilo/347057165
  → list of elements { id, vsebina, struktura, css }:
    clen      | "94. člen"
    clen      | "(minimalni odpovedni roki)"
    odstavek  | "(2) V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok:"
    alinea_za_odstavkom | "- do enega leta zaposlitve pri delodajalcu 15 dni,"
    alinea_za_odstavkom | "- od enega leta zaposlitve pri delodajalcu 30 dni."
    napaka    | "S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen
                 daljši odpovedni rok, vendar ne daljši kot 60 dni."
```

## 3. M1: structure + references (generated from PIS JSON)

```lean
-- UNCOMPILED SKETCH. Layer 1: structure + references, generated from PIS JSON.
abbrev ArtId := String          -- "94", "217.č"

def zdr1Articles : List ArtId := [ "1", "2", /- … generated … -/ "230" ]

/-- (citing article, cited article) for every "… člena tega zakona" -/
def zdr1Refs : List (ArtId × ArtId) :=
  [ ("90", "75"), ("91", "108"), ("92", "108"), ("92", "111"),
    ("111", "6"), ("111", "47"), ("111", "109"), ("113", "137") /- … 158 in NPB 14 -/ ]

/-- The kernel checks every internal reference names an article that exists. -/
theorem zdr1_refs_resolve :
    zdr1Refs.all (fun r => zdr1Articles.contains r.2) = true := by decide
```

## 4. M2: ZDR-1 Art. 94 notice periods

```lean
-- UNCOMPILED SKETCH. Layer 2: one rule, ZDR-1 Art. 94 (NPB 14).
inductive Reason | probation | byEmployee | businessOrIncapacity | fault
  deriving DecidableEq, Repr

/-- Statutory minimum notice in days; y = completed years with the employer.
    Over 25 years: 80 days unless a sectoral collective agreement sets
    another period (never below 60) – modelled here as the default. -/
def minNotice : Reason → Nat → Nat
  | .probation, _            => 7                                   -- (1)
  | .byEmployee, y           => if y < 1 then 15 else 30            -- (2)
  | .businessOrIncapacity, y =>                                    -- (3)
      if y < 1 then 15 else if y ≤ 2 then 30
      else if y > 25 then 80 else min 60 (30 + 2 * (y - 2))
  | .fault, _                => 15                                  -- (4)

/-- 94(2), trailing sentence (a `napaka` element in PIS): an agreed longer
    period, but not over 60 days. -/
def maxAgreedByEmployee : Nat := 60
```

Notes for the implementer:
- `min 60 (30 + 2 * (y - 2))`: at y = 3 this gives 32, at y = 17 it gives 60. Where exactly the "Nad 25 let" rule starts (at 25 or after 25) should be settled by reading the wording and a second reading; record that choice.
- "od enega leta" / "od enega do dveh let" boundaries: model completed years explicitly and test boundaries.
- Collective agreements can change the employer-side figures (94(3)); make that an explicit parameter.

Boundary values to check with `decide` (computed by hand from the wording above):

| Reason | Years | Expected minimum (days) |
|---|---:|---:|
| probation | any | 7 |
| byEmployee | 0 | 15 |
| byEmployee | 1 | 30 |
| businessOrIncapacity | 0 | 15 |
| businessOrIncapacity | 1 | 30 |
| businessOrIncapacity | 2 | 30 |
| businessOrIncapacity | 3 | 32 |
| businessOrIncapacity | 26 | 80 (default, absent a sectoral agreement) |
| fault | any | 15 |

## 5. M3: contract checker

```lean
-- UNCOMPILED SKETCH. A contract clause set, as an LLM would emit it.
structure Offer where
  noticeByEmployee : Nat     -- čl. 12: "Delavec ima odpovedni rok 90 dni."  (example)
  noticeByEmployer : Nat     -- čl. 13: "Delodajalec ima odpovedni rok 15 dni." (example)
  payDay           : Nat     -- čl. 9:  "plača do 18. v mesecu"               (example)
  probationMonths  : Nat     -- čl. 4

def Offer.lawful (o : Offer) : Prop :=
  (∀ y < 50, minNotice .byEmployee y ≤ o.noticeByEmployee) ∧
  o.noticeByEmployee ≤ maxAgreedByEmployee ∧                 -- 94(2)
  (∀ y < 50, minNotice .businessOrIncapacity y ≤ o.noticeByEmployer) ∧
  1 ≤ o.payDay ∧ o.payDay ≤ 31

def sample : Offer := ⟨90, 15, 18, 6⟩

-- Expected verdict: clause 12 exceeds the 60-day cap, clause 13 is
-- below the 30 to 80 days owed after the first year of employment.
theorem sample_unlawful : ¬ sample.lawful := by decide
```

Caveats in this sketch:
- `∀ y < 50` is a bounded stand-in for "all lengths of service"; pick a clean formulation (e.g. compare against the maximum of `minNotice` over the relevant range, which is 80 for the employer side and 30 for the employee side).
- Bounded quantifiers over `Nat` may not be decidable as written; use a `List.range` check or a max-of-cases formulation so `decide` works.
- The contract clauses quoted are invented examples, not a real contract.
