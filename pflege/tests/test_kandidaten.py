from __future__ import annotations

import datetime as dt

from bubatzpflege.kandidaten import nimm_auf
from bubatzpflege.modelle import Aenderung, Offene, Quelle, Relevanz, Urteil

URL = "https://example.org/a"
QUELLE = Quelle(URL, ("regeln/regeln.toml",))
JANUAR = dt.date(2027, 1, 5)
FEBRUAR = dt.date(2027, 2, 5)


def aenderung(alt: str, neu: str) -> Aenderung:
    return Aenderung(QUELLE, alt, neu)


def einer(alt: str = "a", neu: str = "b") -> Offene:
    return nimm_auf(Offene(), [aenderung(alt, neu)], {URL}, JANUAR)


def test_neue_aenderung_wird_ein_kandidat() -> None:
    kandidat = einer().kandidaten[URL]
    assert (kandidat.alt, kandidat.neu, kandidat.seit, kandidat.urteil) == ("a", "b", JANUAR, None)


def test_zweite_aenderung_behaelt_die_erste_basis_und_wird_neu_beurteilt() -> None:
    offen = einer()
    urteil = Urteil(relevant=Relevanz.JA, betrifft=[], beleg="b", grund="g")
    offen.kandidaten[URL] = offen.kandidaten[URL].model_copy(update={"urteil": urteil})
    kandidat = nimm_auf(offen, [aenderung("b", "c")], {URL}, FEBRUAR).kandidaten[URL]
    assert (kandidat.alt, kandidat.neu, kandidat.seit, kandidat.urteil) == ("a", "c", JANUAR, None)


def test_zurueckgenommene_aenderung_erledigt_den_kandidaten() -> None:
    assert nimm_auf(einer(), [aenderung("b", "a")], {URL}, FEBRUAR).kandidaten == {}


def test_ohne_neue_aenderung_bleibt_er_offen() -> None:
    assert list(nimm_auf(einer(), [], {URL}, FEBRUAR).kandidaten) == [URL]


def test_aus_dem_repo_entfernte_quelle_faellt_weg() -> None:
    assert nimm_auf(einer(), [], set(), FEBRUAR).kandidaten == {}
