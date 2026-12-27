# Contract checker rules: questions on ZDR-1

**Task.** Answer each question from the statute text below and nothing else. Give the answer in the form asked for, then your reasons in one to three sentences, naming the paragraph. Answer `undecided` when the words support more than one answer; do not pick the likelier one.

**Source.** `data/raw/zdr1_npb14.json` (ZDR-1, PIS NPB 14) and `data/raw/oz_npb04_4903572.json` (OZ, PIS NPB 4). The text is informational; only the Uradni list RS is authoritative.

**Answer format.** One JSON object per line: `{"finding": "<id>", "answer": "<answer>", "notes": "<reasons>"}`.

## Statute text

### ZDR-1

- **9(1)**: Pri sklepanju in prenehanju pogodbe o zaposlitvi in v času trajanja delovnega razmerja sta delodajalec in delavec dolžna upoštevati določbe tega in drugih zakonov, ratificiranih in objavljenih mednarodnih pogodb, drugih predpisov, kolektivnih pogodb in splošnih aktov delodajalca.
- **9(2)**: S pogodbo o zaposlitvi oziroma s kolektivno pogodbo se lahko določijo pravice, ki so za delavca ugodnejše, kot jih določa ta zakon.
- **9(3)**: Ne glede na določbo prejšnjega odstavka se lahko v primerih iz 33., 54., 59., 94., 120., 132., 144., 158., 172. in 222. člena tega zakona s kolektivno pogodbo določi tudi drugače.
- **12(1)**: Pogodba o zaposlitvi se sklepa za nedoločen čas, če s tem zakonom ni drugače določeno.
- **12(2)**: Če s pogodbo o zaposlitvi čas trajanja ni pisno določen oziroma če pogodba o zaposlitvi za določen čas ni sklenjena v pisni obliki ob nastopu dela, se domneva, da je pogodba o zaposlitvi sklenjena za nedoločen čas.
- **13(1)**: Glede sklepanja, veljavnosti, prenehanja in drugih vprašanj pogodbe o zaposlitvi se smiselno uporabljajo splošna pravila civilnega prava, če ni s tem ali z drugim zakonom drugače določeno.
- **13(2)**: Če obstajajo elementi delovnega razmerja v skladu s 4., v povezavi z 22. oziroma 54. členom tega zakona, se delo ne sme opravljati na podlagi pogodb civilnega prava, razen v primerih, ki jih določa zakon.
- **31(1)**: Pogodba o zaposlitvi mora vsebovati: - podatke o pogodbenih strankah z navedbo njunega prebivališča oziroma sedeža, - datum nastopa dela, - naziv delovnega mesta oziroma vrsto dela, s kratkim opisom dela, ki ga mora delavec opravljati po pogodbi o zaposlitvi in za katero se zahtevajo enaka raven in smer izobrazbe in drugi pogoji za opravljanje dela v skladu z 22. členom tega zakona, - kraj opravljanja dela; če ni naveden točni kraj, velja, da delavec opravlja delo na sedežu delodajalca, - čas, za katerega je sklenjena pogodba o zaposlitvi, razlog za sklenitev pogodbe o zaposlitvi za določen čas in določilo o načinu izrabe letnega dopusta, če je sklenjena pogodba o zaposlitvi za določen čas, - določilo ali gre za pogodbo o zaposlitvi s polnim ali krajšim delovnim časom, - določilo o dnevnem ali tedenskem delovnem času in razporeditvi delovnega časa, - določilo o znesku osnovne plače delavca v eurih, ki mu pripada za opravljanje dela po pogodbi o zaposlitvi ter o morebitnih drugih plačilih, - določilo o plačilu dodatkov in drugih sestavinah plače delavca, plačilnem obdobju, plačilnem dnevu in o načinu izplačevanja plače, - določilo o letnem dopustu oziroma načinu določanja letnega dopusta, - dolžino odpovednih rokov, - določilo o usposabljanju, ki ga zagotovi delodajalec, - navedbo kolektivnih pogodb, ki zavezujejo delodajalca oziroma splošnih aktov delodajalca, ki določajo pogoje dela delavca, in - druge pravice in obveznosti v primerih, določenih s tem zakonom.
- **31(2)**: V pogodbi o zaposlitvi se glede vprašanj, navedenih v sedmi, deveti, deseti, enajsti in dvanajsti alineji prejšnjega odstavka, stranki lahko sklicujeta na zakone, kolektivne pogodbe oziroma splošne akte delodajalca.
- **32**: Če je določilo v pogodbi o zaposlitvi v nasprotju s splošnimi določbami o minimalnih pravicah in obveznostih pogodbenih strank, določenimi z zakonom, kolektivno pogodbo oziroma splošnim aktom delodajalca, se uporabljajo določbe zakona, kolektivnih pogodb oziroma splošnih aktov delodajalca, s katerimi je delno določena vsebina pogodbe o zaposlitvi, kot sestavni del te pogodbe.
- **65(1)**: Pogodba o zaposlitvi se lahko sklene tudi za delovni čas, krajši od polnega delovnega časa.
- **65(2)**: Za krajši delovni čas se šteje čas, ki je krajši od polnega delovnega časa, ki velja pri delodajalcu.
- **65(3)**: Delavec, ki je sklenil pogodbo o zaposlitvi za krajši delovni čas, ima pogodbene in druge pravice ter obveznosti iz delovnega razmerja kot delavec, ki dela polni delovni čas in jih uveljavlja sorazmerno času, za katerega je sklenil delovno razmerje, razen tistih, za katere zakon določa drugače.
- **65(4)**: Delavec ima pravico do letnega dopusta v minimalnem trajanju v skladu s 159. členom tega zakona, pravico do regresa za letni dopust pa sorazmerno delovnemu času, za katerega je sklenil pogodbo o zaposlitvi, v skladu s petim odstavkom 131. člena tega zakona.
- **65(5)**: Delavec ima pravico do sodelovanja pri upravljanju v skladu s posebnim zakonom.
- **65(6)**: Če v pogodbi o zaposlitvi ni drugače dogovorjeno, delodajalec delavcu, ki dela krajši delovni čas, ne sme naložiti dela preko dogovorjenega delovnega časa, razen v primerih iz 145. člena tega zakona.
- **73(1)**: Če poslovodna oseba ali prokurist sklepa pogodbo o zaposlitvi, lahko v pogodbi o zaposlitvi stranki, ne glede na drugi odstavek 9. člena tega zakona, drugače uredita pravice, obveznosti in odgovornosti iz delovnega razmerja v zvezi: - s pogoji in omejitvami delovnega razmerja za določen čas, - z delovnim časom, - z zagotavljanjem odmorov in počitkov, - s plačilom za delo, - z disciplinsko odgovornostjo, - s prenehanjem pogodbe o zaposlitvi.
- **73(2)**: Ne glede na 4. člen tega zakona se v primeru, ko se pogodba o zaposlitvi sklene med poslovodno osebo in družbo, katere edini lastnik je ta poslovodna oseba, oziroma zavodom, katerega edini ustanovitelj je ta poslovodna oseba, takšno razmerje lahko šteje kot delovno razmerje.
- **73(3)**: Glede pravic, obveznosti in odgovornosti poslovodne osebe iz prejšnjega odstavka se uporabljajo določbe prvega odstavka tega člena.
- **94(1)**: V primeru odpovedi pogodbe o zaposlitvi v času poskusnega dela s strani delavca ali delodajalca zaradi neuspešno opravljenega poskusnega dela je odpovedni rok sedem dni.
- **94(2)**: V primeru redne odpovedi pogodbe o zaposlitvi s strani delavca je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega leta zaposlitve pri delodajalcu 30 dni. S pogodbo o zaposlitvi ali kolektivno pogodbo je lahko dogovorjen daljši odpovedni rok, vendar ne daljši kot 60 dni.
- **94(3)**: V primeru redne odpovedi pogodbe o zaposlitvi s strani delodajalca iz poslovnega razloga ali iz razloga nesposobnosti je odpovedni rok: - do enega leta zaposlitve pri delodajalcu 15 dni, - od enega do dveh let zaposlitve pri delodajalcu 30 dni. Nad dve leti zaposlitve pri delodajalcu odpovedni rok v trajanju 30 dni narašča za vsako izpolnjeno leto zaposlitve pri delodajalcu za dva dni, največ pa do 60 dni. Nad 25 let zaposlitve pri delodajalcu je odpovedni rok 80 dni, če ni s kolektivno pogodbo na ravni dejavnosti določen drugačen odpovedni rok, vendar ne krajši kot 60 dni.
- **94(4)**: V primeru odpovedi pogodbe o zaposlitvi s strani delodajalca iz krivdnega razloga je odpovedni rok 15 dni.
- **94(5)**: Za dobo zaposlitve pri delodajalcu se šteje tudi doba zaposlitve pri njegovih pravnih prednikih.
- **125(1)**: V pogodbi o zaposlitvi se delavec in delodajalec lahko dogovorita o poskusnem delu.
- **125(2)**: Poskusno delo traja največ šest mesecev. Če se poskusno delo določi v pogodbi o zaposlitvi za določen čas, se trajanje poskusnega dela določi sorazmerno trajanju te pogodbe in naravi dela. Če se sklene nova zaporedna pogodba o zaposlitvi za določen čas za isto delo, ne sme vključevati poskusnega dela. Poskusno delo se lahko podaljša v primeru začasne odsotnosti z dela.
- **125(3)**: V času trajanja poskusnega dela lahko delavec redno odpove pogodbo o zaposlitvi.
- **125(4)**: Če delodajalec v času trajanja ali ob poteku poskusnega dela ugotovi, da delavec poskusnega dela ni uspešno opravil, lahko delavcu redno odpove pogodbo o zaposlitvi.
- **125(5)**: Delavec in delodajalec se lahko dogovorita o ustreznem denarnem povračilu namesto dela ali celotnega odpovednega roka v skladu s 96. členom tega zakona.
- **125(6)**: V času trajanja poskusnega dela lahko delodajalec delavcu odpove pogodbo o zaposlitvi tudi, če so podani razlogi za izredno odpoved ali zaradi postopka za prenehanje delodajalca ali prisilne poravnave.
- **125(7)**: Delavec je v primeru odpovedi pogodbe o zaposlitvi zaradi neuspešno opravljenega poskusnega dela upravičen do odpravnine, določene za primer redne odpovedi pogodbe o zaposlitvi iz poslovnih razlogov.
- **134(1)**: Plača se plačuje za plačilna obdobja, ki ne smejo biti daljša od enega meseca.
- **134(2)**: Plača se izplača najkasneje 18 dni po preteku plačilnega obdobja.
- **134(3)**: Če je plačilni dan dela prosti dan, se plača izplača najkasneje prvi naslednji delovni dan.
- **134(4)**: Delodajalec je dolžan predhodno pisno obvestiti delavce o plačilnem dnevu in vsakokratni spremembi plačilnega dne na pri delodajalcu običajen način (npr. na določenem oglasnem mestu v poslovnih prostorih delodajalca ali z uporabo informacijske tehnologije).
- **134(5)**: Morebitna plačila v naravi se zagotavljajo na v pogodbi o zaposlitvi dogovorjen način, glede na vrsto dela in obstoječe običaje.
- **143(1)**: Polni delovni čas ne sme biti daljši od 40 ur na teden.
- **143(2)**: Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden.
- **143(3)**: Z zakonom ali drugim predpisom v skladu z zakonom ali kolektivno pogodbo se lahko določi za delovna mesta, pri katerih obstajajo večje nevarnosti za poškodbe ali zdravstvene okvare, polni delovni čas, ki traja manj kot 36 ur na teden.
- **143(4)**: Če polni delovni čas ni določen z zakonom ali kolektivno pogodbo, se šteje kot polni delovni čas delovni čas 40 ur na teden.
- **144(1)**: Delavec je dolžan na zahtevo delodajalca opravljati delo preko polnega delovnega časa – nadurno delo: - v primerih izjemoma povečanega obsega dela, - če je potrebno nadaljevanje delovnega ali proizvodnega procesa, da bi se preprečila materialna škoda ali nevarnost za življenje in zdravje ljudi, - če je nujno, da se odvrne okvara na delovnih sredstvih, ki bi povzročila prekinitev dela, - če je potrebno, da se zagotovi varnost ljudi in premoženja ter varnost prometa, - v drugih izjemnih, nujnih in nepredvidenih primerih, določenih z zakonom ali kolektivno pogodbo na ravni dejavnosti.
- **144(2)**: Delodajalec mora delavcu nadurno delo odrediti v pisni obliki praviloma pred začetkom dela. Če zaradi narave dela ali nujnosti opravljanja nadurnega dela ni možno odrediti nadurnega dela delavcu pisno pred začetkom dela, se lahko nadurno delo odredi tudi ustno. V tem primeru se pisna odreditev vroči delavcu naknadno, vendar najkasneje do konca delovnega tedna po opravljenem nadurnem delu.
- **144(3)**: Nadurno delo lahko traja največ osem ur na teden, največ 20 ur na mesec in največ 170 ur na leto. Delovni dan lahko traja največ deset ur. Dnevna, tedenska in mesečna časovna omejitev se lahko upošteva kot povprečna omejitev v obdobju, določenem z zakonom ali kolektivno pogodbo, in ne sme biti daljše od šestih mesecev.
- **144(4)**: Nadurno delo lahko s soglasjem delavca traja tudi preko letne časovne omejitve iz prejšnjega odstavka, vendar skupaj največ 230 ur na leto. V primeru vsakokratne odreditve nadurnega dela, ki presega 170 ur na leto, mora delodajalec pridobiti pisno soglasje delavca.
- **144(5)**: V primeru odklonitve pisnega soglasja iz prejšnjega odstavka, delavec ne sme biti izpostavljen neugodnim posledicam v delovnem razmerju.
- **157**: Delavec in delodajalec lahko v pogodbi o zaposlitvi drugače, ne glede na določbe tega zakona, uredita delovni čas, nočno delo, odmor, dnevni in tedenski počitek, če gre za pogodbo o zaposlitvi - s poslovodno osebo ali prokuristom, - z vodilnim delavcem iz 74. člena tega zakona, - z delavcem, ki opravlja delo na domu, če delovnega časa ni mogoče vnaprej razporediti oziroma če si delavec lahko razporeja delovni čas samostojno in če sta mu zagotovljena varnost in zdravje pri delu.
- **159(1)**: Delavec pridobi pravico do letnega dopusta s sklenitvijo delovnega razmerja.
- **159(2)**: Letni dopust v posameznem koledarskem letu ne sme biti krajši kot štiri tedne, ne glede na to, ali dela delavec polni delovni čas ali krajši delovni čas od polnega. Minimalno število dni letnega dopusta delavca je odvisno od razporeditve delovnih dni v tednu za posameznega delavca.
- **159(3)**: Starejši delavec, invalid, delavec z najmanj 60-odstotno telesno okvaro in delavec, ki neguje in varuje otroka, ki potrebuje posebno nego in varstvo v skladu s predpisi, ki urejajo družinske prejemke, ima pravico do najmanj treh dodatnih dni letnega dopusta.
- **159(4)**: Delavec ima pravico do enega dodatnega dneva letnega dopusta za vsakega otroka, ki še ni dopolnil 15 let starosti.
- **160(1)**: Daljše trajanje letnega dopusta, kot je določeno v prejšnjem členu, se lahko določi s kolektivno pogodbo ali pogodbo o zaposlitvi.
- **160(2)**: Delodajalec je dolžan delavce najkasneje do 31. marca pisno obvestiti o odmeri letnega dopusta za tekoče koledarsko leto. Delodajalec lahko delavca obvesti tudi po elektronski poti na elektronski naslov delavca, ki ga zagotavlja in uporabo nalaga delodajalec.
- **160(3)**: Prazniki in dela prosti dnevi, odsotnost zaradi bolezni ali poškodbe ter drugi primeri opravičene odsotnosti z dela se ne vštevajo v dneve letnega dopusta.
- **160(4)**: Letni dopust se določa in izrablja v delovnih dneh.
- **160(5)**: Kot dan letnega dopusta se šteje vsak delovni dan, ki je po razporeditvi delovnega časa pri delodajalcu za posameznega delavca določen kot delovni dan.

