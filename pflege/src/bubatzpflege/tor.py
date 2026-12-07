"""Die Regeln des Tors, ohne Ein- und Ausgabe und ohne Modell.

Alles aus dem Ausgabeverzeichnis des Laufs gilt hier als ungepruefte Eingabe.
"""

from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import textwrap
import tomllib
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from fnmatch import fnmatchcase
from urllib.parse import urlsplit

from bubatzpflege.grenzen import CONFIG_FREI, DATUMSZEILE, neues_markup, ohne_freie
from bubatzpflege.modelle import Art, Befund, Bericht, Offene
from bubatzpflege.quellen import urls_in

MAX_ZEILEN = 300
# GitHub nimmt hoechstens 65536 Zeichen.
TEXT_MAX = 60_000
_FELD_MAX = 5_000

_INHALTE = (
    "staedte/*.md",
    "staedte/*.toml",
    "regeln/regeln.toml",
    "config/sonderzonen.toml",
    "config/fussgaengerzonen.toml",
    "seiten/*.md",
    "seiten/hilfe.toml",
)
_ERZEUGT = re.compile(
    r"viewer/(?:[\w-]+/)*[\w-]+\.html|viewer/sitemap\.xml|viewer/sonderzonen\.json"
)
_KLICKBAR = re.compile(r"""https?://[^\s<>`"'()\[\]]+""")


def inhaltsdatei(pfad: str) -> bool:
    """Darf ein Vorschlag diese Datei aendern?

    >>> inhaltsdatei("staedte/bonn.md"), inhaltsdatei("Makefile")
    (True, False)
    """
    return any(
        pfad.count("/") == muster.count("/") and ".." not in pfad and fnmatchcase(pfad, muster)
        for muster in _INHALTE
    )


def erzeugnis(pfad: str) -> bool:
    """Eine Datei, die die Generatoren aus den Inhalten bauen."""
    return _ERZEUGT.fullmatch(pfad) is not None


def _amtliche(url: str, amtlich: Collection[str]) -> bool:
    teile = (urlsplit(url).hostname or "").split(".")
    return any(".".join(teile[i:]) in amtlich for i in range(len(teile)))


def _geaenderte_zeilen(vorher: str, nachher: str) -> int:
    diff = difflib.unified_diff(vorher.splitlines(), nachher.splitlines(), n=0, lineterm="")
    return sum(z[:1] in "+-" and z[:3] not in ("+++", "---") for z in diff)


def _toml_grund(datei: str, vorher: str, nachher: str, heute: dt.date) -> str:
    try:
        neu = tomllib.loads(nachher)
    except tomllib.TOMLDecodeError as fehler:
        return f"kein gueltiges TOML ({fehler})"
    alt_daten, neu_daten = DATUMSZEILE.findall(vorher), DATUMSZEILE.findall(nachher)
    dazu = set(Counter(neu_daten) - Counter(alt_daten))
    erlaubt = {f"stand = {heute.isoformat()}"} if datei.startswith("regeln/") else set()
    if len(alt_daten) != len(neu_daten) or not dazu <= erlaubt:
        return "`stand` oder `recherche` unzulaessig geaendert"
    if datei.startswith("config/") and ohne_freie(neu) != ohne_freie(tomllib.loads(vorher)):
        return "Zone, Name oder Geometrie geaendert"
    return ""


def beanstandungen(
    vorher: Mapping[str, str],
    nachher: Mapping[str, str],
    amtlich: Collection[str],
    heute: dt.date,
) -> list[str]:
    """Warum die Aenderung von `vorher` zu `nachher` nicht durchgeht; leer heisst durch."""
    gruende = [f"Datei neu oder geloescht: {d}" for d in sorted(set(vorher) ^ set(nachher))]
    bekannt = {url for inhalt in vorher.values() for url in urls_in(inhalt)}
    zeilen = 0
    for datei in sorted(set(vorher) & set(nachher)):
        alt, neu = vorher[datei], nachher[datei]
        if not inhaltsdatei(datei):
            gruende.append(f"Keine Inhaltsdatei: {datei}")
            continue
        zeilen += _geaenderte_zeilen(alt, neu)
        if grund := neues_markup(alt, neu):
            gruende.append(f"{datei}: {grund}")
        gruende.extend(
            f"{datei}: neue Adresse auf keiner amtlichen Domain: {url[:200]}"
            for url in sorted(set(urls_in(neu)) - bekannt)
            if not _amtliche(url, amtlich)
        )
        if datei.endswith(".toml") and (grund := _toml_grund(datei, alt, neu, heute)):
            gruende.append(f"{datei}: {grund}")
    if zeilen > MAX_ZEILEN:
        gruende.append(f"{zeilen} geaenderte Zeilen, hoechstens {MAX_ZEILEN}")
    return gruende


def _wert(zone: Mapping[str, object], feld: str) -> object:
    wert = zone.get(feld, "" if feld == "hinweis" else None)
    return wert.isoformat() if isinstance(wert, dt.date) else wert


