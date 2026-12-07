"""Das Tor: das Diff eines Laufs pruefen, Seiten bauen, Pull Request oder Issue anlegen.

Ruft kein Modell auf. Gearbeitet wird in einem frischen Klon; aus dem Ausgabeverzeichnis
kommen nur Daten, und ausgefuehrt werden nur die Generatoren, wie sie auf master stehen.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Collection, Sequence
from pathlib import Path
from typing import Protocol

from pydantic import ValidationError

from bubatzpflege.ablage import ZustandFehler, lies_amtlich, lies_offene, schreibe
from bubatzpflege.github import GitHub, GitHubFehler
from bubatzpflege.modelle import Bericht
from bubatzpflege.tor import (
    beanstandungen,
    erledigt,
    erzeugnis,
    inhaltsdatei,
    muss_melden,
    sonderzonen_json,
    text_fuer_github,
)

REPO = "konradvoelkel/bubatzblick"
_GENERATOREN = ("build_about.py", "build_staedte.py", "build_seiten.py", "build_regeln.py")
_EINGABE_MAX = 5_000_000
_COMMIT = "Pflegelauf {}: Vorschlaege\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
_AUTOR = ("-c", "user.name=bubatzpflege", "-c", "user.email=bubatzpflege@users.noreply.github.com")


class TorFehler(Exception):
    """Das Tor hat nichts weitergegeben."""


class Ziel(Protocol):
    """Wohin das Ergebnis geht; im Betrieb GitHub."""

    def umgebung(self) -> dict[str, str]: ...
    def pull_request(self, zweig: str, titel: str, text: str) -> str: ...
    def issue(self, titel: str, text: str) -> str: ...


def _git(wo: Path, *args: str, umgebung: dict[str, str] | None = None) -> str:
    lauf = subprocess.run(
        ["git", "-C", str(wo), "-c", "core.quotepath=off", *args],
        capture_output=True,
        text=True,
        env=os.environ | (umgebung or {}),
    )
    if lauf.returncode:
        raise TorFehler(f"git {args[0]}: {lauf.stderr.strip()[:500]}")
    return lauf.stdout


def _lies(datei: Path) -> bytes:
    if datei.is_symlink():
        raise TorFehler(f"{datei.name} ist ein Verweis, keine Datei")
    try:
        if datei.stat().st_size > _EINGABE_MAX:
            raise TorFehler(f"{datei.name} ist zu gross")
        return datei.read_bytes()
    except FileNotFoundError as fehler:
        raise TorFehler(f"{datei} fehlt") from fehler


def _anwenden(klon: Path, diffdatei: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Das Diff auf den Klon anwenden, wenn es nur vorhandene Inhaltsdateien aendert."""
    if _git(klon, "apply", "--summary", str(diffdatei)).strip():
        raise TorFehler("Das Diff legt Dateien an, loescht sie oder aendert Rechte")
    pfade = [
        z.split("\t")[2] for z in _git(klon, "apply", "--numstat", str(diffdatei)).splitlines()
    ]
    for pfad in pfade:
        datei = klon / pfad
        if not inhaltsdatei(pfad) or datei.is_symlink() or not datei.is_file():
            raise TorFehler(f"Keine Inhaltsdatei: {pfad}")
    vorher = {p: (klon / p).read_text(encoding="utf-8") for p in pfade}
    _git(klon, "apply", str(diffdatei))
    return vorher, {p: (klon / p).read_text(encoding="utf-8") for p in pfade}


def _geaendert(klon: Path) -> list[str]:
    zeilen = _git(klon, "status", "--porcelain", "--untracked-files=all").splitlines()
    return [z[3:] for z in zeilen]


