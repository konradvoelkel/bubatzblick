"""Kommandozeile: sammeln, auf Wunsch sieben und pruefen."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

import anthropic

from bubatzpflege.ablage import (
    ZustandFehler,
    lies_inhalte,
    lies_offene,
    lies_schluessel,
    lies_zustand,
    schreibe,
)
from bubatzpflege.abruf import Holer, hole_alle, hole_aus_dem_netz
from bubatzpflege.bericht import als_markdown
from bubatzpflege.fristen import FristFehler, faellige, lies_fristen
from bubatzpflege.kandidaten import nimm_auf
from bubatzpflege.modell import ModellFehler, frage_opus, frage_sonnet
from bubatzpflege.modelle import Aenderung, Art, Bericht, Zustand
from bubatzpflege.pruefung import Modell, auftraege, pruefe
from bubatzpflege.quellen import sammle
from bubatzpflege.sieb import Frager, siebe
from bubatzpflege.vergleich import vergleiche


def lauf(
    repo: Path,
    ausgabe: Path,
    heute: dt.date,
    holer: Holer,
    uhr: Callable[[], float],
    warte: Callable[[float], None],
) -> Bericht:
    """Sammeln, vergleichen, Fristen pruefen, Bericht und Zustand schreiben."""
    inhalte = lies_inhalte(repo)
    fristen = lies_fristen(inhalte["config/sonderzonen.toml"], inhalte["regeln/regeln.toml"])
    quellen = {quelle.url: quelle for quelle in sammle(inhalte)}
    alt = lies_zustand(ausgabe / "zustand.json")

    offen = lies_offene(ausgabe / "offen.json")
    neu = Zustand()
    meldungen = []
    aenderungen = []
    for url, abruf in hole_alle(list(quellen), holer, uhr, warte):
        vorher = alt.quellen.get(url)
        neu.quellen[url], meldung = vergleiche(quellen[url], abruf, vorher, heute)
        if meldung:
            meldungen.append(meldung)
            if meldung.art is Art.GEAENDERT:
                assert vorher is not None and vorher.text is not None
                aenderungen.append(
                    Aenderung(quellen[url], vorher.text, neu.quellen[url].text or "")
                )

    bericht = Bericht(
        datum=heute,
        anzahl_quellen=len(quellen),
        neu_aufgenommen=len(quellen.keys() - alt.quellen.keys()),
        ohne_stand=sorted(url for url, stand in neu.quellen.items() if stand.text is None),
        meldungen=sorted(meldungen, key=lambda m: (m.art, m.url)),
        fristen=faellige(fristen, heute),
    )
    # Erst Kandidaten und Bericht, dann die neue Basis: bricht dazwischen etwas ab, geht nichts
    # verloren.
    offen = nimm_auf(offen, aenderungen, quellen.keys(), heute)
    schreibe(ausgabe / "offen.json", offen.model_dump_json(indent=1))
    _schreibe_bericht(ausgabe, bericht)
    schreibe(ausgabe / "zustand.json", neu.model_dump_json(indent=1))
    return bericht


def sieblauf(repo: Path, ausgabe: Path, frager: Frager) -> Bericht:
    """Die offenen Kandidaten sieben und den Bericht des Laufs ergaenzen."""
    bericht = Bericht.model_validate_json((ausgabe / "bericht.json").read_bytes())
    offen, bericht.sieb = siebe(lies_offene(ausgabe / "offen.json"), lies_inhalte(repo), frager)
    schreibe(ausgabe / "offen.json", offen.model_dump_json(indent=1))
    _schreibe_bericht(ausgabe, bericht)
    return bericht


def pruefelauf(repo: Path, ausgabe: Path, heute: dt.date, modell: Modell, holer: Holer) -> Bericht:
    """Kandidaten und Fristen pruefen lassen; schreibt nur ein Diff, nichts ins Repository.

    Die Kandidaten bleiben offen, solange niemand das Diff uebernommen hat.
    """
    bericht = Bericht.model_validate_json((ausgabe / "bericht.json").read_bytes())
    inhalte = lies_inhalte(repo)
    liste = auftraege(lies_offene(ausgabe / "offen.json"), bericht.fristen, inhalte)
    bericht.pruefung, diff = pruefe(liste, inhalte, modell, holer, heute)
    schreibe(ausgabe / "aenderungen.diff", diff)
    _schreibe_bericht(ausgabe, bericht)
    return bericht


def _schreibe_bericht(ausgabe: Path, bericht: Bericht) -> None:
    schreibe(ausgabe / "bericht.json", bericht.model_dump_json(indent=2))
    schreibe(ausgabe / "bericht.md", als_markdown(bericht))


def main(argumente: Sequence[str] | None = None) -> int:
    """Einstieg der Kommandozeile. Exit 2 bei fehlenden Eingaben, 1 bei Fehlern der API."""
    parser = argparse.ArgumentParser(prog="bubatzpflege", description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(".."), help="Wurzel des Repositorys")
    parser.add_argument(
        "--ausgabe",
        type=Path,
        default=Path.home() / ".local/state/bubatzpflege",
        help="Verzeichnis fuer Bericht und Zustand",
    )
    parser.add_argument(
        "--heute", type=dt.date.fromisoformat, default=dt.date.today(), help="JJJJ-MM-TT"
    )
    parser.add_argument(
        "--sieben", action="store_true", help="offene Aenderungen mit Sonnet beurteilen (kostet)"
    )
    parser.add_argument(
        "--schluessel",
        type=Path,
        default=Path.home() / ".config/bubatzpflege/anthropic-key",
        help="Datei mit dem API-Schluessel",
    )
    parser.add_argument(
        "--pruefen",
        action="store_true",
        help="Kandidaten und Fristen von Opus pruefen lassen, Ergebnis nur als Diff (kostet)",
    )
    optionen = parser.parse_args(argumente)
    try:
        # Vor dem langen Sammeln: fehlt der Schluessel, soll es sofort auffallen.
        mit_modell = optionen.sieben or optionen.pruefen
        schluessel = lies_schluessel(optionen.schluessel) if mit_modell else ""
        bericht = lauf(
            optionen.repo,
            optionen.ausgabe,
            optionen.heute,
            hole_aus_dem_netz,
            time.monotonic,
            time.sleep,
        )
        client = anthropic.Anthropic(api_key=schluessel) if mit_modell else None
        if client and optionen.sieben:
            frager = partial(frage_sonnet, client=client, uhr=time.monotonic, warte=time.sleep)
            bericht = sieblauf(optionen.repo, optionen.ausgabe, frager)
        if client and optionen.pruefen:
            bericht = pruefelauf(
                optionen.repo,
                optionen.ausgabe,
                optionen.heute,
                partial(frage_opus, client=client),
                hole_aus_dem_netz,
            )
    except ModellFehler as fehler:
        print(f"bubatzpflege: {fehler}", file=sys.stderr)
        return 1
    except (FileNotFoundError, ZustandFehler, FristFehler) as fehler:
        print(f"bubatzpflege: {fehler}", file=sys.stderr)
        return 2
    print(
        f"{bericht.anzahl_quellen} Quellen, {len(bericht.meldungen)} Meldungen, "
        f"{len(bericht.fristen)} Fristen: {optionen.ausgabe / 'bericht.md'}"
    )
    if bericht.sieb:
        sieb = bericht.sieb
        print(
            f"Sieb: {len(sieb.weiter)} weiter, {sieb.nein} nein, {sieb.unbeurteilt} offen, "
            f"{sieb.kosten_usd:.2f} $"
        )
    if bericht.pruefung:
        pruefung = bericht.pruefung
        print(
            f"Prüfung: {len(pruefung.befunde)} Quellen, "
            f"{sum(len(b.ersetzungen) for b in pruefung.befunde)} Änderungsvorschläge, "
            f"{pruefung.kosten_usd:.2f} $: {optionen.ausgabe / 'aenderungen.diff'}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
