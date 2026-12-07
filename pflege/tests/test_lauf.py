from __future__ import annotations

import datetime as dt
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from bubatzpflege.__main__ import lauf, main, sieblauf, suchlauf
from bubatzpflege.ablage import (
    ZustandFehler,
    lies_inhalte,
    lies_offene,
    lies_suchstand,
    lies_zustand,
)
from bubatzpflege.modelle import Abruf, Anfrage, Antwort, Art, Bericht, Treffer, Zug

HEUTE = dt.date(2027, 1, 5)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    wurzel = tmp_path / "repo"
    for name, inhalt in {
        "staedte/a.md": "[x](https://example.org/seite)",
        "regeln/regeln.toml": "",
        "config/sonderzonen.toml": (
            '[[zone]]\nid = "z"\nname = "Zone"\nquelle = "https://example.org/zone"\n'
            "gueltig_bis = 2027-01-14\n"
        ),
        "config/fussgaengerzonen.toml": "",
    }.items():
        datei = wurzel / name
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(inhalt, encoding="utf-8")
    return wurzel


def einmal(repo: Path, ausgabe: Path, texte: dict[str, str]) -> Bericht:
    def holer(url: str) -> Abruf:
        if url not in texte:
            return Abruf(403)
        seite = f"<p>{'k' * 100}</p><p>{texte[url]}</p>"
        return Abruf(200, seite.encode(), "text/html")

    return lauf(repo, ausgabe, HEUTE, holer, lambda: 0.0, lambda s: None)


def test_zwei_laeufe(repo: Path, tmp_path: Path) -> None:
    ausgabe = tmp_path / "aus"
    texte = {"https://example.org/seite": "alt", "https://example.org/zone": "gleich"}
    erster = einmal(repo, ausgabe, texte)
    assert (erster.anzahl_quellen, erster.neu_aufgenommen, erster.meldungen) == (2, 2, [])
    assert [f.kennung for f in erster.fristen] == ["z"]

    zweiter = einmal(repo, ausgabe, texte | {"https://example.org/seite": "neu"})
    assert zweiter.neu_aufgenommen == 0
    assert [(m.art, m.url) for m in zweiter.meldungen] == [
        (Art.GEAENDERT, "https://example.org/seite")
    ]
    assert "https://example.org/seite" in (ausgabe / "bericht.md").read_text(encoding="utf-8")
    gespeichert = json.loads((ausgabe / "bericht.json").read_text(encoding="utf-8"))
    assert gespeichert["meldungen"][0]["art"] == "geaendert"


def test_entfernte_quelle_verlaesst_den_zustand(repo: Path, tmp_path: Path) -> None:
    ausgabe = tmp_path / "aus"
    texte = {"https://example.org/seite": "a", "https://example.org/zone": "b"}
    einmal(repo, ausgabe, texte)
    (repo / "staedte/a.md").write_text("leer", encoding="utf-8")
    einmal(repo, ausgabe, texte)
    assert list(lies_zustand(ausgabe / "zustand.json").quellen) == ["https://example.org/zone"]


def test_nie_gelesene_quelle_steht_im_bericht(repo: Path, tmp_path: Path) -> None:
    ausgabe = tmp_path / "aus"
    bericht = einmal(repo, ausgabe, {"https://example.org/zone": "b"})
    assert bericht.ohne_stand == ["https://example.org/seite"]
    assert "https://example.org/seite" in (ausgabe / "bericht.md").read_text(encoding="utf-8")


def test_falsches_verzeichnis_bricht_ab(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        lies_inhalte(tmp_path)


def test_kaputter_zustand_wird_nicht_ueberschrieben(tmp_path: Path) -> None:
    datei = tmp_path / "zustand.json"
    datei.write_text("{", encoding="utf-8")
    with pytest.raises(ZustandFehler):
        lies_zustand(datei)


def test_kommandozeile_meldet_fehler_mit_exitcode(tmp_path: Path) -> None:
    assert main(["--repo", str(tmp_path), "--ausgabe", str(tmp_path / "aus")]) == 2


def test_aenderung_bleibt_offen_bis_das_sieb_sie_erledigt(repo: Path, tmp_path: Path) -> None:
    ausgabe = tmp_path / "aus"
    texte = {"https://example.org/seite": "alt", "https://example.org/zone": "gleich"}
    einmal(repo, ausgabe, texte)
    neu = texte | {"https://example.org/seite": "neu"}
    einmal(repo, ausgabe, neu)
    einmal(repo, ausgabe, neu)  # kein Sieb dazwischen: der Kandidat darf nicht verschwinden
    assert list(lies_offene(ausgabe / "offen.json").kandidaten) == ["https://example.org/seite"]

    def nein(anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        urteil = '{"relevant": "nein", "betrifft": [], "beleg": "", "grund": "Druckzeit"}'
        return {k: Antwort(urteil) for k in anfragen}

    bericht = sieblauf(repo, ausgabe, nein)
    assert bericht.sieb is not None and bericht.sieb.nein == 1
    assert lies_offene(ausgabe / "offen.json").kandidaten == {}
    assert "## Sieb" in (ausgabe / "bericht.md").read_text(encoding="utf-8")


def test_suchlauf_bewahrt_nichts_aus_der_suche_auf(repo: Path, tmp_path: Path) -> None:
    ausgabe = tmp_path / "aus"
    (repo / "staedte/staedte.toml").write_text(
        '[[stadt]]\nslug = "a"\nname = "Astadt"\nland = "Land"\n', encoding="utf-8"
    )
    texte = {"https://example.org/seite": "a", "https://example.org/zone": "b"}
    einmal(repo, ausgabe, texte)
    geheim = Treffer("https://zeitung.example/geheim", "Geheimtitel", "Geheimauszug")

    def waehler(anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        return {k: Antwort('{"relevant": [1], "grund": "Geheimgrund"}') for k in anfragen}

    def modell(verlauf: list[Any]) -> Zug:
        return Zug(inhalt=[], aufrufe=[], ende="end_turn", kosten_usd=0.0)

    bericht = suchlauf(
        repo,
        ausgabe,
        HEUTE,
        lambda frage, spanne: [geheim],
        waehler,
        modell,
        lambda url: Abruf(404),
        lambda s: None,
    )
    assert bericht.suche is not None and bericht.suche.orte == ["Astadt"]
    for datei in ausgabe.iterdir():
        inhalt = datei.read_text(encoding="utf-8")
        assert "zeitung.example" not in inhalt and "Geheim" not in inhalt, datei.name
    assert lies_suchstand(ausgabe / "suche.json").zuletzt == HEUTE