### OZ

- **OZ 62(1)**: Rok, določen v dnevih, začne teči prvi dan po dogodku, od katerega se računa, konča pa se z iztekom zadnjega njegovega dneva.
- **OZ 62(2)**: Rok, določen v tednih, mesecih ali letih, se konča tistega dne, ki se po imenu in številki ujema z dnevom nastanka dogodka, od katerega začne teči; če takšnega dneva v zadnjem mesecu ni, pa se konča zadnji dan tega meseca.
- **OZ 62(3)**: Če zadnji dan roka sovpada z dnem, ko se po zakonu ne dela, se za zadnji dan roka šteje naslednji delavnik.
- **OZ 62(4)**: Začetek meseca označuje prvi dan v mesecu, sredina – petnajsti, konec pa zadnji dan v mesecu, če ne izhaja kaj drugega iz namena strank, iz narave pogodbenega razmerja ali iz običajev.

## Questions

### `c.94.floor.employee`

Under 94(2), is there any length of service with the employer for which the statutory period for regular termination by the worker is shorter than 15 days?

Answer: `yes`, `no` or `undecided`.

### `c.94.floor.employer`

Under 94(3), is there any length of service with the employer for which the statutory period for termination for a business reason or incapacity is shorter than 15 days?

Answer: `yes`, `no` or `undecided`.

