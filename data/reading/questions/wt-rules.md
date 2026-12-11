# Working-time and leave rules: encoding check (ZDR-1 Arts. 142–165)

**Task.** For each row below, read the cited paragraph of ZDR-1 in the source file and say whether the encoding states what the quoted words say. Answer `agree` or `disagree` for each id, with reasons. Check figures, units, conditions and which cases a row covers.

**Source:** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14). Paragraph text includes indents and the sentences PIS tags `napaka` that follow an indent list.

**Model.** A situation gives facts of the case as measures, each 0 or 1: consent, uneven, nightWorker, riskyPost, fullTimeWorker, overtimeBan, shorterTimeByRegs, and the deviation flags devFullTime, devAverage, devDailyRest, devWeeklyRest, devContract (12 measures). overtimeBan is 1 only when the worker is in one of the first five cases of 146(2) and the conditions under which the cited article bars overtime are met. Quantities: fullTime (h/week), otWeek (h), otMonth (h), otYear (h), day (min), dailyRest (min), weeklyRest (min), breakTime (min), complementary (h/week), workDays (days/week), weekWork (h/week). A rule gives a floor or ceiling on one quantity when its condition holds. A coupling is a bound on a weighted sum of quantities, in minutes. Leave is a separate set of functions in working days.

**Answer format:** one JSON object per id: `{"finding": "<id>", "verdict": "agree" | "disagree", "notes": "<reasons>"}`.

## `wt.143-1.fullTime.atMost40`

- **Site:** 143(1)
- **Quote:** Polni delovni čas ne sme biti daljši od 40 ur na teden.
- **Encoding:** Rule: full time in force (hours per week) at most 40. Condition: no 157 contract (devContract = 0).

## `wt.143-4.fullTime.atLeast40`

- **Site:** 143(4)
- **Quote:** Če polni delovni čas ni določen z zakonom ali kolektivno pogodbo, se šteje kot polni delovni čas delovni čas 40 ur na teden.
- **Encoding:** Rule: full time in force (hours per week) at least 40. Condition: devFullTime = 0 (no law, other regulation or collective agreement sets the full time) and no 157 contract (devContract = 0). With 143(1) this fixes full time at 40 h.

## `wt.144-3.otWeek.atMost8`

- **Site:** 144(3)
- **Quote:** Nadurno delo lahko traja največ osem ur na teden
- **Encoding:** Rule: overtime per week (hours) at most 8. Condition: devAverage = 0 (the limits of 144(3) are not taken as averages) and no 157 contract (devContract = 0).

## `wt.144-3.otMonth.atMost20`

- **Site:** 144(3)
- **Quote:** največ 20 ur na mesec
- **Encoding:** Rule: overtime per month (hours) at most 20. Condition: devAverage = 0 and no 157 contract (devContract = 0).

## `wt.144-3.otYear.atMost170`

- **Site:** 144(3)
- **Quote:** največ 170 ur na leto
- **Encoding:** Rule: overtime per year (hours) at most 170. Condition: consent = 0 and no 157 contract (devContract = 0). Not guarded by devAverage.

## `wt.144-4.otYear.atMost230`

- **Site:** 144(4)
- **Quote:** Nadurno delo lahko s soglasjem delavca traja tudi preko letne časovne omejitve iz prejšnjega odstavka, vendar skupaj največ 230 ur na leto.
- **Encoding:** Rule: overtime per year (hours) at most 230. Condition: consent = 1 and no 157 contract (devContract = 0). The weekly and monthly overtime ceilings are not lifted.

## `wt.144-3.day.atMost600`

- **Site:** 144(3)
- **Quote:** Delovni dan lahko traja največ deset ur.
- **Encoding:** Rule: length of the working day (minutes, overtime and break included) at most 600. Condition: devAverage = 0 and no 157 contract (devContract = 0).

## `wt.146-2.otWeek.atMost0`

- **Site:** 146(2)
- **Quote:** Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona
- **Encoding:** Rule: overtime per week at most 0. Condition: overtimeBan = 1 or shorterTimeByRegs = 1 (one of the six cases of 146(2)), and no 157 contract (devContract = 0). Applies whatever the uneven flag (148(8)).

