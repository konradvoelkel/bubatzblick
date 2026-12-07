from __future__ import annotations

import datetime as dt

import pytest

from bubatzpflege.modelle import Abruf, Art, Quelle, QuellStand
from bubatzpflege.vergleich import DIFF_ZEILEN, MINDEST_ZEICHEN, vergleiche

HEUTE = dt.date(2027, 1, 5)
VORHER = dt.date(2026, 12, 5)
QUELLE = Quelle("https://example.org/a", ("regeln/regeln.toml",))


KOPF = "k" * MINDEST_ZEICHEN


def seite(text: str) -> Abruf:
    return Abruf(200, f"<p>{KOPF}</p><p>{text}</p>".encode(), "text/html")


def test_erster_lauf_legt_nur_die_basis_an() -> None:
    stand, meldung = vergleiche(QUELLE, seite("alt"), None, HEUTE)
    assert meldung is None
    assert stand == QuellStand(text=f"{KOPF}\nalt", gelesen_am=HEUTE)


def test_gleicher_text_ist_keine_meldung() -> None:
    alt = QuellStand(text=f"{KOPF}\nalt", gelesen_am=VORHER, fehlschlaege=1)
    stand, meldung = vergleiche(QUELLE, seite("alt"), alt, HEUTE)
    assert meldung is None
    assert stand.fehlschlaege == 0


def test_geaenderter_text_kommt_mit_diff() -> None:
    alt = QuellStand(text=f"{KOPF}\nbis 2027", gelesen_am=VORHER)
    stand, meldung = vergleiche(QUELLE, seite("bis 2029"), alt, HEUTE)
    assert meldung is not None
    assert meldung.art is Art.GEAENDERT
    assert "-bis 2027" in meldung.einzelheit and "+bis 2029" in meldung.einzelheit
    assert meldung.fundstellen == QUELLE.fundstellen
    assert stand.text == f"{KOPF}\nbis 2029"


def test_langer_diff_wird_gekuerzt() -> None:
    alt = QuellStand(text="x", gelesen_am=VORHER)
    lang = "".join(f"<p>{i}</p>" for i in range(DIFF_ZEILEN * 2))
    _, meldung = vergleiche(QUELLE, Abruf(200, lang.encode(), "text/html"), alt, HEUTE)
    assert meldung is not None
    assert len(meldung.einzelheit.splitlines()) == DIFF_ZEILEN + 1
    assert "gekürzt" in meldung.einzelheit


@pytest.mark.parametrize("status", [404, 410])
def test_verschwunden_wird_sofort_gemeldet(status: int) -> None:
    _, meldung = vergleiche(QUELLE, Abruf(status), None, HEUTE)
    assert meldung is not None and meldung.art is Art.VERSCHWUNDEN


@pytest.mark.parametrize(
    ("abruf", "art"),
    [
        (Abruf(403), Art.NICHT_ERREICHBAR),
        (Abruf(None, fehler="Zeitgrenze"), Art.NICHT_ERREICHBAR),
        (Abruf(200, b"<script>x</script>", "text/html"), Art.OHNE_TEXT),
        (Abruf(200, b"<p>Bitte JavaScript aktivieren</p>", "text/html"), Art.OHNE_TEXT),
    ],
)
def test_stoerung_erst_beim_zweiten_mal_und_alter_text_bleibt(abruf: Abruf, art: Art) -> None:
    alt = QuellStand(text="alt", gelesen_am=VORHER)
    erster, meldung = vergleiche(QUELLE, abruf, alt, HEUTE)
    assert meldung is None
    assert (erster.text, erster.gelesen_am, erster.fehlschlaege) == ("alt", VORHER, 1)
    zweiter, meldung = vergleiche(QUELLE, abruf, erster, HEUTE)
    assert meldung is not None and meldung.art is art
    assert zweiter.fehlschlaege == 2


def test_nach_stoerung_wird_gegen_den_alten_text_verglichen() -> None:
    alt = QuellStand(text="alt", gelesen_am=VORHER, fehlschlaege=3)
    _, meldung = vergleiche(QUELLE, seite("neu"), alt, HEUTE)
    assert meldung is not None and meldung.art is Art.GEAENDERT


def test_erster_lesbarer_stand_nach_fehlern_ist_basis() -> None:
    alt = QuellStand(fehlschlaege=2)
    _, meldung = vergleiche(QUELLE, seite("neu"), alt, HEUTE)
    assert meldung is None
