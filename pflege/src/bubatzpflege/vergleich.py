"""Einen Abruf mit dem letzten Stand vergleichen."""

from __future__ import annotations

import datetime as dt
import difflib

from bubatzpflege.modelle import Abruf, Art, Meldung, Quelle, QuellStand
from bubatzpflege.text import TextFehler, text_aus

SCHWELLE = 2  # so viele Fehlschlaege in Folge, bis gemeldet wird
DIFF_ZEILEN = 120
# Darunter ist es kein Inhalt, sondern etwa die leere Huelle einer JavaScript-Seite.
MINDEST_ZEICHEN = 100
_ZEILE_MAX = 500


def vergleiche(
    quelle: Quelle, abruf: Abruf, alt: QuellStand | None, heute: dt.date
) -> tuple[QuellStand, Meldung | None]:
    """Neuer Stand der Quelle und, falls etwas zu pruefen ist, eine Meldung.

    Ein Fehlschlag behaelt den alten Text, damit nach einer Stoerung gegen ihn verglichen wird.
    """
    alt = alt or QuellStand()
    if abruf.status != 200:
        grund = f"HTTP {abruf.status}" if abruf.status else abruf.fehler
        if abruf.status in (404, 410):
            return _fehlschlag(quelle, alt, Art.VERSCHWUNDEN, grund, ab=1)
        return _fehlschlag(quelle, alt, Art.NICHT_ERREICHBAR, grund)
    try:
        text = text_aus(abruf.inhalt, abruf.inhaltstyp)
    except TextFehler as fehler:
        return _fehlschlag(quelle, alt, Art.OHNE_TEXT, str(fehler))
    if len(text) < MINDEST_ZEICHEN:
        return _fehlschlag(quelle, alt, Art.OHNE_TEXT, f"nur {len(text)} Zeichen")
    stand = QuellStand(text=text, gelesen_am=heute)
    if alt.text is None or alt.text == text:
        return stand, None
    return stand, _meldung(quelle, Art.GEAENDERT, textdiff(alt.text, text))


def _meldung(quelle: Quelle, art: Art, einzelheit: str) -> Meldung:
    return Meldung(art=art, url=quelle.url, fundstellen=quelle.fundstellen, einzelheit=einzelheit)


def _fehlschlag(
    quelle: Quelle, alt: QuellStand, art: Art, grund: str, ab: int = SCHWELLE
) -> tuple[QuellStand, Meldung | None]:
    stand = alt.model_copy(update={"fehlschlaege": alt.fehlschlaege + 1})
    meldung = _meldung(quelle, art, grund) if stand.fehlschlaege >= ab else None
    return stand, meldung


def textdiff(alt: str, neu: str) -> str:
    """Gekuerzter Zeilendiff zweier Texte."""
    zeilen = list(difflib.unified_diff(alt.splitlines(), neu.splitlines(), lineterm="", n=1))[2:]
    gezeigt = [zeile[:_ZEILE_MAX] for zeile in zeilen[:DIFF_ZEILEN]]
    if len(zeilen) > DIFF_ZEILEN:
        gezeigt.append(f"(gekürzt, {len(zeilen) - DIFF_ZEILEN} Zeilen mehr)")
    return "\n".join(gezeigt)