## `wt.146-2.otMonth.atMost0`

- **Site:** 146(2)
- **Quote:** Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona
- **Encoding:** Rule: overtime per month at most 0. Condition: overtimeBan = 1 or shorterTimeByRegs = 1, and no 157 contract (devContract = 0).

## `wt.146-2.otYear.atMost0`

- **Site:** 146(2)
- **Quote:** Delodajalec ne sme naložiti dela preko polnega delovnega časa po 144. in 145. členu tega zakona
- **Encoding:** Rule: overtime per year at most 0. Condition: overtimeBan = 1 or shorterTimeByRegs = 1, and no 157 contract (devContract = 0). Also with consent = 1: both 0 and 230 are ceilings, the lower binds.

## `wt.147-1.complementary.atMost8`

- **Site:** 147(1)
- **Quote:** Delavec, ki dela polni delovni čas, sme izjemoma skleniti pogodbo o zaposlitvi s krajšim delovnim časom z drugim delodajalcem, vendar največ za osem ur na teden
- **Encoding:** Rule: complementary work for another employer (hours per week) at most 8. Condition: fullTimeWorker = 1. Not guarded by devContract.

## `wt.148-5.workDays.atLeast4`

- **Site:** 148(5)
- **Quote:** Pri enakomerni razporeditvi polni delovni čas ne sme biti razporejen na manj kot štiri dni v tednu.
- **Encoding:** Rule: days per week over which full time is distributed at least 4. Condition: uneven = 0 (even distribution) and no 157 contract (devContract = 0).

## `wt.148-6.weekWork.atMost56`

- **Site:** 148(6)
- **Quote:** Pri neenakomerni razporeditvi ter začasni prerazporeditvi polnega delovnega časa delovni čas ne sme trajati več kot 56 ur na teden.
- **Encoding:** Rule: working time in a week (hours, overtime included) at most 56. Condition: uneven = 1 and no 157 contract (devContract = 0).

## `wt.152-2.day.atMost480`

- **Site:** 152(2)
- **Quote:** Delovni čas nočnega delavca, ki dela na delovnem mestu, na katerem iz ocene tveganja izhaja večja nevarnost za poškodbe ali zdravstvene okvare, ne sme trajati več kot osem ur na dan.
- **Encoding:** Rule: length of the working day (minutes) at most 480. Condition: nightWorker = 1, riskyPost = 1 and no 157 contract (devContract = 0). Applies beside the 600 ceiling; the lower binds.

## `wt.154-1.breakTime.atLeast30`

- **Site:** 154(1)
- **Quote:** Med dnevnim delom ima delavec, ki dela polni delovni čas, pravico do odmora, ki traja 30 minut.
- **Encoding:** Rule: break during daily work (minutes) at least 30. Condition: fullTimeWorker = 1, uneven = 0 and no 157 contract (devContract = 0).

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

## `wt.guard.144-3.otYear.consent0`

- **Site:** 144(4)
- **Quote:** s soglasjem delavca
- **Encoding:** Guard: the 170 h yearly overtime ceiling of 144(3) covers only consent = 0; the case consent = 1 is the exception of 144(4) (230 h).

## `wt.guard.154-1.uneven0`

- **Site:** 154(3)
- **Quote:** Dolžina odmora se v primeru neenakomerne razporeditve ali začasne prerazporeditve delovnega časa določi sorazmerno dolžini dnevnega delovnega časa.
- **Encoding:** Guard: the 30 min break floor of 154(1) covers only uneven = 0; under uneven = 1 the break length is set by 154(3) and is not encoded.

## `wt.guard.155-1.uneven0`

- **Site:** 155(2)
- **Quote:** Delavec, ki mu je delovni čas neenakomerno razporejen ali začasno prerazporejen
- **Encoding:** Guard: the 720 min daily-rest floor of 155(1) covers only uneven = 0; the case uneven = 1 is the exception of 155(2) (660 min).

## `wt.m.consent`

- **Site:** 144(4)
- **Quote:** s soglasjem delavca
- **Encoding:** Situation measure consent (0/1): the worker has consented to overtime beyond the yearly limit of 144(3).

## `wt.m.uneven`

