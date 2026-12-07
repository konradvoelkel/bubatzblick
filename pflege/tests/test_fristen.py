from __future__ import annotations

import datetime as dt

import pytest

from bubatzpflege.fristen import FristFehler, faellige, lies_fristen
from bubatzpflege.modelle import Frist

HEUTE = dt.date(2027, 1, 5)
ZONEN = """
[[zone]]
id = "befristet"
name = "Zone A"
quelle = "https://example.org/a"
gueltig_bis = 2027-01-14

[[zone]]
id = "unbefristet"
name = "Zone B"
quelle = "https://example.org/b"
"""
REGELN = """
[[regel]]
id = "mit"
titel = "Regel mit Wiedervorlage"
quelle = "https://example.org/c"
wiedervorlage = 2027-02-01

[[regel]]
id = "ohne"
titel = "Regel ohne"
quelle = "https://example.org/d"
"""


def frist(tage: int, ablauf: bool) -> Frist:
    return Frist(
        kennung="k",
        titel="t",
        datum=HEUTE + dt.timedelta(days=tage),
        quelle="q",
        ablauf=ablauf,
    )


def test_liest_ablauf_und_wiedervorlage() -> None:
    gelesen = lies_fristen(ZONEN, REGELN)
    assert [(f.kennung, f.datum, f.ablauf) for f in gelesen] == [
        ("befristet", dt.date(2027, 1, 14), True),
        ("mit", dt.date(2027, 2, 1), False),
    ]


@pytest.mark.parametrize(
    ("tage", "ablauf", "dabei"),
    [
        (75, True, True),
        (76, True, False),
        (-45, True, True),
        (-46, True, False),
        (31, False, True),
        (32, False, False),
        (-400, False, True),
    ],
)
def test_faelligkeit(tage: int, ablauf: bool, dabei: bool) -> None:
    assert bool(faellige([frist(tage, ablauf)], HEUTE)) is dabei


def test_nach_datum_sortiert() -> None:
    assert [f.datum for f in faellige([frist(9, True), frist(1, True)], HEUTE)] == [
        HEUTE + dt.timedelta(days=1),
        HEUTE + dt.timedelta(days=9),
    ]


@pytest.mark.parametrize(
    "zonen",
    ["kein toml [", '[[zone]]\nid = "x"\nname = "y"\nquelle = "z"\ngueltig_bis = "bald"'],
)
def test_falsche_form_ist_ein_fehler(zonen: str) -> None:
    with pytest.raises(FristFehler):
        lies_fristen(zonen, "")
