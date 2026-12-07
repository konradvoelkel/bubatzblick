"""Datentypen, die zwischen den Modulen wandern."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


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


class Relevanz(StrEnum):
    """Urteil des Siebs; "unklar" geht wie "ja" weiter."""

    JA = "ja"
    NEIN = "nein"
    UNKLAR = "unklar"


class Urteil(BaseModel):
    """Antwort des Modells; ihr Schema geht mit der Anfrage mit."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    relevant: Relevanz
    betrifft: list[str]  # Regel-IDs und Stadtslugs
    beleg: str  # woertliches Zitat aus dem Quelltext
    grund: str  # ein Satz


class Kandidat(BaseModel, frozen=True):
    """Eine geaenderte Quelle, die noch niemand abschliessend angesehen hat."""

    url: str
    fundstellen: tuple[str, ...]
    alt: str  # Stand vor der ersten offenen Aenderung
    neu: str
    seit: dt.date
    urteil: Urteil | None = None


class Offene(BaseModel):
    """Die offenen Kandidaten, je URL einer."""

    version: int = 1
    kandidaten: dict[str, Kandidat] = {}


@dataclass(frozen=True)
class Aenderung:
    """Alter und neuer Text einer geaenderten Quelle."""

    quelle: Quelle
    alt: str
    neu: str


@dataclass(frozen=True)
class Anfrage:
    """Eine Frage an das Modell."""

    system: str
    nutzer: str


@dataclass(frozen=True)
class Antwort:
    """`text` ist None, wenn der Aufruf scheiterte; `abbruch` nennt etwa refusal."""

    text: str | None
    abbruch: str = ""
    tokens_ein: int = 0
    tokens_aus: int = 0


class SiebErgebnis(BaseModel):
    """Was das Sieb in diesem Lauf entschieden hat."""

    weiter: list[Kandidat]  # alle offenen mit "ja" oder "unklar"
    nein: int
    unbeurteilt: int
    kosten_usd: float


@dataclass(frozen=True)
class Treffer:
    """Ein Suchtreffer; wird nie gespeichert."""

    url: str
    titel: str
    auszug: str


class Auswahl(BaseModel):
    """Antwort des Siebs auf die Treffer eines Orts."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    relevant: list[int]
    grund: str


class SuchErgebnis(BaseModel):
    """Was vom Suchlauf in den Bericht darf: Anzahlen und Ortsnamen."""

    anfragen: int
    fehlgeschlagen: int
    treffer: int
    ausgewaehlt: int
    orte: list[str]
    vollstaendig: bool
    kosten_usd: float


@dataclass(frozen=True)
class Auftrag:
    """Was das grosse Modell an einer Quelle pruefen soll."""

    url: str
    anlaesse: tuple[str, ...]
    fundstellen: tuple[str, ...]
    etikett: str = ""  # Name im Bericht, wenn die Adresse dort nicht stehen darf
    links: tuple[str, ...] = ()  # zusaetzlich abrufbar, nur im Speicher

    @property
    def name(self) -> str:
        """Wie der Auftrag im Bericht heisst."""
        return self.etikett or self.url


@dataclass(frozen=True)
class Aufruf:
    """Ein Werkzeugaufruf des Modells, noch ungeprueft."""

    kennung: str
    name: str
    eingabe: object


@dataclass(frozen=True)
class Zug:
    """Eine Antwort im Verlauf; `inhalt` geht unveraendert zurueck."""

    inhalt: list[Any]
    aufrufe: list[Aufruf]
    ende: str
    kosten_usd: float


class Ersetzung(BaseModel, frozen=True):
    """Eine belegte Aenderung an einer Inhaltsdatei."""

    datei: str
    alt: str
    neu: str
    quelle: str
    zitat: str


class Befund(BaseModel, frozen=True):
    """Ergebnis eines Auftrags."""

    url: str  # bei Auftraegen aus der Suche nur "Suche: <Ort>"
    ersetzungen: list[Ersetzung]
    meldungen: list[str]
    abbruch: str  # leer, wenn zu Ende geprueft
    kosten_usd: float


class PruefErgebnis(BaseModel):
    """Alles aus der Pruefung eines Laufs."""

    befunde: list[Befund]
    ungeprueft: list[str]
    kosten_usd: float


class Bericht(BaseModel):
    """Alles, was ein Lauf herausgefunden hat."""

    datum: dt.date
    anzahl_quellen: int
    neu_aufgenommen: int
    ohne_stand: list[str]  # noch nie gelesen, also nicht ueberwacht
    meldungen: list[Meldung]
    fristen: list[Frist]
    sieb: SiebErgebnis | None = None
    pruefung: PruefErgebnis | None = None
    suche: SuchErgebnis | None = None