- **Site:** 148(6)
- **Quote:** Pri neenakomerni razporeditvi ter začasni prerazporeditvi polnega delovnega časa
- **Encoding:** Situation measure uneven (0/1): working time is unevenly distributed or temporarily redistributed. Read by 148(5), 148(6), 154(1), 155(1) and 155(2).

## `wt.m.nightWorker`

- **Site:** 151(1)
- **Quote:** Delavec, ki dela ponoči vsaj tri ure svojega dnevnega delovnega časa oziroma delavec, ki dela ponoči vsaj tretjino polnega letnega delovnega časa, ima pravico do posebnega varstva (v nadaljnjem besedilu: nočni delavec).
- **Encoding:** Situation measure nightWorker (0/1): the worker is a night worker in the sense of this definition.

## `wt.m.riskyPost`

- **Site:** 152(2)
- **Quote:** na katerem iz ocene tveganja izhaja večja nevarnost za poškodbe ali zdravstvene okvare
- **Encoding:** Situation measure riskyPost (0/1): the risk assessment for the post shows a higher risk of injury or damage to health.

## `wt.m.fullTimeWorker`

- **Site:** 154(1)
- **Quote:** delavec, ki dela polni delovni čas
- **Encoding:** Situation measure fullTimeWorker (0/1): the worker works full time. Read by 147(1) and 154(1).

## `wt.m.overtimeBan.protection185`

- **Site:** 146(2)
- **Quote:** delavki ali delavcu v skladu z določbami tega zakona zaradi varstva nosečnosti in starševstva (185. člen)
- **Encoding:** Situation measure overtimeBan (0/1) is 1 when the worker is in this case of 146(2) and the conditions under which 185 bars overtime are met (for example, no prior written consent where 185 makes overtime depend on it, or pregnancy, the year after birth or breastfeeding with a risk shown by the risk assessment). The measure is a fact of the case; the encoding does not model the conditions of 185. Shared with the cases older worker, under 18, medical opinion, full time below 36 h on a post with higher risks.

## `wt.m.overtimeBan.older199`

- **Site:** 146(2)
- **Quote:** starejšemu delavcu (199. člen)
- **Encoding:** Situation measure overtimeBan is 1 when the worker is an older worker in this case of 146(2) and the condition under which 199 bars overtime is met (no written consent of the older worker). The measure is a fact of the case; the encoding does not model the condition of 199.

## `wt.m.overtimeBan.under18`

- **Site:** 146(2)
- **Quote:** delavcu, ki še ni dopolnil 18 let starosti
- **Encoding:** Situation measure overtimeBan is 1 in this case of 146(2).

## `wt.m.overtimeBan.medical`

- **Site:** 146(2)
- **Quote:** delavcu, kateremu bi se po pisnem mnenju izvajalca medicine dela, oblikovanem ob upoštevanju mnenja osebnega zdravnika, zaradi takega dela lahko poslabšalo zdravstveno stanje
- **Encoding:** Situation measure overtimeBan is 1 in this case of 146(2).

## `wt.m.overtimeBan.riskyShort`

- **Site:** 146(2)
- **Quote:** delavcu, ki ima polni delovni čas krajši od 36 ur na teden zaradi dela na delovnem mestu, kjer obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare v skladu s tretjim odstavkom 143. člena tega zakona
- **Encoding:** Situation measure overtimeBan is 1 in this case of 146(2).

## `wt.m.shorterTimeByRegs`

- **Site:** 146(2)
- **Quote:** delavcu, ki dela krajši delovni čas v skladu s predpisi o pokojninskem in invalidskem zavarovanju, predpisi o zdravstvenem zavarovanju ali drugimi predpisi
- **Encoding:** Situation measure shorterTimeByRegs (0/1): the worker works shorter hours under pension, disability, health insurance or other regulations (sixth case of 146(2)).

## `wt.dev.fullTime.143-2`

- **Site:** 143(2)
- **Quote:** Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden.
- **Encoding:** Deviation flag devFullTime (0/1): a law or collective agreement sets the full time. When 1, the 143(4) floor of 40 h is not in force; the 36 h floor of 143(2) is out of model.

## `wt.dev.fullTime.143-3`

