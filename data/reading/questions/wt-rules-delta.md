# Working-time rules, changed rows: encoding check (ZDR-1 Arts. 146, 158)

**Task.** This file lists only the rows added or changed after the earlier check. For each row below, read the cited paragraph of ZDR-1 in the source file and say whether the encoding states what the quoted words say. Answer `agree` or `disagree` for each id, with reasons. Check figures, units, conditions and which cases a row covers.

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Paragraph text includes indents and the sentences PIS tags `napaka` that follow an indent list.

**Model.** A situation gives facts of the case as measures, each 0 or 1: consent, uneven, nightWorker, riskyPost, fullTimeWorker, overtimeBan, shorterTimeByRegs, and the deviation flags devFullTime, devAverage, devDailyRest, devWeeklyRest, devContract (12 measures). overtimeBan is 1 only when the worker is in one of the first five cases of 146(2) and the conditions under which the cited article bars overtime are met. Quantities: fullTime (h/week), otWeek (h), otMonth (h), otYear (h), day (min), dailyRest (min), weeklyRest (min), breakTime (min), complementary (h/week), workDays (days/week), weekWork (h/week). A rule gives a floor or ceiling on one quantity when its condition holds. A coupling is a bound on a weighted sum of quantities, in minutes. Leave is a separate set of functions in working days. The daily rest floors of 155(1) and 155(2) are guarded by devDailyRest = 0; the weekly rest floor of 156(1) by devWeeklyRest = 0.

**Answer format:** one JSON object per id: `{"finding": "<id>", "verdict": "agree" | "disagree", "notes": "<reasons>"}`.

## `wt.m.overtimeBan.protection185`

- **Site:** 146(2)
- **Quote:** delavki ali delavcu v skladu z določbami tega zakona zaradi varstva nosečnosti in starševstva (185. člen)
- **Encoding:** Situation measure overtimeBan (0/1) is 1 when the worker is in this case of 146(2) and the conditions under which 185 bars overtime are met (for example, no prior written consent where 185 makes overtime depend on it, or pregnancy, the year after birth or breastfeeding with a risk shown by the risk assessment). The measure is a fact of the case; the encoding does not model the conditions of 185. Shared with the cases older worker, under 18, medical opinion, full time below 36 h on a post with higher risks.

## `wt.m.overtimeBan.older199`

- **Site:** 146(2)
- **Quote:** starejšemu delavcu (199. člen)
- **Encoding:** Situation measure overtimeBan is 1 when the worker is an older worker in this case of 146(2) and the condition under which 199 bars overtime is met (no written consent of the older worker). The measure is a fact of the case; the encoding does not model the condition of 199.

## `wt.dev.dailyRest.158-2`

- **Site:** 158(2)
- **Quote:** Z zakonom ali kolektivnimi pogodbami na ravni dejavnosti se lahko določi, da se dnevni in tedenski počitek v povprečnem minimalnem trajanju, kot ga določa zakon, v primerih izmenskega dela zagotavlja v določenem daljšem časovnem obdobju
- **Encoding:** Deviation flag devDailyRest (0/1): for shift work, a law or sector-level collective agreement lets daily rest be given as an average over a longer period. When 1, the daily rest floors of 155(1) and 155(2) are not in force. 158(2) averages daily and weekly rest together, so such a case sets devWeeklyRest as well.

## `wt.dev.dailyRest.158-3`

- **Site:** 158(3)
- **Quote:** se lahko z zakonom ali kolektivnimi pogodbami na ravni dejavnosti določi, da se dnevni ali tedenski počitek v povprečnem minimalnem trajanju, kot je določen z zakonom, zagotavlja v določenem daljšem časovnem obdobju
- **Encoding:** Deviation flag devDailyRest is 1 when, under 158(3), a law or sector-level collective agreement lets the daily rest be given as an average over a longer period. 158(3) allows daily or weekly rest, so this flag is independent of devWeeklyRest.

## `wt.dev.weeklyRest.158-2`

- **Site:** 158(2)
- **Quote:** Z zakonom ali kolektivnimi pogodbami na ravni dejavnosti se lahko določi, da se dnevni in tedenski počitek v povprečnem minimalnem trajanju, kot ga določa zakon, v primerih izmenskega dela zagotavlja v določenem daljšem časovnem obdobju
- **Encoding:** Deviation flag devWeeklyRest (0/1): for shift work, a law or sector-level collective agreement lets weekly rest be given as an average over a longer period. When 1, the weekly rest floor of 156(1) is not in force. 158(2) averages daily and weekly rest together, so such a case sets devDailyRest as well.

## `wt.dev.weeklyRest.158-3`

- **Site:** 158(3)
- **Quote:** se lahko z zakonom ali kolektivnimi pogodbami na ravni dejavnosti določi, da se dnevni ali tedenski počitek v povprečnem minimalnem trajanju, kot je določen z zakonom, zagotavlja v določenem daljšem časovnem obdobju
- **Encoding:** Deviation flag devWeeklyRest is 1 when, under 158(3), a law or sector-level collective agreement lets the weekly rest be given as an average over a longer period. 158(3) allows daily or weekly rest, so this flag is independent of devDailyRest.

## `wt.155-1.dailyRest.atLeast720`

- **Site:** 155(1)
- **Quote:** Delavec ima v obdobju 24 ur pravico do počitka, ki traja nepretrgoma najmanj 12 ur.
- **Encoding:** Rule: unbroken rest in a 24 h period (minutes) at least 720. Condition: uneven = 0, devDailyRest = 0 and no 157 contract (devContract = 0).

## `wt.155-2.dailyRest.atLeast660`

- **Site:** 155(2)
- **Quote:** Delavec, ki mu je delovni čas neenakomerno razporejen ali začasno prerazporejen, ima v obdobju 24 ur pravico do počitka, ki traja nepretrgoma najmanj 11 ur.
- **Encoding:** Rule: unbroken rest in a 24 h period (minutes) at least 660. Condition: uneven = 1, devDailyRest = 0 and no 157 contract (devContract = 0).

## `wt.156-1.weeklyRest.atLeast1440.perWeek`

- **Site:** 156(1)
- **Quote:** pravico do počitka v trajanju najmanj 24 neprekinjenih ur
- **Encoding:** Rule: unbroken rest in a 7-day period, beside the daily rest (minutes) at least 1440, modelled per 7-day period. Condition: devWeeklyRest = 0 and no 157 contract (devContract = 0).