### `c.94.serviceFree`

Which periods, in days, does Art. 94 set without regard to length of service for (a) termination because of an unsuccessful probation and (b) termination by the employer for a fault reason? Answer `<a>;<b>`.

Answer: two numbers.

### `c.94.employeeShorter`

No collective agreement applies. A contract gives the worker, who has 3 years of service, a period of 10 days for their own regular termination. Is that term in line with Art. 94(2), read with 9(2)?

Answer: `yes`, `no` or `undecided`.

### `c.94.increase`

How many days is the employer's period for a business reason after 10 years and 3 months of service? Give one number if the text fixes it; if the text supports more than one number, answer `undecided` and give the numbers in the notes.

Answer: a number or `undecided`.

### `c.94.agreementLower`

Employer, business reason, 4 years of service. The collective agreement that applies sets 20 days. Does ZDR-1 let a collective agreement set a period this short?

Answer: `yes`, `no` or `undecided`.

### `c.94.contractLower`

The same case, but no collective agreement applies and the employment contract sets 20 days. Is that term in line with ZDR-1?

Answer: `yes`, `no` or `undecided`.

### `c.94.agreementOver60`

A collective agreement sets 75 days for regular termination by the worker, and the contract repeats 75 days. Does ZDR-1 let the collective agreement do that?

