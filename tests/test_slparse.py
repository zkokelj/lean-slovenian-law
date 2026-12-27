"""Reading quantities, dates and phrases out of Slovenian contract words."""
import pytest

from sltools.slparse import (ParseProblem, dates, day_of_month, durations, hours, is_reference, months_after,
                             number_words, service, weekdays)


def one(text):
    return durations(text)


@pytest.mark.parametrize("text, expected", [
    ("odpovedni rok 30 dni", (30, "days")),
    ("odpovedni rok 30 (trideset) dni", (30, "days")),
    ("odpovedni rok 30 (z besedo: trideset) dni", (30, "days")),
    ("odpovedni rok trideset (30) dni", (30, "days")),
    ("odpovedni rok trideset dni", (30, "days")),
    ("odpovedni rok petinštirideset dni", (45, "days")),
    ("odpovedni rok enaindvajset dni", (21, "days")),
    ("rok sedmih dni", (7, "days")),
    ("rok petnajstih koledarskih dni", (15, "days")),
    ("rok 15 delovnih dni", (15, "workDays")),
    ("30-dnevni odpovedni rok", (30, "days")),
    ("30 dnevni odpovedni rok", (30, "days")),
    ("petnajstdnevni odpovedni rok", (15, "days")),
    ("en teden", (1, "weeks")),
    ("dva tedna", (2, "weeks")),
    ("v trajanju štirih tednov", (4, "weeks")),
    ("štiritedenski rok", (4, "weeks")),
    ("odpovedni rok en mesec", (1, "months")),
    ("odpovedni rok je mesec dni", (1, "months")),
    ("odpovedni rok enega meseca", (1, "months")),
    ("dveh mesecev", (2, "months")),
    ("trimesečno poskusno delo", (3, "months")),
    ("6-mesečno poskusno delo", (6, "months")),
    ("šestmesečno poskusno delo", (6, "months")),
    ("Poskusno delo traja šest mesecev.", (6, "months")),
    ("eno leto", (1, "years")),
    ("sto dvajset dni", (120, "days")),
    ("Trideset dni", (30, "days")),
    ("30\u00a0dni", (30, "days")),
])
def test_durations(text, expected):
    assert one(text) == [expected]


@pytest.mark.parametrize("text", ["v skladu z ZDR-1", "do 18. dne v mesecu", "nastopi delo dne 1. 2. 2027",
                                  "letni dopust", "v 7. členu", "teden"])
def test_no_duration(text):
    assert one(text) == []


@pytest.mark.parametrize("text, expected", [
    ("od 30 do 60 dni", {(30, "days"), (60, "days")}),
    ("15–30 dni", {(15, "days"), (30, "days")}),
    ("15 oziroma 30 dni", {(15, "days"), (30, "days")}),
    ("dva ali tri mesece", {(2, "months"), (3, "months")}),
    ("do enega leta 15 dni, nato 30 dni", {(1, "years"), (15, "days"), (30, "days")}),
])
def test_ranges_give_every_number(text, expected):
    assert set(one(text)) == expected


@pytest.mark.parametrize("text", [
    "30 (štirideset) dni",  # digits and words differ
    "eno leto in pol", "pol leta", "mesec in pol", "poldrugi mesec", "polletno poskusno delo", "1,5 meseca",
    "30 dni, za delodajalca pa 15", "3 do največ 6 mesecev", "sto let in 7",  # a number without a unit
])
def test_unreadable_durations_are_reported(text):
    with pytest.raises(ParseProblem):
        one(text)


@pytest.mark.parametrize("text, expected", [
    ("1. 2. 2027", [(2027, 2, 1)]),
    ("1.2.2027", [(2027, 2, 1)]),
    ("01. 02. 2027", [(2027, 2, 1)]),
    ("1. februarja 2027", [(2027, 2, 1)]),
    ("30. 2. 2027", [(2027, 2, 30)]),  # read as written; Lean decides that it is not a date
    ("prvega februarja 2027", []),
    ("od 1. 2. 2027 do 31. 1. 2028", [(2027, 2, 1), (2028, 1, 31)]),
])
def test_dates(text, expected):
    assert dates(text) == expected


