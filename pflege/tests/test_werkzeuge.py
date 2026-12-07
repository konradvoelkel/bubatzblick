from __future__ import annotations

import datetime as dt

import pytest

from bubatzpflege.modelle import Abruf
from bubatzpflege.werkzeuge import ABSCHNITT, Abgelehnt, Werkbank

AMT = "https://www.stadt.example/verordnung"
ANLAGE = "https://ris.stadt.example/anlage"
FREMD = "https://boese.example/"
SATZ = "Die Verordnung gilt nun bis Ende 2029."
HTML = (
    f'<p>{SATZ}</p><p>{"Fuelltext " * 20}</p><a href="{ANLAGE}">Anlage</a> <a href="{FREMD}">x</a>'
)
REGELN = f'''[[regel]]
id = "a"
quelle = "{AMT}"
stand = 2026-01-01
text = "gilt bis 2027"

[[regel]]
id = "b"
quelle = "https://andere.example/"
stand = 2026-01-01
text = "unveraendert"
'''
MD = "Die Zone gilt bis 2027.\n\nAnderer Absatz.\n"
HEUTE = dt.date(2027, 1, 5)


def bank(seiten: dict[str, Abruf] | None = None) -> Werkbank:
    netz = seiten or {AMT: Abruf(200, HTML.encode(), "text/html")}
    return Werkbank(
        {"regeln/regeln.toml": REGELN, "staedte/x.md": MD},
        erlaubt={AMT},
        holer=lambda url: netz.get(url, Abruf(404)),
        amtlich={"stadt.example"},
    )


def ersetze(werkbank: Werkbank, **anders: str) -> str:
    argumente = {
        "datei": "staedte/x.md",
        "alt": "bis 2027",
        "neu": "bis 2029",
        "quelle": AMT,
        "zitat": SATZ,
    } | anders
    return werkbank.ersetze(**argumente)


def test_lies_gibt_die_datei_oder_nur_passende_stellen() -> None:
    werkbank = bank()
    assert werkbank.lies("staedte/x.md", "") == MD
    gefunden = werkbank.lies("regeln/regeln.toml", 'id = "b"')
    assert "unveraendert" in gefunden and "gilt bis 2027" not in gefunden


@pytest.mark.parametrize("datei", ["../geheim", "/etc/passwd", "Makefile", "viewer/app.js"])
def test_nur_inhaltsdateien(datei: str) -> None:
    with pytest.raises(Abgelehnt):
        bank().lies(datei, "")


def test_nur_freigegebene_adressen_und_links_derselben_domain() -> None:
    seiten = {url: Abruf(200, HTML.encode(), "text/html") for url in (AMT, ANLAGE, FREMD)}
    werkbank = bank(seiten)
    with pytest.raises(Abgelehnt):
        werkbank.hole_quelle(ANLAGE, 0)  # noch nicht verlinkt gesehen
    assert SATZ in werkbank.hole_quelle(AMT, 0)
    assert SATZ in werkbank.hole_quelle(ANLAGE, 0)
    with pytest.raises(Abgelehnt):
        werkbank.hole_quelle(FREMD, 0)


def test_langer_text_kommt_in_abschnitten() -> None:
    lang = "".join(f"<p>Zeile {i}</p>" for i in range(20_000))
    werkbank = bank({AMT: Abruf(200, lang.encode(), "text/html")})
    erster = werkbank.hole_quelle(AMT, 0)
    assert len(erster) < ABSCHNITT + 500 and f"ab={ABSCHNITT}" in erster
    assert werkbank.hole_quelle(AMT, ABSCHNITT) != erster


def test_ersetzen_mit_beleg() -> None:
    werkbank = bank()
    werkbank.hole_quelle(AMT, 0)
    ersetze(werkbank)
    assert "bis 2029" in werkbank.dateien["staedte/x.md"]
    assert [e.quelle for e in werkbank.ersetzungen] == [AMT]
    assert "-Die Zone gilt bis 2027." in werkbank.diff()
    assert "+Die Zone gilt bis 2029." in werkbank.diff()


