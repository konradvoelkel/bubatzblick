"""Die vier Werkzeuge des pruefenden Modells. Alle Grenzen stehen hier im Code.

Es wird nur im Speicher geaendert; heraus kommt ein Diff.
"""

from __future__ import annotations

import datetime as dt
import difflib
import re
import tomllib
from collections.abc import Collection, Mapping
from urllib.parse import urlsplit

import anthropic
from anthropic.types import ToolParam
from pydantic import BaseModel, ConfigDict

from bubatzpflege.abruf import Holer
from bubatzpflege.modelle import Ersetzung
from bubatzpflege.quellen import sammle, urls_in
from bubatzpflege.text import TextFehler, links_in, text_aus

ABSCHNITT = 30_000
ZITAT_MIN = 20
_STELLEN_MAX = 30_000
# In config/*.toml darf sich nur das aendern; Zonen, Namen und Geometrie bleiben.
_CONFIG_FREI = frozenset(
    {"gueltig_ab", "gueltig_bis", "rechtsgrundlage", "quelle", "karte", "zeit", "hinweis"}
)
_DATUMSZEILE = re.compile(r"(?m)^[ \t]*(?:stand|recherche)[ \t]*=.*$")
_MARKUP = re.compile(r"<[A-Za-z!/]")


class Abgelehnt(Exception):
    """Ein Werkzeugaufruf ausserhalb seiner Grenzen; der Text geht an das Modell zurueck."""


class _Eingabe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class LiesEingabe(_Eingabe):
    """Liest eine Inhaltsdatei; mit `suche` nur die Bloecke oder Absaetze, die das enthalten."""

    datei: str
    suche: str


class HoleEingabe(_Eingabe):
    """Holt den Text einer Quelle. `ab` ist die Zeichenposition fuer lange Dokumente, sonst 0."""

    url: str
    ab: int


class ErsetzeEingabe(_Eingabe):
    """Ersetzt `alt` (genau einmal vorhanden) durch `neu`, belegt durch ein woertliches Zitat
    aus der bereits geholten Seite `quelle`."""

    datei: str
    alt: str
    neu: str
    quelle: str
    zitat: str


class MeldeEingabe(_Eingabe):
    """Gibt dem Menschen etwas weiter, das du nicht belegen oder nicht selbst aendern kannst."""

    text: str


EINGABEN: dict[str, type[_Eingabe]] = {
    "lies": LiesEingabe,
    "hole_quelle": HoleEingabe,
    "ersetze": ErsetzeEingabe,
    "melde": MeldeEingabe,
}

WERKZEUGE: list[ToolParam] = [
    {
        "name": name,
        "description": " ".join((modell.__doc__ or "").split()),
        "input_schema": anthropic.transform_schema(modell),
        "strict": True,
    }
    for name, modell in EINGABEN.items()
]


def _bereich(url: str) -> str:
    return ".".join((urlsplit(url).hostname or "").split(".")[-2:])


def _bloecke(datei: str, inhalt: str) -> list[str]:
    grenze = r"\n(?=\[)" if datei.endswith(".toml") else r"\n[ \t]*\n"
    return re.split(grenze, inhalt)


def _ohne_freie(wert: object) -> object:
    if isinstance(wert, dict):
        return {k: _ohne_freie(v) for k, v in wert.items() if k not in _CONFIG_FREI}
    if isinstance(wert, list):
        return [_ohne_freie(v) for v in wert]
    return wert


