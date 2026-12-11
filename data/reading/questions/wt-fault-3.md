# Fault question wt-fault-3: paid personal absence, the per-event minimum against the yearly total

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Read Art. 165 there.

## Situation

Leave inputs: in one calendar year, the worker has 8 events, each one of the personal circumstances that 165 lists.

## Quoted words involved

- 165 (row `leave.165.maxPaidAbsence`; encoded as the constant `maxPaidAbsenceDays = 7`): "Delavec ima pravico do plačane odsotnosti z dela do skupaj največ sedem delovnih dni v posameznem koledarskem letu zaradi osebnih okoliščin."
- 165 (row `leave.165.eachEvent`): "Za vsak posamezni primer"
- 165 (row `leave.165.perEvent`; encoded as the constant `minPaidAbsencePerEvent = 1`): "ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan"

## What the Lean side shows (proved over the encoding)

- In `SlLaw/Rules/ZDR1/Leave.lean`, the example under the comment "Noted for the fault reading (ruling T5-165)" is `8 * minPaidAbsencePerEvent = 8 ∧ maxPaidAbsenceDays < 8 * minPaidAbsencePerEvent`, proved by `decide`. Eight events at one day each come to 8 days, more than the 7-day total.
- The encoding does not say which of the two figures governs when they meet.

## Questions

1. Is this situation real? That is, can a worker have more than seven qualifying events in one calendar year?
2. Does the text itself order or resolve these rules? For example, does another article cap this quantity, or exclude the case?
