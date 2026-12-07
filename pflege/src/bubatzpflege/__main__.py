"""Kommandozeile: ein Lauf der ersten Stufe."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from bubatzpflege.ablage import ZustandFehler, lies_inhalte, lies_zustand, schreibe
from bubatzpflege.abruf import Holer, hole_alle, hole_aus_dem_netz
from bubatzpflege.bericht import als_markdown
from bubatzpflege.fristen import FristFehler, faellige, lies_fristen
from bubatzpflege.modelle import Bericht, Zustand
from bubatzpflege.quellen import sammle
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

    neu = Zustand()
    meldungen = []
    for url, abruf in hole_alle(list(quellen), holer, uhr, warte):
        neu.quellen[url], meldung = vergleiche(quellen[url], abruf, alt.quellen.get(url), heute)
        if meldung:
            meldungen.append(meldung)

    bericht = Bericht(
        datum=heute,
        anzahl_quellen=len(quellen),
        neu_aufgenommen=len(quellen.keys() - alt.quellen.keys()),
        ohne_stand=sorted(url for url, stand in neu.quellen.items() if stand.text is None),
        meldungen=sorted(meldungen, key=lambda m: (m.art, m.url)),
        fristen=faellige(fristen, heute),
    )
    # Erst der Bericht, dann die neue Basis: bricht dazwischen etwas ab, geht nichts verloren.
    schreibe(ausgabe / "bericht.json", bericht.model_dump_json(indent=2))
    schreibe(ausgabe / "bericht.md", als_markdown(bericht))
    schreibe(ausgabe / "zustand.json", neu.model_dump_json(indent=1))
    return bericht


def main(argumente: Sequence[str] | None = None) -> int:
    """Einstieg der Kommandozeile. Exit 2, wenn Eingaben fehlen oder unlesbar sind."""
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
    optionen = parser.parse_args(argumente)
    try:
        bericht = lauf(
            optionen.repo,
            optionen.ausgabe,
            optionen.heute,
            hole_aus_dem_netz,
            time.monotonic,
            time.sleep,
        )
    except (FileNotFoundError, ZustandFehler, FristFehler) as fehler:
        print(f"bubatzpflege: {fehler}", file=sys.stderr)
        return 2
    print(
        f"{bericht.anzahl_quellen} Quellen, {len(bericht.meldungen)} Meldungen, "
        f"{len(bericht.fristen)} Fristen: {optionen.ausgabe / 'bericht.md'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