def sonderzonen_json(toml: str, alt: str, heute: dt.date) -> str:
    """Die Kartenebene mit den neuen Begleitangaben; Flaechen bleiben, wie sie sind.

    Ersetzt scripts/sonderzonen.py nur fuer das, was der Lauf aendern darf.
    Raises ValueError, wenn Zonen in TOML und JSON nicht dieselben sind.
    """
    zonen = {zone["id"]: zone for zone in tomllib.loads(toml)["zone"]}
    daten = json.loads(alt)
    if set(zonen) != {merkmal["id"] for merkmal in daten["features"]}:
        raise ValueError("Zonen in sonderzonen.toml und sonderzonen.json weichen ab")
    geaendert = False
    for merkmal in daten["features"]:
        eigenschaften = merkmal["properties"]
        for feld in sorted(CONFIG_FREI):
            wert = _wert(zonen[merkmal["id"]], feld)
            if eigenschaften.get(feld) != wert:
                eigenschaften[feld] = wert
                geaendert = True
    if not geaendert:
        return alt
    daten["stand"] = heute.isoformat()
    return json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n"


def _offene_punkte(befund: Befund) -> bool:
    return bool(befund.meldungen or befund.abbruch)


def muss_melden(bericht: Bericht, diff: str) -> bool:
    """Gibt es etwas, das ein Mensch ansehen muss?

    Dauerhaft unlesbare Quellen allein sind kein Anlass; sie stehen sonst nur mit im Text.
    """
    pruefung = bericht.pruefung
    return bool(
        diff
        or (pruefung and (pruefung.ungeprueft or any(map(_offene_punkte, pruefung.befunde))))
        or any(m.art is Art.VERSCHWUNDEN for m in bericht.meldungen)
    )


def _block(*zeilen: str) -> list[str]:
    # Fremder Text steht nur in Codebloecken: dort erwaehnt, verlinkt und laedt GitHub nichts.
    inhalt = [
        teil
        for zeile in zeilen
        for teil in textwrap.wrap(" ".join(zeile.split())[:_FELD_MAX], 100, break_long_words=False)
    ]
    laengste = max((len(f) for z in inhalt for f in re.findall(r"`+", z)), default=0)
    zaun = "`" * max(3, laengste + 1)
    return [f"{zaun}text", *inhalt, zaun]


def _adresse(url: str) -> str:
    if _KLICKBAR.fullmatch(url):
        return f"<{url}>"
    return "`" + url.replace("`", "")[:300] + "`"


def _abschnitte(bericht: Bericht, beanstandet: Sequence[str]) -> list[list[str]]:
    teile = [
        [
            f"Automatischer Pflegelauf vom {bericht.datum.isoformat()}. Nichts davon ist "
            "übernommen: bitte jede Änderung an ihrer Quelle prüfen.",
        ]
    ]
    kosten = [
        f"{name} {stufe.kosten_usd:.2f} $"
        for name, stufe in (
            ("Sieb", bericht.sieb),
            ("Suche", bericht.suche),
            ("Prüfung", bericht.pruefung),
        )
        if stufe
    ]
    teile.append([f"{bericht.anzahl_quellen} Quellen. Kosten: {', '.join(kosten) or 'keine'}."])
    if beanstandet:
        teile.append(["## Vom Tor abgelehnt", "", *_block(*beanstandet)])
    befunde = bericht.pruefung.befunde if bericht.pruefung else []
    teile.extend(
        [
            f"## Änderung in {_adresse(e.datei)}",
            "",
            f"Quelle: {_adresse(e.quelle)}",
            "",
            *_block(f"alt: {e.alt}", f"neu: {e.neu}", f"Zitat: {e.zitat}"),
        ]
        for befund in befunde
        for e in befund.ersetzungen
    )
    for befund in filter(_offene_punkte, befunde):
        zeilen = [*befund.meldungen]
        if befund.abbruch:
            zeilen.append(f"Nicht zu Ende geprüft: {befund.abbruch}")
        teile.append([f"## Ansehen: {_adresse(befund.url)}", "", *_block(*zeilen)])
    if bericht.pruefung and bericht.pruefung.ungeprueft:
        teile.append(["## Nicht geprüft", "", *_block(*bericht.pruefung.ungeprueft)])
    if bericht.fristen:
        teile.append(
            ["## Fristen", ""]
            + [f"- {f.datum.isoformat()}: {_adresse(f.kennung)}" for f in bericht.fristen]
        )
    for art, titel in ((Art.VERSCHWUNDEN, "Verschwunden"), (Art.NICHT_ERREICHBAR, "Unerreichbar")):
        if urls := [m.url for m in bericht.meldungen if m.art is art]:
            teile.append([f"## {titel}", ""] + [f"- {_adresse(u)}" for u in urls[:50]])
    return teile


def text_fuer_github(bericht: Bericht, beanstandet: Sequence[str]) -> str:
    """Text eines Pull Requests oder Issues; ganze Abschnitte, bis die Grenze erreicht ist."""
    text = ""
    for teil in _abschnitte(bericht, beanstandet):
        stueck = "\n".join(teil) + "\n\n"
        if len(text) + len(stueck) > TEXT_MAX:
            return text + "Gekürzt; der Rest steht im Bericht auf dem Server.\n"
        text += stueck
    return text


def erledigt(offen: Offene, bericht: Bericht) -> Offene:
    """Die offenen Kandidaten ohne die zu Ende geprueften."""
    befunde = bericht.pruefung.befunde if bericht.pruefung else []
    fertig = {befund.url for befund in befunde if not befund.abbruch}
    return Offene(kandidaten={u: k for u, k in offen.kandidaten.items() if u not in fertig})
