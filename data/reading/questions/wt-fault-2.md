# Fault question wt-fault-2: working time in a week under even distribution in the 7-day coupling

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Read the cited paragraphs there.

## Situation

Situation measures (each 0 or 1): `uneven = 0` (working time is evenly distributed, not redistributed). Every deviation flag is 0 (`devFullTime`, `devAverage`, `devDailyRest`, `devWeeklyRest`, `devContract`). The other measures may take any value allowed by `WellFormed`.

Quantity: `weekWork`, meaning working time in a week including overtime, in hours (148(6)).

## Quoted words involved

- 148(6) (row `wt.148-6.weekWork.atMost56`; encoded as a ceiling of 56 h/week with the condition `uneven = 1`): "Pri neenakomerni razporeditvi ter začasni prerazporeditvi polnega delovnega časa delovni čas ne sme trajati več kot 56 ur na teden."
- 148(5) (row `wt.148-5.workDays.atLeast4`; encoded with the condition `uneven = 0`): "Pri enakomerni razporeditvi polni delovni čas ne sme biti razporejen na manj kot štiri dni v tednu."
- 156(1) (row `wt.c.156-1.weekWork`; encoded as the 7-day coupling 60·weekWork + 60·complementary + weeklyRest + 6·dailyRest ≤ 10080 min): "Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena"
- Under even distribution, the encoding also has the 7-day coupling `wt.c.156-1.weekFullTime` over full time (143(1): "Polni delovni čas ne sme biti daljši od 40 ur na teden.") and weekly overtime (144(3): "Nadurno delo lahko traja največ osem ur na teden"). That coupling has the same 156(1) quote.

## What the Lean side shows (proved over the encoding)

- `wt_uncapped` (`SlLaw/Audit/ZDR1WorkingTime.lean`) states that the coupling quantities with neither a ceiling nor a floor in some well-formed, deviation-free situation are exactly `[complementary, weekWork]`. `wt_uncapped_iff` extends this to every situation.
- In the encoding, `weekWork` has a ceiling only through 148(6), whose condition is `uneven = 1`. With `uneven = 0`, no encoded rule limits `weekWork`, and `extreme` sets it to 0 in the coupling `wt.c.156-1.weekWork` (`wt_coherent`).

## Questions

1. Is this situation real? That is, under even distribution, is weekly working time a quantity the text limits on its own, apart from full time and overtime?
2. Does the text itself order or resolve these rules? For example, does another article cap this quantity, or exclude the case?