Answer: `yes`, `no` or `undecided`.

### `c.94.over25.sectorLow`

Employer, business reason, 30 years of service. A sector-level collective agreement sets 50 days. Do 50 days suffice?

Answer: `yes`, `no` or `undecided`.

### `c.94.over25.notSector`

Employer, business reason, 30 years of service. A company-level collective agreement (not sector-level) sets 70 days. Do 70 days suffice?

Answer: `yes`, `no` or `undecided`.

### `c.time.month`

A period is stated as one month. Under OZ 62(2), applied through ZDR-1 13(1), what are its smallest and largest possible lengths in calendar days? Answer `<min>;<max>`.

Answer: two numbers.

### `c.time.twoMonths`

The same for two months. Answer `<min>;<max>`.

Answer: two numbers.

### `c.94.month30`

The statutory period is 30 days and the contract says one month. Is the contractual period at least 30 days whatever the date of notice?

Answer: `yes`, `no` or `undecided`.

### `c.94.month15`

The statutory period is 15 days and the contract says one month. Is the contractual period at least 15 days whatever the date of notice?

Answer: `yes`, `no` or `undecided`.

### `c.9-3.articles`

Which of the Articles 31, 94, 125, 134, 143, 144, 159, 160 does 9(3) list as ones where a collective agreement may set things otherwise? Answer with the numbers in order, separated by `;`.

