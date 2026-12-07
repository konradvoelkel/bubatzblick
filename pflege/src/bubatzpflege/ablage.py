"""Dateien lesen und schreiben."""

from __future__ import annotations

import datetime as dt
from importlib import resources
from pathlib import Path

from pydantic import BaseModel, ValidationError

from bubatzpflege.modelle import Offene, Zustand

INHALTE = (
    "staedte/*.md",
    "staedte/*.toml",
    "regeln/*.toml",
    "config/sonderzonen.toml",
    "config/fussgaengerzonen.toml",
    "seiten/*.md",
    "seiten/*.toml",
)
# Fehlen diese, ist --repo falsch.
PFLICHT = ("config/sonderzonen.toml", "regeln/regeln.toml")


class ZustandFehler(Exception):
    """Die Zustandsdatei ist da, aber nicht lesbar."""


def lies_inhalte(repo: Path) -> dict[str, str]:
    """{Pfad relativ zum Repo: Inhalt} aller Inhaltsdateien. Raises FileNotFoundError."""
    for name in PFLICHT:
        if not (repo / name).is_file():
            raise FileNotFoundError(f"{repo / name} fehlt")
    return {
        datei.relative_to(repo).as_posix(): datei.read_text(encoding="utf-8")
        for muster in INHALTE
        for datei in sorted(repo.glob(muster))
    }


def lies_zustand(datei: Path) -> Zustand:
    """Der Zustand; ohne Datei ein leerer. Raises ZustandFehler."""
    if not datei.exists():
        return Zustand()
    try:
        return Zustand.model_validate_json(datei.read_bytes())
    except ValidationError as fehler:
        raise ZustandFehler(f"{datei}: {fehler}") from fehler


def lies_offene(datei: Path) -> Offene:
    """Die offenen Kandidaten; ohne Datei keine. Raises ZustandFehler."""
    if not datei.exists():
        return Offene()
    try:
        return Offene.model_validate_json(datei.read_bytes())
    except ValidationError as fehler:
        raise ZustandFehler(f"{datei}: {fehler}") from fehler


def lies_schluessel(datei: Path) -> str:
    """Der API-Schluessel aus seiner Datei. Raises FileNotFoundError."""
    schluessel = datei.read_text(encoding="utf-8").strip() if datei.is_file() else ""
    if not schluessel:
        raise FileNotFoundError(f"{datei} fehlt oder ist leer")
    return schluessel


class Suchstand(BaseModel):
    """Alles, was ueber Suchlaeufe aufbewahrt wird."""

    zuletzt: dt.date | None = None


def lies_suchstand(datei: Path) -> Suchstand:
    """Datum des letzten vollstaendigen Suchlaufs. Raises ZustandFehler."""
    if not datei.exists():
        return Suchstand()
    try:
        return Suchstand.model_validate_json(datei.read_bytes())
    except ValidationError as fehler:
        raise ZustandFehler(f"{datei}: {fehler}") from fehler


def lies_amtlich() -> frozenset[str]:
    """Die Domains aus amtlich.txt."""
    zeilen = (resources.files("bubatzpflege") / "amtlich.txt").read_text(encoding="utf-8")
    return frozenset(z.strip() for z in zeilen.splitlines() if z.strip() and z[0] != "#")


def schreibe(datei: Path, inhalt: str) -> None:
    """Ganz oder gar nicht schreiben."""
    datei.parent.mkdir(parents=True, exist_ok=True)
    halbfertig = datei.with_name(datei.name + ".neu")
    halbfertig.write_text(inhalt, encoding="utf-8")
    halbfertig.replace(datei)