class Werkbank:
    """Dateien im Speicher, gelesene Quellen und was das Modell daran getan hat."""

    def __init__(
        self,
        dateien: Mapping[str, str],
        erlaubt: Collection[str],
        holer: Holer,
        amtlich: Collection[str],
    ) -> None:
        self._amtlich = frozenset(amtlich)
        self._bekannt = {quelle.url for quelle in sammle(dateien)}
        self._vorher = dict(dateien)
        self.dateien = dict(dateien)
        self.erlaubt = set(erlaubt)
        self.gelesen: dict[str, str] = {}
        self.ersetzungen: list[Ersetzung] = []
        self.meldungen: list[str] = []
        self._holer = holer

    def _inhalt(self, datei: str) -> str:
        if datei not in self.dateien:
            raise Abgelehnt(f"Keine Inhaltsdatei: {datei}")
        return self.dateien[datei]

    def _belegfaehig(self, url: str) -> bool:
        """Schon Quelle im Repo, oder selbst gelesen und auf einer amtlichen Domain."""
        if url in self._bekannt:
            return True
        teile = (urlsplit(url).hostname or "").split(".")
        return url in self.gelesen and any(
            ".".join(teile[i:]) in self._amtlich for i in range(len(teile))
        )

    def lies(self, datei: str, suche: str) -> str:
        """Die Datei oder ihre Stellen mit `suche`."""
        inhalt = self._inhalt(datei)
        if not suche:
            return inhalt
        stellen = [b.strip() for b in _bloecke(datei, inhalt) if suche in b]
        return "\n\n".join(stellen)[:_STELLEN_MAX] or "Nichts gefunden."

    def hole_quelle(self, url: str, ab: int) -> str:
        """Text einer freigegebenen Adresse; Links derselben Domain werden frei."""
        if url not in self.erlaubt:
            raise Abgelehnt("Adresse nicht freigegeben (Repo, Auftrag oder Link derselben Domain)")
        if url not in self.gelesen:
            abruf = self._holer(url)
            if abruf.status != 200:
                raise Abgelehnt(f"Nicht erreichbar: {abruf.status or abruf.fehler}")
            try:
                self.gelesen[url] = text_aus(abruf.inhalt, abruf.inhaltstyp)
            except TextFehler as fehler:
                raise Abgelehnt(f"Kein lesbarer Text: {fehler}") from fehler
            links = links_in(abruf.inhalt, abruf.inhaltstyp, url)
            self.erlaubt.update(link for link in links if _bereich(link) == _bereich(url))
        text = self.gelesen[url]
        ab = max(ab, 0)
        teil = text[ab : ab + ABSCHNITT]
        if ab + ABSCHNITT < len(text):
            teil += f"\n[weiter mit ab={ab + ABSCHNITT}; insgesamt {len(text)} Zeichen]"
        eigene = sorted(link for link in self.erlaubt if _bereich(link) == _bereich(url))
        if ab == 0 and eigene:
            teil += "\n[Weitere abrufbare Adressen derselben Domain: " + " ".join(eigene[:60]) + "]"
        return teil

    def ersetze(self, datei: str, alt: str, neu: str, quelle: str, zitat: str) -> str:
        """Eine belegte Ersetzung vornehmen."""
        inhalt = self._inhalt(datei)
        if quelle not in self.gelesen:
            raise Abgelehnt("Quelle zuerst mit hole_quelle lesen")
        if not self._belegfaehig(quelle):
            raise Abgelehnt("Keine amtliche Quelle; nur ein Hinweis. Suche den Beleg oder melde")
        glatt = " ".join(zitat.split())
        if len(glatt) < ZITAT_MIN or glatt not in " ".join(self.gelesen[quelle].split()):
            raise Abgelehnt(f"Zitat steht nicht woertlich (ab {ZITAT_MIN} Zeichen) in der Quelle")
        if not alt or inhalt.count(alt) != 1:
            raise Abgelehnt(f"`alt` muss genau einmal vorkommen, nicht {inhalt.count(alt)} mal")
        if len(_MARKUP.findall(neu)) > len(_MARKUP.findall(alt)):
            raise Abgelehnt("Kein neues HTML")
        neue = set(urls_in(neu)) - set(urls_in(alt))
        if not all(url in self.gelesen and self._belegfaehig(url) for url in neue):
            raise Abgelehnt("Neue Adressen nur amtliche, die du selbst geholt hast")
        ergebnis = inhalt.replace(alt, neu)
        if datei.endswith(".toml"):
            self._pruefe_toml(datei, inhalt, ergebnis)
        self.dateien[datei] = ergebnis
        self.ersetzungen.append(
            Ersetzung(datei=datei, alt=alt, neu=neu, quelle=quelle, zitat=zitat)
        )
        return "Ersetzt."

    def _pruefe_toml(self, datei: str, vorher: str, nachher: str) -> None:
        if _DATUMSZEILE.findall(vorher) != _DATUMSZEILE.findall(nachher):
            raise Abgelehnt("`stand` und `recherche` aenderst du nicht")
        try:
            neu = tomllib.loads(nachher)
        except tomllib.TOMLDecodeError as fehler:
            raise Abgelehnt(f"Ergebnis ist kein gueltiges TOML: {fehler}") from fehler
        if datei.startswith("config/") and _ohne_freie(neu) != _ohne_freie(tomllib.loads(vorher)):
            raise Abgelehnt("Zonen und Geometrie aenderst du nicht; melde das")

    def melde(self, text: str) -> str:
        """Eine Nachricht an den Menschen festhalten."""
        for url in urls_in(text):
            if not self._belegfaehig(url):
                text = text.replace(url, "[Adresse entfernt]")
        self.meldungen.append(" ".join(text.split()))
        return "Notiert."

    def setze_stand(self, heute: dt.date) -> None:
        """`stand` geaenderter Regeln, deren Quelle gelesen wurde, auf heute setzen."""
        for datei, inhalt in self.dateien.items():
            if not datei.startswith("regeln/") or inhalt == self._vorher[datei]:
                continue
            alte = set(_bloecke(datei, self._vorher[datei]))
            bloecke = _bloecke(datei, inhalt)
            for nr, block in enumerate(bloecke):
                if block not in alte and set(urls_in(block)) & set(self.gelesen):
                    bloecke[nr] = re.sub(r"(?m)^stand = .*$", f"stand = {heute.isoformat()}", block)
            self.dateien[datei] = "\n".join(bloecke)

    def diff(self) -> str:
        """Alle Aenderungen als Diff, das `git apply` annimmt."""
        zeilen: list[str] = []
        for datei, inhalt in sorted(self.dateien.items()):
            if inhalt != self._vorher[datei]:
                zeilen += difflib.unified_diff(
                    self._vorher[datei].splitlines(keepends=True),
                    inhalt.splitlines(keepends=True),
                    f"a/{datei}",
                    f"b/{datei}",
                )
        return "".join(zeilen)