def _baue(klon: Path, heim: Path, inhalte: Collection[str], heute: dt.date) -> None:
    umgebung = {"PATH": os.environ.get("PATH", ""), "LANG": "C.UTF-8", "HOME": str(heim)}
    for name in _GENERATOREN:
        skript = klon / "deploy/bin" / name
        if not skript.is_file():
            continue
        lauf = subprocess.run(
            [sys.executable, "-I", "-B", str(skript)],
            cwd=klon,
            env=umgebung,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if lauf.returncode:
            raise TorFehler(f"{name} bricht ab: {lauf.stderr.strip()[-800:]}")
    ebene = klon / "viewer/sonderzonen.json"
    if "config/sonderzonen.toml" in inhalte and ebene.is_file():
        toml = (klon / "config/sonderzonen.toml").read_text(encoding="utf-8")
        neu = sonderzonen_json(toml, ebene.read_text(encoding="utf-8"), heute)
        ebene.write_text(neu, encoding="utf-8")
    if fremd := [p for p in _geaendert(klon) if p not in inhalte and not erzeugnis(p)]:
        raise TorFehler(f"Der Bau hat anderes geaendert: {', '.join(fremd[:10])}")


def _zweig(klon: Path, datum: str, umgebung: dict[str, str]) -> str:
    vorhanden = _git(klon, "ls-remote", "--heads", "origin", umgebung=umgebung)
    namen = {zeile.split("\t")[1] for zeile in vorhanden.splitlines()}
    zweig, nr = f"pflege/{datum}", 1
    while f"refs/heads/{zweig}" in namen:
        nr += 1
        zweig = f"pflege/{datum}-{nr}"
    return zweig


def torlauf(
    repo_url: str,
    ausgabe: Path,
    arbeit: Path,
    ziel: Ziel,
    amtlich: Collection[str],
    trocken: bool = False,
) -> str:
    """Ergebnis eines Laufs weitergeben. Gibt die Adresse zurueck, leer ohne Anlass.

    Trocken: klonen, pruefen, bauen und lokal committen, aber nichts senden und nichts
    abhaken; zurueck kommt dann der Text. Raises TorFehler und GitHubFehler.
    """
    rohbericht = _lies(ausgabe / "bericht.json")
    diff = _lies(ausgabe / "aenderungen.diff")
    try:
        bericht = Bericht.model_validate_json(rohbericht)
        _lies(ausgabe / "offen.json")
        offen = lies_offene(ausgabe / "offen.json")
    except (ValidationError, ZustandFehler) as fehler:
        raise TorFehler(f"Ausgabe des Laufs ist nicht lesbar: {fehler}") from fehler
    if bericht.pruefung is None:
        raise TorFehler("Der Lauf hat nicht geprueft")
    datum = bericht.datum.isoformat()
    stempel = hashlib.sha256(rohbericht + b"\0" + diff).hexdigest()
    marke = ausgabe / "tor.txt"
    if not trocken and marke.is_file() and marke.read_text(encoding="utf-8") == stempel:
        return ""

    arbeit.mkdir(parents=True, exist_ok=True)
    klon = arbeit / "klon"
    url = ""
    if muss_melden(bericht, diff.decode("utf-8", errors="replace")):
        text = text_fuer_github(bericht, [])
        if diff.strip():
            _git(arbeit, "clone", "-q", "--depth", "1", "-b", "master", repo_url, str(klon))
            try:
                diffdatei = arbeit / "aenderungen.diff"
                diffdatei.write_bytes(diff)
                vorher, nachher = _anwenden(klon, diffdatei)
                if gruende := beanstandungen(vorher, nachher, amtlich, bericht.datum):
                    raise TorFehler("; ".join(gruende))
                _baue(klon, arbeit, set(nachher), bericht.datum)
            except (TorFehler, ValueError) as fehler:
                if not trocken:
                    ziel.issue(
                        f"Pflegelauf {datum}: Vorschlag abgelehnt",
                        text_fuer_github(bericht, [str(fehler)]),
                    )
                raise TorFehler(str(fehler)) from fehler
            umgebung = {} if trocken else ziel.umgebung()
            zweig = _zweig(klon, datum, umgebung)
            _git(klon, "checkout", "-q", "-b", zweig)
            _git(klon, "add", "-A")
            _git(klon, *_AUTOR, "commit", "-q", "--no-verify", "-m", _COMMIT.format(datum))
            if trocken:
                return text
            _git(klon, "push", "-q", "origin", zweig, umgebung=umgebung)
            url = ziel.pull_request(zweig, f"Pflegelauf {datum}", text)
        elif trocken:
            return text
        else:
            url = ziel.issue(f"Pflegelauf {datum}: bitte ansehen", text)
    if not trocken:
        schreibe(ausgabe / "offen.json", erledigt(offen, bericht).model_dump_json(indent=1))
        schreibe(marke, stempel)
    return url


class _Keins:
    """Platzhalter im Trockenlauf."""

    def umgebung(self) -> dict[str, str]:
        raise TorFehler("Trockenlauf sendet nichts")

    def pull_request(self, zweig: str, titel: str, text: str) -> str:
        raise TorFehler("Trockenlauf sendet nichts")

    def issue(self, titel: str, text: str) -> str:
        raise TorFehler("Trockenlauf sendet nichts")


def fremde_pfade(repo: Path, basis: str) -> list[str]:
    """Fuer die CI: was ein Zweig des Laufs seit `basis` anderes aendert, als er darf."""
    namen = _git(repo, "diff", "--name-only", "--no-renames", f"{basis}...HEAD").splitlines()
    return [p for p in namen if not inhaltsdatei(p) and not erzeugnis(p)]


def main(argumente: Sequence[str] | None = None) -> int:
    """Einstieg der Kommandozeile. Exit 1, wenn nichts weitergegeben werden konnte."""
    konfig = Path(os.environ.get("CREDENTIALS_DIRECTORY", Path.home() / ".config/bubatzpflege"))
    parser = argparse.ArgumentParser(prog="bubatzpflege-tor", description=__doc__)
    parser.add_argument(
        "--ausgabe",
        type=Path,
        default=Path.home() / ".local/state/bubatzpflege",
        help="Verzeichnis, in das der Lauf geschrieben hat",
    )
    parser.add_argument("--app-id", help="Kennung der GitHub App")
    parser.add_argument("--installation-id", help="Kennung ihrer Installation im Repository")
    parser.add_argument(
        "--app-schluessel",
        type=Path,
        default=konfig / "github-app.pem",
        help="privater Schluessel der App",
    )
    parser.add_argument(
        "--trocken", type=Path, metavar="VERZEICHNIS", help="nur dort bauen, nichts senden"
    )
    parser.add_argument("--herkunft", default=f"https://github.com/{REPO}", help="was geklont wird")
    parser.add_argument(
        "--pruefe-pfade", metavar="BASIS", help="nur in der CI: Pfade dieses Zweigs pruefen"
    )
    optionen = parser.parse_args(argumente)
    try:
        if optionen.pruefe_pfade:
            fremd = fremde_pfade(Path.cwd(), optionen.pruefe_pfade)
            for pfad in fremd:
                print(f"Ausserhalb dessen, was der Pflegelauf aendern darf: {pfad}")
            return 1 if fremd else 0
        ziel: Ziel = _Keins()
        if not optionen.trocken:
            if not (optionen.app_id and optionen.installation_id):
                parser.error("--app-id und --installation-id fehlen (oder --trocken)")
            ziel = GitHub.anmelden(
                REPO,
                optionen.app_id,
                optionen.installation_id,
                optionen.app_schluessel.read_bytes(),
                int(time.time()),
            )
        with tempfile.TemporaryDirectory() as temporaer:
            ergebnis = torlauf(
                optionen.herkunft,
                optionen.ausgabe,
                optionen.trocken or Path(temporaer),
                ziel,
                lies_amtlich(),
                trocken=bool(optionen.trocken),
            )
    except (TorFehler, GitHubFehler, OSError) as fehler:
        print(f"bubatzpflege-tor: {fehler}", file=sys.stderr)
        return 1
    print(ergebnis or "Nichts zu melden.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