@pytest.mark.parametrize(
    ("anders", "gelesen"),
    [
        ({}, False),  # Quelle nie geholt
        ({"zitat": "Die Verordnung gilt bis Ende 2031."}, True),
        ({"zitat": "2029"}, True),  # zu kurz, belegt nichts
        ({"alt": "steht nicht da"}, True),
        ({"alt": " "}, True),  # mehrfach vorhanden
        ({"neu": "bis 2029 <script>x</script>"}, True),
        ({"neu": "bis 2029 (https://boese.example/)"}, True),
        ({"datei": "Makefile"}, True),
        ({"datei": "regeln/regeln.toml", "alt": 'id = "a"', "neu": 'id = "a'}, True),
        ({"datei": "regeln/regeln.toml", "alt": 'text = "unveraendert"', "neu": "stand = 1"}, True),
    ],
)
def test_ersetzen_wird_abgelehnt(anders: dict[str, str], gelesen: bool) -> None:
    werkbank = bank()
    if gelesen:
        werkbank.hole_quelle(AMT, 0)
    with pytest.raises(Abgelehnt):
        ersetze(werkbank, **anders)
    assert werkbank.diff() == ""


def test_stand_setzt_der_code_nur_bei_gelesener_quelle() -> None:
    werkbank = bank()
    werkbank.hole_quelle(AMT, 0)
    ersetze(werkbank, datei="regeln/regeln.toml", alt="gilt bis 2027", neu="gilt bis 2029")
    ersetze(werkbank, datei="regeln/regeln.toml", alt="unveraendert", neu="anders")
    werkbank.setze_stand(HEUTE)
    erste, zweite = werkbank.dateien["regeln/regeln.toml"].split("\n\n")
    assert "stand = 2027-01-05" in erste
    assert "stand = 2026-01-01" in zweite


@pytest.mark.parametrize(
    ("alt", "neu", "erlaubt"),
    [
        ("gueltig_bis = 2027-01-14", "gueltig_bis = 2029-12-31", True),
        ("bbox = [1, 2]", "bbox = [1, 3]", False),
        ('name = "Park"', 'name = "Platz"', False),
        ('name = "Park"', 'name = "Park"\n[[zone]]\nname = "Neu"', False),
    ],
)
def test_in_config_nur_laufzeit_und_begleittext(alt: str, neu: str, erlaubt: bool) -> None:
    zone = '[[zone]]\nname = "Park"\ngueltig_bis = 2027-01-14\nbbox = [1, 2]\n'
    werkbank = Werkbank(
        {"config/sonderzonen.toml": zone},
        {AMT},
        lambda url: Abruf(200, HTML.encode(), "text/html"),
        {"stadt.example"},
    )
    werkbank.hole_quelle(AMT, 0)
    argumente = {"datei": "config/sonderzonen.toml", "alt": alt, "neu": neu}
    if erlaubt:
        ersetze(werkbank, **argumente)
        assert werkbank.diff()
    else:
        with pytest.raises(Abgelehnt):
            ersetze(werkbank, **argumente)


PRESSE = "https://zeitung.example/artikel"


def test_presse_ist_kein_beleg_und_steht_in_keiner_meldung() -> None:
    werkbank = Werkbank(
        {"staedte/x.md": MD},
        {PRESSE, ANLAGE},
        lambda url: Abruf(200, HTML.encode(), "text/html"),
        amtlich={"stadt.example"},
    )
    werkbank.hole_quelle(PRESSE, 0)
    with pytest.raises(Abgelehnt):
        ersetze(werkbank, quelle=PRESSE)
    werkbank.hole_quelle(ANLAGE, 0)
    werkbank.melde(f"Siehe {PRESSE} und {ANLAGE}.")
    assert PRESSE not in werkbank.meldungen[0] and ANLAGE in werkbank.meldungen[0]
    ersetze(werkbank, quelle=ANLAGE)
