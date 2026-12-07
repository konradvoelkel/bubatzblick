from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import Any

from bubatzpflege.modelle import (
    Abruf,
    Aufruf,
    Frist,
    Kandidat,
    Offene,
    Relevanz,
    Urteil,
    Zug,
)
from bubatzpflege.pruefung import (
    MAX_AUFTRAEGE,
    MAX_ZUEGE,
    OBERGRENZE_AUFTRAG_USD,
    OBERGRENZE_LAUF_USD,
    auftraege,
    pruefe,
)

URL = "https://stadt.example/a"
HEUTE = dt.date(2027, 1, 5)
INHALTE = {"staedte/x.md": f"Gilt bis 2027 ([Stadt]({URL}))."}
SEITE = b"<p>Die Verordnung gilt nun bis Ende 2029.</p><p>" + b"Fuelltext " * 20 + b"</p>"


def kandidat(url: str = URL, relevant: Relevanz | None = Relevanz.JA) -> Kandidat:
    urteil = Urteil(relevant=relevant, betrifft=[], beleg="", grund="neu") if relevant else None
    return Kandidat(
        url=url, fundstellen=("staedte/x.md",), alt="a", neu="b", seit=HEUTE, urteil=urteil
    )


def offene(*kandidaten: Kandidat) -> Offene:
    return Offene(kandidaten={k.url: k for k in kandidaten})


def frist(url: str = URL) -> Frist:
    return Frist(kennung="z", titel="Zone", datum=HEUTE, quelle=url, ablauf=True)


def test_auftraege_aus_urteilen_und_fristen() -> None:
    liste = auftraege(offene(kandidat()), [frist(), frist("https://b.example/")], INHALTE)
    assert [a.url for a in liste] == [URL, "https://b.example/"]
    assert len(liste[0].anlaesse) == 2  # Urteil und Frist zur selben Quelle
    assert liste[0].fundstellen == ("staedte/x.md",)


def test_unbeurteilte_gehen_nicht_an_opus() -> None:
    assert auftraege(offene(kandidat(relevant=None)), [], INHALTE) == []


def test_der_auftrag_zeigt_die_ganze_seite_nicht_nur_den_zitierenden_absatz() -> None:
    inhalte = {"staedte/x.md": f"Gilt bis 22 Uhr.\n\nSiehe [Stadt]({URL})."}
    modell = Skript(FERTIG)
    liste = auftraege(offene(kandidat()), [], inhalte)
    pruefe(liste, inhalte, modell, lambda url: Abruf(404), HEUTE, ())
    assert "Gilt bis 22 Uhr." in modell.verlaeufe[0][0]["content"]


class Skript:
    def __init__(self, *zuege: Zug) -> None:
        self.zuege = list(zuege)
        self.verlaeufe: list[list[Any]] = []

    def __call__(self, verlauf: list[Any]) -> Zug:
        self.verlaeufe.append(list(verlauf))
        return self.zuege.pop(0) if len(self.zuege) > 1 else self.zuege[0]


def ruft(*aufrufe: tuple[str, Mapping[str, object]], kosten: float = 0.01) -> Zug:
    liste = [Aufruf(f"t{i}", name, dict(arg)) for i, (name, arg) in enumerate(aufrufe)]
    return Zug(inhalt=["roh"], aufrufe=liste, ende="tool_use", kosten_usd=kosten)


FERTIG = Zug(inhalt=["fertig"], aufrufe=[], ende="end_turn", kosten_usd=0.01)
HOLE = ("hole_quelle", {"url": URL, "ab": 0})
ERSETZE = (
    "ersetze",
    {
        "datei": "staedte/x.md",
        "alt": "bis 2027",
        "neu": "bis 2029",
        "quelle": URL,
        "zitat": "gilt nun bis Ende 2029",
    },
)


def lauf(modell: Skript, urls: tuple[str, ...] = (URL,)) -> Any:
    kandidaten = offene(*(kandidat(url) for url in urls))
    liste = auftraege(kandidaten, [], INHALTE)
    seite = Abruf(200, SEITE, "text/html")
    return pruefe(liste, INHALTE, modell, lambda url: seite, HEUTE, {"stadt.example"})