- **Site:** 143(3)
- **Quote:** Z zakonom ali drugim predpisom v skladu z zakonom ali kolektivno pogodbo se lahko določi za delovna mesta, pri katerih obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare, polni delovni čas, ki traja manj kot 36 ur na teden.
- **Encoding:** Deviation flag devFullTime is also 1 when full time below 36 h is set for posts with higher risks.

## `wt.dev.average.144-3`

- **Site:** 144(3)
- **Quote:** Dnevna, tedenska in mesečna časovna omejitev se lahko upošteva kot povprečna omejitev v obdobju, določenem z zakonom ali kolektivno pogodbo
- **Encoding:** Deviation flag devAverage (0/1): the daily, weekly and monthly limits of 144(3) are taken as averages over a period set by law or collective agreement. When 1, the 600 min day, 8 h week and 20 h month ceilings are not in force; the averaged limits are out of model.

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

## `wt.dev.contract.157`

- **Site:** 157
- **Quote:** Delavec in delodajalec lahko v pogodbi o zaposlitvi drugače, ne glede na določbe tega zakona, uredita delovni čas, nočno delo, odmor, dnevni in tedenski počitek
- **Encoding:** Deviation flag devContract (0/1): a 157 contract arranges working time, night work, break and rest otherwise. When 1, every rule of 143–156 in the model is out of force; 147(1) stays.

## `wt.wf.shorterTimeByRegs.notFullTime`

- **Site:** 146(2)
- **Quote:** delavcu, ki dela krajši delovni čas
- **Encoding:** WellFormed conjunct: shorterTimeByRegs = 1 implies fullTimeWorker = 0 (a worker who 'dela krajši delovni čas' does not work full time). Excludes the situation with both set.

## `wt.def.day.includesBreak.142-1`

- **Site:** 142(1)
- **Quote:** Delovni čas je efektivni delovni čas in čas odmora po 154. členu tega zakona ter čas upravičenih odsotnosti z dela
- **Encoding:** Definition used: the quantity day (working time in a day) includes the break, so the break is not a separate term next to the day in the 24 h coupling.

## `wt.def.day.includesBreak.154-5`

- **Site:** 154(5)
- **Quote:** Čas odmora med dnevnim delom se všteva v delovni čas.
- **Encoding:** Definition used: the break counts as working time, so it lies inside the quantity day.

## `wt.c.155-1.dayPlusDailyRest`

- **Site:** 155(1)
- **Quote:** v obdobju 24 ur
- **Encoding:** Coupling (minutes): day + dailyRest ≤ 1440. The working day and the daily rest lie within one 24 h period.

## `wt.c.156-1.weekFullTime`

- **Site:** 156(1)
- **Quote:** Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena
- **Encoding:** Coupling (minutes): 60·fullTime + 60·otWeek + 60·complementary + weeklyRest + 6·dailyRest ≤ 10080. Full time, weekly overtime and complementary work, the weekly rest, and six daily rests together fit in 7 days.

## `wt.c.156-1.weekWork`

- **Site:** 156(1)
- **Quote:** Delavec ima v obdobju sedmih zaporednih dni, poleg pravice do dnevnega počitka iz prejšnjega člena
- **Encoding:** Coupling (minutes): 60·weekWork + 60·complementary + weeklyRest + 6·dailyRest ≤ 10080. The same 7-day fit for a week of uneven working time.

## `wt.fact.day1440`

- **Site:** fact
- **Quote:** (none: physical fact)
- **Encoding:** Physical fact: a 24 h period has 1440 minutes.

## `wt.fact.week10080`

- **Site:** fact
- **Quote:** (none: physical fact)
- **Encoding:** Physical fact: a period of seven consecutive days has 168 h = 10080 minutes.

## `leave.159-2.fourWeeks`

- **Site:** 159(2)
- **Quote:** Letni dopust v posameznem koledarskem letu ne sme biti krajši kot štiri tedne, ne glede na to, ali dela delavec polni delovni čas ali krajši delovni čas od polnega.
- **Encoding:** minLeaveDays: base floor of four weeks, as 4 × daysPerWeek working days, for full-time and part-time workers alike.

## `leave.159-2.weeksToDays`