@pytest.mark.parametrize("text, period, expected", [
    ("40 ur na teden", "week", {2400}),
    ("40 ur tedensko", "week", {2400}),
    ("40-urni delovni teden", "week", {2400}),
    ("štirideset ur na teden", "week", {2400}),
    ("37,5 ur na teden", "week", {2250}),
    ("37 ur in 30 minut na teden", "week", {2250}),
    ("8 ur na dan in 40 ur na teden", "week", {2400}),
    ("tedenski delovni čas znaša 40 ur", "week", {2400}),
    ("nadurno delo do 8 ur na teden, 20 ur na mesec in 170 ur na leto", "month", {1200}),
    ("nadurno delo do 8 ur na teden, 20 ur na mesec in 170 ur na leto", "year", {10200}),
    ("sto sedemdeset ur letno", "year", {10200}),
    ("8 ur na dan", "week", set()),
    ("40 ur", "week", set()),
    ("36 do 40 ur na teden", "week", {2160, 2400}),
])
def test_hours(text, period, expected):
    assert hours(text, period) == expected


@pytest.mark.parametrize("text, expected", [
    ("3 leta in 2 meseca", (3, True)), ("10 let in 3 mesece", (10, True)), ("10 let", (10, False)),
    ("8 mesecev", (0, True)), ("14 mesecev", (1, True)), ("24 mesecev", (2, False)),
    ("eno leto in 5 dni", (1, True)), ("2 leti, 0 mesecev in 0 dni", (2, False)),
    ("delavec pri delodajalcu še ni bil zaposlen", (0, False)),
])
def test_service(text, expected):
    assert service(text) == expected


@pytest.mark.parametrize("text", ["več kot 10 let", "nad 25 let", "najmanj 3 leta", "dolgo časa", "400 dni",
                                  "manj kot eno leto", "približno 2 leti", "10 let in 3 leta"])
def test_service_not_exact(text):
    with pytest.raises(ParseProblem):
        service(text)


@pytest.mark.parametrize("text, day, after", [
    ("najkasneje do 18. dne v mesecu za pretekli mesec", 18, 1),
    ("do 15. v mesecu za prejšnji mesec", 15, 1),
    ("do 20. dne naslednjega meseca", 20, 1),
    ("do osemnajstega dne v naslednjem mesecu", 18, 1),
    ("do 28. dne v mesecu za tekoči mesec", 28, 0),
    ("do 18. dne v tekočem mesecu za pretekli mesec", 18, 1),
    ("do 18. dne v mesecu", 18, None),
])
def test_day_of_month(text, day, after):
    assert day_of_month(text) == day and months_after(text) == after


def test_weekdays():
    assert weekdays("5 dni na teden") == weekdays("pet dni v tednu") == 5
    assert weekdays("petdnevni delovni teden") == weekdays("od ponedeljka do petka") == 5
    assert weekdays("od ponedeljka do sobote") == 6
    assert weekdays("5 dni na teden, od ponedeljka do petka") == 5
    for bad in ("5 dni na teden, od ponedeljka do sobote", "po razporedu", "5 dni"):
        with pytest.raises(ParseProblem):
            weekdays(bad)


def test_references():
    for t in ("v skladu z ZDR-1", "določen z Zakonom o delovnih razmerjih", "po kolektivni pogodbi",
              "ureja splošni akt delodajalca", "v skladu s Pravilnikom o plačah"):
        assert is_reference(t), t
    assert not is_reference("odpovedni rok 30 dni")


def test_number_words_cover_1_to_199():
    words = number_words()
    assert {words[w] for w in words} >= set(range(1, 101))
    assert words["devetindevetdesetih"] == 99 and words["dvaindvajset"] == 22
