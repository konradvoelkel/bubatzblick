from __future__ import annotations

import datetime as dt
import json
from collections.abc import Mapping

import pytest

from bubatzpflege.modelle import Anfrage, Antwort, Auftrag, SuchErgebnis, Treffer
from bubatzpflege.sieb import Frager
from bubatzpflege.suche import (
    MAX_HITS_PRO_ORT,
    Sucher,
    SuchFehler,
    anfragen,
    orte,
    suche,
    zeitraum,
)

STAEDTE = """
[[stadt]]
slug = "koeln"
name = "Köln"
land = "Nordrhein-Westfalen"
[[stadt]]
slug = "bonn"
name = "Bonn"
land = "Nordrhein-Westfalen"
"""
HEUTE = dt.date(2027, 1, 5)
# Erfundene Treffer: aus echten Antworten wird nichts aufgehoben.
AMT = Treffer("https://stadt.example/neu", "Neue Verordnung", "Ab März gilt ein Verbot.")
ALT = Treffer("https://stadt.example/alt", "Alte Seite", "steht schon im Repo")
INHALTE = {
    "staedte/staedte.toml": STAEDTE,
    "staedte/koeln.md": f"Text zu Köln ({ALT.url}).",
    "regeln/regeln.toml": '[[regel]]\nid = "k1"\nort = "koeln"\ntext = "alt"\n',
}


def test_je_stadt_zwei_je_land_eine_dazu_allgemeine() -> None:
    liste = anfragen(orte(STAEDTE), 2027)
    etiketten = [etikett for etikett, _ in liste]
    assert etiketten.count("Köln") == 2 and etiketten.count("Nordrhein-Westfalen") == 1
    assert len(liste) == 2 + 2 + 1 + etiketten.count("Allgemein")
    assert any("Köln" in frage and "2027" in frage for _, frage in liste)


@pytest.mark.parametrize(
    ("zuletzt", "erwartet"),
    [(None, "2026-12-05to2027-01-05"), (dt.date(2026, 12, 20), "2026-12-13to2027-01-05")],
)
def test_zeitraum_seit_dem_letzten_suchlauf(zuletzt: dt.date | None, erwartet: str) -> None:
    assert zeitraum(zuletzt, HEUTE) == erwartet


def sucher_mit(treffer: list[Treffer], kaputt: str = "") -> Sucher:
    def sucher(frage: str, spanne: str) -> list[Treffer]:
        if kaputt and kaputt in frage:
            raise SuchFehler("429")
        return treffer if "Köln" in frage else []

    return sucher


def waehle(antwort: str | None) -> Frager:
    def waehler(anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        return {k: Antwort(antwort, tokens_ein=1_000_000) for k in anfragen}

    return waehler


def lauf(sucher: Sucher, waehler: Frager) -> tuple[list[Auftrag], SuchErgebnis]:
    return suche(INHALTE, zeitraum(None, HEUTE), HEUTE, sucher, waehler, lambda s: None)


def test_ausgewaehlte_treffer_werden_ein_auftrag_je_ort() -> None:
    auftraege, ergebnis = lauf(
        sucher_mit([AMT, ALT, AMT]), waehle(json.dumps({"relevant": [1], "grund": "neu"}))
    )
    (auftrag,) = auftraege
    assert auftrag.etikett == "Suche: Köln" and auftrag.url == ""
    assert auftrag.links == (AMT.url,)  # doppelt und schon bekannt fallen weg
    assert auftrag.fundstellen == ("staedte/koeln.md",)
    assert 'id = "k1"' in auftrag.anlaesse[0] and "Neue Verordnung" in auftrag.anlaesse[0]
    assert (ergebnis.treffer, ergebnis.ausgewaehlt, ergebnis.vollstaendig) == (1, 1, True)
    assert ergebnis.kosten_usd == pytest.approx(2.0)
    # Das Ergebnis, das in den Bericht geht, enthaelt nichts aus der Suche.
    assert "example" not in ergebnis.model_dump_json()
    assert "Verordnung" not in ergebnis.model_dump_json()


def test_nichts_ausgewaehlt_kein_auftrag() -> None:
    auftraege, _ = lauf(sucher_mit([AMT]), waehle('{"relevant": [], "grund": ""}'))
    assert auftraege == []


@pytest.mark.parametrize("antwort", ["kein JSON", '{"relevant": [99], "grund": ""}'])
def test_unbrauchbare_auswahl_nimmt_alle(antwort: str) -> None:
    auftraege, _ = lauf(sucher_mit([AMT]), waehle(antwort))
    assert auftraege[0].links == (AMT.url,)


@pytest.mark.parametrize(
    ("sucher", "waehler"),
    [
        (sucher_mit([AMT], kaputt="Bonn"), waehle('{"relevant": [], "grund": ""}')),
        (sucher_mit([AMT]), waehle(None)),
    ],
)
def test_ein_ausfall_macht_den_suchlauf_unvollstaendig(sucher: Sucher, waehler: Frager) -> None:
    _, ergebnis = lauf(sucher, waehler)
    assert not ergebnis.vollstaendig


def test_treffer_je_ort_sind_begrenzt() -> None:
    viele = [Treffer(f"https://e.example/{i}", "t", "s") for i in range(100)]
    _, ergebnis = lauf(sucher_mit(viele), waehle('{"relevant": [], "grund": ""}'))
    assert ergebnis.treffer == MAX_HITS_PRO_ORT


def test_ohne_treffer_wird_nicht_gefragt() -> None:
    def verboten(anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        raise AssertionError("kein Aufruf erwartet")

    auftraege, ergebnis = lauf(sucher_mit([]), verboten)
    assert auftraege == [] and ergebnis.vollstaendig