- **Site:** 159(2)
- **Quote:** Minimalno število dni letnega dopusta delavca je odvisno od razporeditve delovnih dni v tednu za posameznega delavca.
- **Encoding:** Definition used: weeks become working days through the worker's working days per week (weeksToDays weeks daysPerWeek = weeks × daysPerWeek).

## `leave.160-4.workingDays`

- **Site:** 160(4)
- **Quote:** Letni dopust se določa in izrablja v delovnih dneh.
- **Encoding:** Definition used: leave is counted in working days.

## `leave.160-5.dayCounts`

- **Site:** 160(5)
- **Quote:** Kot dan letnega dopusta se šteje vsak delovni dan, ki je po razporeditvi delovnega časa pri delodajalcu za posameznega delavca določen kot delovni dan.
- **Encoding:** Definition used: a leave day is a day the worker's schedule makes a working day, so daysPerWeek is the worker's own number of working days.

## `leave.159-3.category`

- **Site:** 159(3)
- **Quote:** Starejši delavec, invalid, delavec z najmanj 60-odstotno telesno okvaro in delavec, ki neguje in varuje otroka, ki potrebuje posebno nego in varstvo v skladu s predpisi, ki urejajo družinske prejemke
- **Encoding:** minLeaveDays parameter category = true for any of these four kinds of worker.

## `leave.159-3.plus3`

- **Site:** 159(3)
- **Quote:** ima pravico do najmanj treh dodatnih dni letnega dopusta
- **Encoding:** minLeaveDays: plus 3 days when category = true, once even if several kinds apply.

## `leave.159-4.perChild`

- **Site:** 159(4)
- **Quote:** Delavec ima pravico do enega dodatnega dneva letnega dopusta za vsakega otroka, ki še ni dopolnil 15 let starosti.
- **Encoding:** minLeaveDays: plus 1 day per child under 15 (parameter children).

## `leave.161-1.proRata`

- **Site:** 161(1)
- **Quote:** Delavec, ki sklene delovno razmerje ali mu preneha delovno razmerje med koledarskim letom in ima v posameznem koledarskem letu obdobje zaposlitve krajše od enega leta, ima pravico do 1/12 letnega dopusta za vsak mesec zaposlitve
- **Encoding:** proRataDays annual months: 1/12 of the annual leave for each month of employment in the calendar year, for employment shorter than a year in that year.

## `leave.161-3.rounding`

- **Site:** 161(3)
- **Quote:** Pri izračunavanju sorazmernega dela letnega dopusta se najmanj polovica dneva zaokroži na cel dan letnega dopusta.
- **Encoding:** proRataDays rounds half a day or more up to a whole day, less than half a day down: (2·annual·months + 12) / 24.

## `leave.162-1.longestPart`

- **Site:** 162(1)
- **Quote:** Letni dopust je mogoče izrabiti v več delih, s tem, da mora en del trajati najmanj dva tedna.
- **Encoding:** minLongestPartDays daysPerWeek: one part of the leave at least two weeks = 2 × daysPerWeek working days.

## `leave.162-3.usedByYearEnd`

- **Site:** 162(3)
- **Quote:** delavec pa je dolžan do konca tekočega koledarskega leta izrabiti najmanj dva tedna
- **Encoding:** minUsedByYearEndDays daysPerWeek: at least two weeks (2 × daysPerWeek) used by the end of the current calendar year.

## `leave.165.maxPaidAbsence`

- **Site:** 165
- **Quote:** Delavec ima pravico do plačane odsotnosti z dela do skupaj največ sedem delovnih dni v posameznem koledarskem letu zaradi osebnih okoliščin.
- **Encoding:** Constant maxPaidAbsenceDays = 7: the worker's right to paid absence for personal circumstances totals up to 7 working days a calendar year. Not a grid rule.

## `leave.165.eachEvent`

- **Site:** 165
- **Quote:** Za vsak posamezni primer
- **Encoding:** The per-event floor applies to each listed event separately.

## `leave.165.perEvent`

- **Site:** 165
- **Quote:** ima delavec pravico do plačane odsotnosti z dela najmanj en delovni dan
- **Encoding:** Constant minPaidAbsencePerEvent = 1: at least one working day of paid absence per listed event.