def test_lesen_ersetzen_fertig() -> None:
    modell = Skript(ruft(HOLE), ruft(ERSETZE, ("melde", {"text": "Bitte ansehen"})), FERTIG)
    ergebnis, diff = lauf(modell)
    befund = ergebnis.befunde[0]
    assert (len(befund.ersetzungen), befund.meldungen, befund.abbruch) == (1, ["Bitte ansehen"], "")
    assert "+Gilt bis 2029" in diff
    assert ergebnis.kosten_usd == befund.kosten_usd > 0
    # Verlauf waechst nur: Auftrag, Antwort, Werkzeugergebnis.
    zweiter = modell.verlaeufe[1]
    assert zweiter[1] == {"role": "assistant", "content": ["roh"]}
    assert zweiter[2]["content"][0]["tool_use_id"] == "t0"


def test_abgelehntes_und_unbekanntes_geht_als_fehler_zurueck() -> None:
    modell = Skript(ruft(ERSETZE, ("rm", {}), ("lies", {"datei": 1})), FERTIG)
    ergebnis, diff = lauf(modell)
    resultate = modell.verlaeufe[1][2]["content"]
    assert [r["is_error"] for r in resultate] == [True, True, True]
    assert diff == "" and ergebnis.befunde[0].ersetzungen == []


def test_kostengrenze_je_auftrag() -> None:
    modell = Skript(ruft(HOLE, kosten=OBERGRENZE_AUFTRAG_USD))
    ergebnis, _ = lauf(modell)
    assert len(modell.verlaeufe) == 1
    assert "Kosten" in ergebnis.befunde[0].abbruch


def test_grenze_fuer_zuege() -> None:
    modell = Skript(ruft(HOLE))
    ergebnis, _ = lauf(modell)
    assert len(modell.verlaeufe) == MAX_ZUEGE
    assert ergebnis.befunde[0].abbruch


def test_ablehnung_oder_abschneiden_fuehrt_keine_werkzeuge_aus() -> None:
    abgeschnitten = Zug(inhalt=[], aufrufe=ruft(HOLE).aufrufe, ende="max_tokens", kosten_usd=0.1)
    modell = Skript(abgeschnitten)
    ergebnis, _ = lauf(modell)
    assert len(modell.verlaeufe) == 1 and "max_tokens" in ergebnis.befunde[0].abbruch


def test_obergrenze_des_laufs_laesst_den_rest_ungeprueft() -> None:
    urls = tuple(f"https://stadt.example/{i:02}" for i in range(MAX_AUFTRAEGE + 2))
    modell = Skript(Zug(inhalt=[], aufrufe=[], ende="end_turn", kosten_usd=1.0))
    ergebnis, _ = lauf(modell, urls)
    assert len(ergebnis.befunde) == int(OBERGRENZE_LAUF_USD)
    assert len(ergebnis.befunde) + len(ergebnis.ungeprueft) == len(urls)


def test_hoechstzahl_der_auftraege() -> None:
    urls = tuple(f"https://stadt.example/{i:02}" for i in range(MAX_AUFTRAEGE + 2))
    ergebnis, _ = lauf(Skript(FERTIG), urls)
    assert (len(ergebnis.befunde), len(ergebnis.ungeprueft)) == (MAX_AUFTRAEGE, 2)


def test_der_auftrag_nennt_alle_inhaltsdateien() -> None:
    # Sonst findet das Modell die Regel zu einer Seite nicht und aendert nur eine der beiden.
    inhalte = INHALTE | {"regeln/regeln.toml": ""}
    modell = Skript(FERTIG)
    pruefe(auftraege(offene(kandidat()), [], inhalte), inhalte, modell, nichts, HEUTE, ())
    assert "regeln/regeln.toml" in modell.verlaeufe[0][0]["content"]


def nichts(url: str) -> Abruf:
    return Abruf(404)
