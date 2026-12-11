# Fault question wt-fault-1: complementary work of a part-time worker in the 7-day coupling

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Read the cited paragraphs there.

## Situation

Situation measures (each 0 or 1): `fullTimeWorker = 0` (the worker does not work full time). Every deviation flag is 0 (`devFullTime`, `devAverage`, `devDailyRest`, `devWeeklyRest`, `devContract`). The other measures may take any value allowed by `WellFormed`.

Quantity: `complementary`, meaning hours per week of work under a contract with another employer (147(1)).

## Quoted words involved

- 147(1) (row `wt.147-1.complementary.atMost8`; encoded as a ceiling of 8 h/week with the condition `fullTimeWorker = 1`): "Delavec, ki dela polni delovni čas, sme izjemoma skleniti pogodbo o zaposlitvi s krajšim delovnim časom z drugim delodajalcem, vendar največ za osem ur na teden"
- 156(1) (rows `wt.c.156-1.weekFullTime`, `wt.c.156-1.weekWork`; encoded as 7-day couplings in minutes that include `60·complementary`): "Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena"
- 156(1) (row `wt.156-1.weeklyRest.atLeast1440.perWeek`): "pravico do počitka v trajanju najmanj 24 neprekinjenih ur"

## What the Lean side shows (proved over the encoding)

- `wt_uncapped` (`SlLaw/Audit/ZDR1WorkingTime.lean`) states that the coupling quantities with neither a ceiling nor a floor in some well-formed, deviation-free situation are exactly `[complementary, weekWork]`. `wt_uncapped_iff` extends this from the grid to every situation.
- In the encoding, `complementary` has a ceiling only through 147(1), whose condition is `fullTimeWorker = 1`. With `fullTimeWorker = 0`, no encoded rule limits `complementary`.
- `wt_coherent` uses `extreme`, which sets a quantity with no ceiling and no floor to 0. So for this situation the 7-day couplings are checked with `complementary = 0`.

## Questions

1. Is this situation real? That is, does a worker who does not work full time ever work for another employer in a way the 7-day rest of 156(1) has to cover?
2. Does the text itself order or resolve these rules? For example, does another article cap this quantity, or exclude the case?
