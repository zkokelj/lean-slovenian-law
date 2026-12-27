/-!
# ZDR-1 rules on the terms of an employment contract: Arts. 9, 31, 125, 134 and the counting of time

Source: ZDR-1 NPB 14 (`data/raw/zdr1_npb14.json`) and OZ NPB 4 (`data/raw/oz_npb04_4903572.json`).
The encoding is a reading of the text. Each figure has a row in `contractQuotes` with its verbatim
Slovenian words; `tests/test_contract_rules.py` checks each quote against the pinned text. The two
readings behind it are in `data/reading/contract-rules.jsonl`.

Rules that live elsewhere: notice periods in `Art94.lean`, full time and overtime (143, 144) in
`WorkingTime.lean`, annual leave (159, 160) in `Leave.lean`.
-/

namespace SlLaw.ZDR1.ContractTerms

/-- 9(3): the articles in whose cases a collective agreement may set things otherwise, also less
favourably to the worker ("ne glede na določbo prejšnjega odstavka"). Whether this also lifts a limit
that the article itself sets for collective agreements (60 days in 94(2)) is open. -/
def agreementArticles : List String :=
  ["33", "54", "59", "94", "120", "132", "144", "158", "172", "222"]

/-- Whether 9(3) lets a collective agreement deviate from article `art`. -/
def agreementMayDeviate (art : String) : Bool := agreementArticles.contains art

/-- 125(2): probation lasts at most six months. -/
def maxProbationMonths : Nat := 6

/-- 134(1): a pay period is at most one month. -/
def maxPayPeriodMonths : Nat := 1

/-- 134(2): pay is due at most 18 days after the end of the pay period. -/
def maxPayDelayDays : Nat := 18

/-- 143(2): a law or collective agreement may set a full time shorter than 40 hours, not under 36. -/
def minAgreedFullTimeHours : Nat := 36

/-- 31(2): the indents of 31(1) that a contract may cover by a reference to laws, collective
agreements or general acts of the employer: seventh and ninth to twelfth. -/
def referenceIndents : List Nat := [7, 9, 10, 11, 12]

example : agreementMayDeviate "94" = true := by decide
example : agreementMayDeviate "144" = true := by decide
example : agreementMayDeviate "125" = false := by decide
example : agreementMayDeviate "134" = false := by decide
example : agreementMayDeviate "143" = false := by decide
example : agreementMayDeviate "159" = false := by decide

/-! ## Quotes: `(id, site, verbatim quote)`. Sites of OZ start with `OZ `. -/

def contractQuotes : List (String × String × String) := [
  ("contract.9-2.moreFavourable", "9(2)",
   "S pogodbo o zaposlitvi oziroma s kolektivno pogodbo se lahko določijo pravice, ki so za delavca ugodnejše, kot jih določa ta zakon."),
  ("contract.9-3.agreement", "9(3)",
   "Ne glede na določbo prejšnjega odstavka se lahko v primerih iz 33., 54., 59., 94., 120., 132., 144., 158., 172. in 222. člena tega zakona s kolektivno pogodbo določi tudi drugače."),
  ("contract.12-2.presumedIndefinite", "12(2)",
   "Če s pogodbo o zaposlitvi čas trajanja ni pisno določen oziroma če pogodba o zaposlitvi za določen čas ni sklenjena v pisni obliki ob nastopu dela, se domneva, da je pogodba o zaposlitvi sklenjena za nedoločen čas."),
  ("contract.13-1.civilLaw", "13(1)",
   "Glede sklepanja, veljavnosti, prenehanja in drugih vprašanj pogodbe o zaposlitvi se smiselno uporabljajo splošna pravila civilnega prava, če ni s tem ali z drugim zakonom drugače določeno."),
  ("contract.31-1.parties", "31(1)",
   "podatke o pogodbenih strankah z navedbo njunega prebivališča oziroma sedeža"),
  ("contract.31-1.startDate", "31(1)", "datum nastopa dela"),
  ("contract.31-1.job", "31(1)", "naziv delovnega mesta oziroma vrsto dela, s kratkim opisom dela"),
  ("contract.31-1.workplace", "31(1)",
   "kraj opravljanja dela; če ni naveden točni kraj, velja, da delavec opravlja delo na sedežu delodajalca"),
  ("contract.31-1.term", "31(1)",
   "čas, za katerega je sklenjena pogodba o zaposlitvi, razlog za sklenitev pogodbe o zaposlitvi za določen čas in določilo o načinu izrabe letnega dopusta, če je sklenjena pogodba o zaposlitvi za določen čas"),
  ("contract.31-1.workType", "31(1)",
   "določilo ali gre za pogodbo o zaposlitvi s polnim ali krajšim delovnim časom"),
  ("contract.31-1.hours", "31(1)",
   "določilo o dnevnem ali tedenskem delovnem času in razporeditvi delovnega časa"),
  ("contract.31-1.basicPay", "31(1)", "določilo o znesku osnovne plače delavca v eurih"),
  ("contract.31-1.payTerms", "31(1)",
   "določilo o plačilu dodatkov in drugih sestavinah plače delavca, plačilnem obdobju, plačilnem dnevu in o načinu izplačevanja plače"),
  ("contract.31-1.leave", "31(1)",
   "določilo o letnem dopustu oziroma načinu določanja letnega dopusta"),
  ("contract.31-1.notice", "31(1)", "dolžino odpovednih rokov"),
  ("contract.31-1.training", "31(1)", "določilo o usposabljanju, ki ga zagotovi delodajalec"),
  ("contract.31-1.agreements", "31(1)",
   "navedbo kolektivnih pogodb, ki zavezujejo delodajalca oziroma splošnih aktov delodajalca, ki določajo pogoje dela delavca"),
  ("contract.31-2.reference", "31(2)",
   "V pogodbi o zaposlitvi se glede vprašanj, navedenih v sedmi, deveti, deseti, enajsti in dvanajsti alineji prejšnjega odstavka, stranki lahko sklicujeta na zakone, kolektivne pogodbe oziroma splošne akte delodajalca."),
  ("contract.125-2.max", "125(2)", "Poskusno delo traja največ šest mesecev."),
  ("contract.125-2.fixedTerm", "125(2)",
   "Če se poskusno delo določi v pogodbi o zaposlitvi za določen čas, se trajanje poskusnega dela določi sorazmerno trajanju te pogodbe in naravi dela."),
  ("contract.134-1.period", "134(1)",
   "Plača se plačuje za plačilna obdobja, ki ne smejo biti daljša od enega meseca."),
  ("contract.134-2.delay", "134(2)",
   "Plača se izplača najkasneje 18 dni po preteku plačilnega obdobja."),
  ("contract.143-2.shorterFullTime", "143(2)",
   "Z zakonom oziroma kolektivno pogodbo se lahko določi kot polni delovni čas delovni čas, ki je krajši od 40 ur na teden, vendar ne manj kot 36 ur na teden."),
  ("contract.OZ62-2.months", "OZ 62(2)",
   "Rok, določen v tednih, mesecih ali letih, se konča tistega dne, ki se po imenu in številki ujema z dnevom nastanka dogodka, od katerega začne teči; če takšnega dneva v zadnjem mesecu ni, pa se konča zadnji dan tega meseca.")
]

end SlLaw.ZDR1.ContractTerms