Answer: numbers.

### `c.9-3.direction`

In the cases 9(3) lists, may a collective agreement set a rule less favourable to the worker than the statute?

Answer: `yes`, `no` or `undecided`.

### `c.9-3.contract`

May an employment contract rely on 9(3) by itself, with no collective agreement, to be less favourable to the worker than the statute?

Answer: `yes`, `no` or `undecided`.

### `c.125.max`

What is the longest probation 125(2) allows, in months, leaving aside extension for absence?

Answer: a number.

### `c.125.agreement`

A collective agreement sets 9 months of probation. Does ZDR-1 let it?

Answer: `yes`, `no` or `undecided`.

### `c.125.fixedTerm`

A fixed-term contract for 8 months has 6 months of probation. Do the words of 125(2) by themselves settle whether that length is allowed? Answer `yes` if they settle it, `no` if they do not.

Answer: `yes` or `no`.

### `c.134.period`

What is the longest pay period 134(1) allows, in months?

Answer: a number.

### `c.134.day18`

The pay period is the calendar month. Pay is due by the 18th day of the following month. In line with 134(2)?

Answer: `yes`, `no` or `undecided`.

### `c.134.day20`

The same, but by the 20th day of the following month. In line with Art. 134?

Answer: `yes`, `no` or `undecided`.

