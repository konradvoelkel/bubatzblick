"""Befristungen aus den Inhaltsdateien."""

from __future__ import annotations

import datetime as dt
import tomllib

from pydantic import BaseModel, ValidationError

from bubatzpflege.modelle import Frist

VORLAUF_ABLAUF = dt.timedelta(days=75)
NACHLAUF_ABLAUF = dt.timedelta(days=45)
VORLAUF_WIEDERVORLAGE = dt.timedelta(days=31)


class FristFehler(Exception):
    """Eine Inhaltsdatei hat nicht die erwartete Form."""


class _Zone(BaseModel):
    id: str
    name: str
    quelle: str
    gueltig_bis: dt.date | None = None


class _Regel(BaseModel):
    id: str
    titel: str
    quelle: str
    wiedervorlage: dt.date | None = None


class _Zonen(BaseModel):
    zone: list[_Zone] = []


class _Regeln(BaseModel):
    regel: list[_Regel] = []


def lies_fristen(sonderzonen_toml: str, regeln_toml: str) -> list[Frist]:
    """Alle Ablaufdaten und Wiedervorlagen. Raises FristFehler."""
    try:
        zonen = _Zonen.model_validate(tomllib.loads(sonderzonen_toml))
        regeln = _Regeln.model_validate(tomllib.loads(regeln_toml))
    except (tomllib.TOMLDecodeError, ValidationError) as fehler:
        raise FristFehler(str(fehler)) from fehler
    ablaeufe = [
        Frist(kennung=z.id, titel=z.name, datum=z.gueltig_bis, quelle=z.quelle, ablauf=True)
        for z in zonen.zone
        if z.gueltig_bis
    ]
    wiedervorlagen = [
        Frist(kennung=r.id, titel=r.titel, datum=r.wiedervorlage, quelle=r.quelle, ablauf=False)
        for r in regeln.regel
        if r.wiedervorlage
    ]
    return ablaeufe + wiedervorlagen


def faellige(fristen: list[Frist], heute: dt.date) -> list[Frist]:
    """Die Fristen, die jetzt in den Bericht gehoeren, nach Datum sortiert.

    Ein Ablauf verschwindet eine Weile nach dem Datum; eine Wiedervorlage bleibt stehen,
    bis jemand das Feld aendert.
    """

    def dabei(frist: Frist) -> bool:
        if frist.ablauf:
            return heute - NACHLAUF_ABLAUF <= frist.datum <= heute + VORLAUF_ABLAUF
        return frist.datum <= heute + VORLAUF_WIEDERVORLAGE

    return sorted(filter(dabei, fristen), key=lambda frist: frist.datum)
