"""Datentypen, die zwischen den Modulen wandern."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel


@dataclass(frozen=True)
class Quelle:
    """Eine Quell-URL mit den Dateien, die sie nennen."""

    url: str
    fundstellen: tuple[str, ...]


@dataclass(frozen=True)
class Abruf:
    """Ergebnis eines Abrufs. `status` ist None, wenn keine Antwort kam."""

    status: int | None
    inhalt: bytes = b""
    inhaltstyp: str = ""
    fehler: str = ""


class Art(StrEnum):
    """Warum eine Quelle im Bericht steht."""

    GEAENDERT = "geaendert"
    VERSCHWUNDEN = "verschwunden"
    NICHT_ERREICHBAR = "nicht erreichbar"
    OHNE_TEXT = "ohne Text"


class Meldung(BaseModel, frozen=True):
    """Ein Befund zu einer Quelle."""

    art: Art
    url: str
    fundstellen: tuple[str, ...]
    einzelheit: str = ""


class Frist(BaseModel, frozen=True):
    """Ein Datum, zu dem jemand nachsehen muss."""

    kennung: str
    titel: str
    datum: dt.date
    quelle: str
    ablauf: bool  # True: gueltig_bis einer Zone, False: wiedervorlage


class QuellStand(BaseModel, frozen=True):
    """Was vom letzten Lauf ueber eine Quelle bekannt ist."""

    text: str | None = None
    gelesen_am: dt.date | None = None
    fehlschlaege: int = 0


class Zustand(BaseModel):
    """Vergleichsbasis zwischen zwei Laeufen."""

    version: int = 1
    quellen: dict[str, QuellStand] = {}


class Bericht(BaseModel):
    """Alles, was ein Lauf herausgefunden hat."""

    datum: dt.date
    anzahl_quellen: int
    neu_aufgenommen: int
    ohne_stand: list[str]  # noch nie gelesen, also nicht ueberwacht
    meldungen: list[Meldung]
    fristen: list[Frist]