### `c.134.agreement`

A collective agreement moves pay day to the 25th day of the following month. Does ZDR-1 let it?

Answer: `yes`, `no` or `undecided`.

### `c.134.monthNotNamed`

A contract says pay is due by the 18th day of the month and does not say for which month. Can compliance with 134(2) be told from that sentence alone?

Answer: `yes` or `no`.

### `c.143.over40`

A contract sets full-time work of 42 hours a week. In line with ZDR-1? (The worker is not in a category of Art. 157 or 73.)

Answer: `yes`, `no` or `undecided`.

### `c.143.agreementOver40`

A collective agreement sets full time at 42 hours a week. Does ZDR-1 let it?

Answer: `yes`, `no` or `undecided`.

### `c.143.under40`

A contract calls 38 hours a week full time. It does not say whether a law or collective agreement sets that full time. Can it be told from the contract alone whether 38 hours is a valid full time?

Answer: `yes` or `no`.

### `c.144.week12`

A contract agrees up to 12 hours of overtime in a week. No collective agreement applies and no law sets an averaging period. In line with 144(3)?

Answer: `yes`, `no` or `undecided`.

### `c.144.year200`

A contract agrees up to 200 hours of overtime a year and says nothing about the worker's written consent each time. Can compliance with 144(3) and (4) be told from that term alone?

Answer: `yes` or `no`.

### `c.144.year240`

A contract agrees up to 240 hours of overtime a year. No collective agreement applies. The worker consents in writing. In line with ZDR-1?

Answer: `yes`, `no` or `undecided`.

### `c.144.agreementYear`

A collective agreement sets the yearly overtime limit at 240 hours. Does ZDR-1 let it?

Answer: `yes`, `no` or `undecided`.

### `c.159.fiveDays`

The worker works 5 days a week. What is the least annual leave under 159(2), in working days?

Answer: a number.

### `c.159.sixDays`

The same for 6 days a week.

Answer: a number.

### `c.159.noSchedule`

A contract gives 20 working days of leave a year and does not say how many days a week the worker works. Can compliance with 159(2) be told from that?

Answer: `yes` or `no`.

### `c.159.child`

5 days a week, one child aged 6, none of the categories of 159(3). Least annual leave in working days?

Answer: a number.

### `c.159.categoryChild`

5 days a week, a disabled worker with two children under 15. Least annual leave in working days?

Answer: a number.

### `c.159.agreement`

A collective agreement sets 18 working days of leave for a 5-day week. Does ZDR-1 let it?

Answer: `yes`, `no` or `undecided`.

### `c.160.unit`

A contract says 20 days of annual leave without saying working days. Under Art. 160, are those days counted as working days?

Answer: `yes`, `no` or `undecided`.

### `c.31-2.items`

Number the indents of 31(1) from 1. Which may be covered by a reference to laws, collective agreements or general acts under 31(2)? Answer with the numbers in order, separated by `;`.

Answer: numbers.

### `c.31-2.basicPay`

A contract states no amount of basic pay and refers to the collective agreement for it. Does 31(2) allow that?

Answer: `yes`, `no` or `undecided`.

### `c.31.fixedOnly`

Indent 5 of 31(1) names three things. How many of them are required only when the contract is for a fixed term?

Answer: a number.

### `c.31.workplace`

If the exact place of work is not stated, does the text itself say where the work is done?

Answer: `yes`, `no` or `undecided`.

### `c.73-157.director`

For a contract with a managing director (poslovodna oseba), which of the Articles 94, 134, 143, 144, 159 may the contract itself arrange otherwise under Art. 73 or 157? Answer with the numbers in order, separated by `;`.

Answer: numbers.
